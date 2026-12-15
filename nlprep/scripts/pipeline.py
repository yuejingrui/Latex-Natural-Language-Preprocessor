#!/usr/bin/env python3
"""Run a paper through a dependency-ordered, resumable alignment pipeline.

--stage is a target, not permission to skip prerequisites. Replaying from the
initial candidate set makes retries deterministic even after a change of jobs.

The Lean side is read from the compiled environment by default (`lean_env.py`);
`--lean-backend source` keeps the older source scanners as an explicit fallback.
"""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import anchor_prop
import candidates as C
import judge_embed as J
import pending_names
import pipeline_status
import report
from lean_project import add_scope_arguments
from flow_io import STAGES, Progress, dump, lines, read, request
from flow_match import Matching, residual

HERE = Path(__file__).resolve().parent
ENV = {'theorem', 'lemma', 'proposition', 'definition', 'corollary', 'claim', 'observation'}


def tool(root, script, *args, allowed=(0,)):
    log = root / 'logs' / (script + '.log')
    with log.open('w') as stream:
        result = subprocess.run([sys.executable, '-X', 'utf8', HERE / (script + '.py'), *args],
                                stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode not in allowed:
        raise RuntimeError(f'{script}: exit {result.returncode}, see {log}')
    return result.returncode


def prepare(root, run, lean, tex, lean_backend='env', namespace=None, modules_dir=None):
    raw = root / 'nl-input'
    raw.mkdir(exist_ok=True)
    if tex:
        # The shell entry knows the whole NL split chain (normalize, split,
        # lexicon).  With --no-ask a pending question still leaves usable
        # sentences/files; verify those rather than trusting the exit code.
        result = subprocess.run(['bash', str(HERE.parent / 'nlprep.sh'), 'paper',
                                 str(tex), str(raw), '--no-ask', '--no-names'],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True)
        (root / 'logs' / 'nl-split.log').write_text(result.stdout, encoding='utf-8')
        if result.returncode not in (0, 3) or not (raw / 'sentences.jsonl').is_file() \
                or not (raw / 'formulas.json').is_file():
            raise RuntimeError('NL split failed: see logs/nl-split.log')
        run.mkdir(parents=True, exist_ok=True)
    for name in ('sentences.jsonl', 'formulas.json'):
        path = run / (name + '.gz')
        if tex:
            with gzip.open(path, 'wb') as dst:
                dst.write((raw / name).read_bytes())
        else:
            with gzip.open(path, 'rb') as src:
                (raw / name).write_bytes(src.read())
    sents = C.load_jsonl(raw / 'sentences.jsonl')
    forms = read(raw / 'formulas.json')
    if isinstance(forms, dict):
        forms = forms['formulas']
    fmap = {r['id']: r for r in forms}
    nodes = {}
    for r in sents:
        key = r['sid']
        if r.get('env') in ENV and r.get('unit'):
            key = 'prop:' + r['unit'].split('/item')[0]
        node = nodes.setdefault(key, {'sid': key, 'sids': [], 'text': '', 'env': r.get('env')})
        node['sids'].append(r['sid'])
        node['text'] = (node['text'] + ' ' + r['text']).strip()
    for node in nodes.values():
        node['expanded'] = J.expand(node['text'], fmap)
    if not nodes or len({r['sid'] for r in sents}) != len(sents):
        raise ValueError('empty or duplicate sentence ids')
    lines(root / 'items-current.jsonl', nodes.values())
    if lean:
        if not lean.is_dir():
            raise ValueError('missing Lean directory')
        scope = []
        if namespace:
            scope.extend(['--namespace', namespace])
        if modules_dir:
            scope.extend(['--modules-dir', str(modules_dir)])
        used_source = False
        if lean_backend in ('env', 'auto'):
            try:
                tool(root, 'lean_env', '--lean', str(lean), '--out', str(root), *scope)
            except Exception:
                if lean_backend == 'env':
                    raise
                used_source = True
                print('Lean env 提取失败，auto 回退源码扫描')
        else:
            used_source = True
        if used_source:
            # Never let stale environment artifacts mix with source results.
            for stale in ('lean-env.json', 'lean-deps.json'):
                q = root / stale
                if q.exists():
                    q.unlink()
            for script in ('lean_statements', 'lean_defs', 'lean_deps'):
                target = root / (script.replace('_', '-') + '.json')
                tool(root, script, '--lean', lean, '--out', target, *scope)
        write_backend = 'source' if used_source else 'env'
        (root / 'lean-backend.json').write_text(
            json.dumps({'backend': write_backend, 'lean': str(lean.resolve()),
                        'namespace': namespace, 'modules_dir': str(modules_dir) if modules_dir else None},
                       ensure_ascii=False) + '\n', encoding='utf-8')
    decls = read(root / 'lean-statements.json')
    read(root / 'lean-defs.json')
    if not decls:
        raise ValueError('empty Lean declarations')
    tool(root, 'pair_align', '--decls', root / 'lean-statements.json', '--out', root, '--dry-run')
    tool(root, 'bindings', '--run', run, '--out', root / 'bindings.jsonl')
    groups = read(root / 'align-plan.json')['groups']
    if not groups:
        raise ValueError('no groups')
    lines(root / 'nl-nodes.jsonl', nodes.values())
    lines(root / 'fl-nodes.jsonl', groups)
    return list(nodes.values()), groups


def graphs(root, lean, graph, lean_backend='env'):
    dest = root / 'nl-graph.jsonl'
    if graph:
        if graph.resolve() != dest.resolve():
            shutil.copyfile(graph, dest)
    else:
        raw = root / 'nl-input'
        tool(root, 'selection', '--run', raw)
        tool(root, 'doc_graph', '--run', raw, '--out', dest)
    # prepare builds all formal artifacts using a single scope for either backend.
    nl_graph = C.load_jsonl(dest)
    fl_graph = read(root / 'lean-deps.json')
    if not fl_graph['nodes'] or not any(r['type'] == 'node' for r in nl_graph):
        raise ValueError('empty dependency graph')
    return {'nl_rows': len(nl_graph), 'fl_edges': len(fl_graph['edges'])}


def refine(flow, rounds):
    accumulated = []
    for i in range(rounds):
        proposals = anchor_prop.propose(flow.root, flow.root / 'nl-graph.jsonl', flow.merge())
        if not proposals:
            break
        for row in proposals:
            row['provenance']['round'] = i + 1
            flow.add(row)
        accumulated.extend(proposals)
        lines(flow.root / 'anchor-candidates.jsonl', accumulated)
        flow.judge()
    else:
        return {'added': len(accumulated), 'stop': 'budget'}
    lines(flow.root / 'anchor-candidates.jsonl', accumulated)
    return {'added': len(accumulated), 'stop': 'converged'}


def execute(a, cfg, invoke=request, judge_call=None):
    root = a.root.resolve()
    (root / 'logs').mkdir(parents=True, exist_ok=True)
    run = a.run.resolve() if a.run else root / 'symrun'
    progress = Progress(root, a.tex.stem if a.tex else run.name, a.jobs)
    state = progress.state
    for stage in STAGES:
        progress.stage = stage
        progress.mark('RUNNING')
        print('→', stage, flush=True)
        try:
            details = {}
            if stage == 'prepare':
                nodes, groups = prepare(root, run, a.lean, a.tex, a.lean_backend,
                                        getattr(a, 'namespace', None), getattr(a, 'modules_dir', None))
                details = {'nl': len(nodes), 'fl': len(groups)}
            elif stage == 'graphs':
                details = graphs(root, a.lean, a.graph, a.lean_backend)
            elif stage == 'seed':
                flow = Matching(root, run, progress, cfg, invoke, judge_call, nodes, groups)
                if a.full_scan:
                    details = flow.search('scan', (set(flow.nl), set(flow.fl)))
                    flow.full_scan_done = True
                else:
                    flow.seed_used = True
                    details = flow.seed()
                    if not details.get('links'):
                        fallback = flow.search('scan', (set(flow.nl), set(flow.fl)))
                        flow.full_scan_done = True
                        details = {'seed_links': 0, 'scan': fallback}
                flow.merge()
            elif stage in ('judge', 'rejudge'):
                rows = flow.judge()
                details = {'pairs': len(rows)}
                if (stage == 'judge' and flow.seed_used and
                        not flow.full_scan_done and not a.full_scan and
                        not any(anchor_prop.eligible(r, flow.names) for r in rows)):
                    # Lexical candidates are not anchors until the judge says a
                    # strict whole/complete equivalent exists.  If none survived,
                    # the full scan is the fallback, not merely when seed had 0 links.
                    fallback = flow.search('scan', (set(flow.nl), set(flow.fl)))
                    flow.full_scan_done = True
                    flow.merge()
                    rows = flow.judge()
                    details = {'pairs': len(rows), 'fallback': 'full-scan',
                               'scan_links': fallback.get('links', 0)}
            elif stage == 'refine':
                details = refine(flow, a.rounds)
                remaining = residual(flow.nl, flow.fl, flow.results.values())
            elif stage in ('reverse', 'reverse_fl'):
                details = flow.search(stage, remaining)
                flow.merge()
            elif stage == 'audit':
                details = flow.audit()
            elif stage == 'merge':
                details = {'pairs': len(flow.merge()), 'audits': len(flow.audits)}
            elif stage == 'report':
                report.generate(root, state)
            progress.mark('COMPLETE', **details)
        except BaseException as exc:
            progress.mark('FAILED', error=type(exc).__name__)
            raise
        if stage == a.stage:
            break
    return 0


def main(argv=None, *, cfg=None, invoke=request, judge_call=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='cmd', required=True)
    for cmd in ('plan', 'status', 'run'):
        p = sub.add_parser(cmd)
        p.add_argument('--root', required=True, type=Path)
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument('--run', type=Path, help='compressed split directory')
    src.add_argument('--tex', type=Path, help='raw LaTeX entry point')
    p.add_argument('--lean', type=Path, help='Lean project/source directory; omit only with prepared FL inputs')
    p.add_argument('--lean-backend', choices=('env', 'source', 'auto'), default='env')
    add_scope_arguments(p)
    p.add_argument('--full-scan', action='store_true',
                   help='use the full NL x FL scan instead of lexical seed candidates')
    p.add_argument('--graph', type=Path)
    p.add_argument('--stage', choices=('all',) + STAGES, default='all', help='run through this target')
    p.add_argument('--jobs', type=int, default=2)
    p.add_argument('--rounds', type=int, default=5)
    a = parser.parse_args(argv)
    if a.cmd != 'run':
        return pipeline_status.show(a.root, plan=a.cmd == 'plan')
    if a.jobs < 1 or a.rounds < 1:
        parser.error('jobs and rounds must be positive')
    if (a.namespace or a.modules_dir) and not a.lean:
        parser.error('--namespace and --modules-dir require --lean')
    if (a.root / 'candidates.jsonl').exists() and not (a.root / 'status.json').exists():
        parser.error('legacy experiment directory: choose a fresh --root to preserve its results')
    a.root.mkdir(parents=True, exist_ok=True)
    with (a.root / '.pipeline.lock').open('a+b') as lock:
        if os.name == 'nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return execute(a, cfg or pending_names.backend_config(), invoke, judge_call)


if __name__ == '__main__':
    sys.exit(main())
