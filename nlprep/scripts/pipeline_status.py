#!/usr/bin/env python3
"""What stages of the pipeline are done for this paper, and what is missing.

The order is the design's, not the order the scripts happened to be written in:

    extract -> graphs -> scan -> judge -> refine -> reverse -> reverse_fl
            -> audit -> report

Reads the work directory and prints one table: every stage, whether it has run,
how much of it is covered, and the next stage that has not.  Nothing here calls a
model and nothing is written.

    python3 pipeline_status.py --root out/prose-roles-2204
"""
from pathlib import Path
from flow_io import STAGES, read, digest
import argparse
import glob
import json
import os
import sys


def load(path):
    """Read a JSON array or a JSONL file: the artifacts use both."""
    if not path or not os.path.exists(path):
        return []
    raw = open(path, encoding="utf-8").read().strip()
    if not raw:
        return []
    try:
        data = json.loads(raw)
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return [data]
    except json.JSONDecodeError:
        pass
    return [json.loads(l) for l in raw.splitlines() if l.strip()]


def load_many(pattern, skip=()):
    out = []
    for p in sorted(glob.glob(pattern)):
        if any(p.endswith(s) for s in skip):
            continue
        out += load(p)
    return out


def scan_rows(root):
    """The level-1 rows, deduplicated by sentence."""
    one = os.path.join(root, "groups-grp1.jsonl")
    if os.path.exists(one):
        paths = [one]
    else:
        paths = sorted(p for p in glob.glob(os.path.join(root, "groups-*.jsonl"))
                       if not p.endswith("-tasks.jsonl"))
    seen, out = set(), []
    for p in paths:
        for r in load(p):
            sid = r.get("sid")
            if sid in seen:
                continue
            seen.add(sid)
            out.append(r)
    return out


def proofs_of(root):
    ids = set()
    for p in glob.glob(os.path.join(root, "proofs-*.jsonl")):
        for r in load(p):
            ids.add(r.get("sid"))
    return ids


def legacy(root):
    rows = scan_rows(root)
    nl_total = len(rows)
    matched = [r for r in rows if r.get("groups")]
    unmatched = [r["sid"] for r in rows if not r.get("groups")]
    reached = set()
    for r in rows:
        reached |= set(r.get("groups") or [])

    decls = load(os.path.join(root, "lean-statements.json"))
    plan = load(os.path.join(root, "align-plan.json"))
    groups = []
    if plan:
        groups = [g["group"] for g in (plan[0].get("groups") or [])]
    fl_total = len(groups)

    out = []
    def line(stage, ok, detail, next_step=""):
        out.append((stage, ok, detail, next_step))

    # 1 extract
    # lean-defs.json 是 {全名: {...}} 的对象，不是数组
    defs_path = os.path.join(root, "lean-defs.json")
    defs = []
    if os.path.exists(defs_path):
        raw = json.load(open(defs_path, encoding="utf-8"))
        defs = raw if isinstance(raw, list) else list(raw.items())
    binds = load(os.path.join(root, "bindings.jsonl"))
    extract_ok = bool(decls) and bool(defs) and bool(binds) and bool(groups)
    line("1 提取（两侧）", extract_ok,
         "声明 %d、定义 %d、绑定 %d、组 %d"
         % (len(decls), len(defs), len(binds), fl_total),
         "lean_statements / lean_defs / bindings / pair_align")

    # 2 graphs
    deps_path = os.path.join(root, "lean-deps.json")
    nd = len((load(deps_path)[0].get("edges") or []
              if load(deps_path) else []))
    ngraph = os.path.exists(os.path.join(root, "nl-graph.jsonl"))
    line("2 图（两侧）", os.path.exists(deps_path) and ngraph,
         "NL 图 %s，Lean 引用边 %d" % ("有" if ngraph else "无", nd),
         "pipeline.py run --stage graphs")

    # 3 scan
    line("3 第一级扫描", nl_total > 0,
         "%d 句：配上 %d，没配上 %d，认领组 %d/%d"
         % (nl_total, len(matched), len(unmatched), len(reached), fl_total),
         "pipeline.py run --stage scan")

    # 4 judge
    pairs = [r for r in load(os.path.join(root, "candidates.jsonl"))
             if r.get("kind") == "pair"]
    judged = [r for r in pairs if (r.get("judgement") or {}).get("semantic")]
    line("4 四维判定", bool(pairs) and len(judged) == len(pairs),
         "%d / %d 对已判" % (len(judged), len(pairs)),
         "pipeline.py run --stage judge")

    # 5 refine (anchors)
    anc = load(os.path.join(root, "anchor-candidates.jsonl"))
    line("5 锚点迭代", False, "%d 对候选" % len(anc),
         "pipeline.py run --stage refine")

    # 6 bidirectional fill
    rev = load_many(os.path.join(root, "reverse-*.jsonl"))
    rev += load_many(os.path.join(root, "corr2-*.jsonl"))
    rev_ids = {r.get("nl_id") or r.get("id") for r in rev} - {None}
    nl_audit = load_many(os.path.join(root, "unmatched-nl-*.jsonl"))
    fl_audit = load_many(os.path.join(root, "unmatched-fl-*.jsonl"))
    nl_audit_ids = {r.get("id") for r in nl_audit if r.get("status") == "ok" and r.get("label")}
    fl_audit_ids = {r.get("id") for r in fl_audit if r.get("status") == "ok" and r.get("label")}
    ffl = load_many(os.path.join(root, "fromfl-*.jsonl"))
    miss_ids = {r.get("id") for r in nl_audit if r.get("label") == "candidate-miss"}
    cover_ids = {r.get("id") for r in nl_audit
                 if r.get("label") == "covered-implicitly"}
    line("6 双向补匹配", False,
         "NL→FL %d 句，FL→NL %d 行" % (len(rev_ids), len(ffl)),
         "pipeline.py run --stage reverse / reverse_fl")

    # 7 audit
    need_nl = len([s for s in unmatched if s not in nl_audit_ids])
    fl_unreached = set(groups) - reached
    need_fl = len([g for g in fl_unreached if g not in fl_audit_ids])
    line("7 NL 未匹配审计", bool(nl_audit) and need_nl == 0,
         "%d / %d 条已审，缺 %d" % (len(nl_audit), len(unmatched), need_nl),
         "pipeline.py run --stage audit")
    line("7 FL 未匹配审计", bool(fl_audit) and need_fl == 0,
         "%d / %d 组已审，缺 %d" % (len(fl_audit), len(fl_unreached), need_fl),
         "pipeline.py run --stage audit")

    # 8 report
    line("8 报告", False,
         "report.json %s" % ("有" if os.path.exists(
             os.path.join(root, "report.json")) else "无"),
         "pipeline.py run --stage report")
    return out




def stages(root):
    root = Path(root)
    state = read(root / 'status.json')
    for name in STAGES:
        row = dict(state['stages'].get(name, {}))
        status = row.pop('status', 'NOT_STARTED')
        if status == 'RUNNING':
            try:
                os.kill(state['pid'], 0)
            except OSError:
                status = 'PARTIAL'
        if status == 'COMPLETE' and row.get('done') != row.get('expected'):
            status = 'PARTIAL'
        if name == 'report' and status == 'COMPLETE':
            try:
                summary = read(root / 'report.json')
                if (not (root / 'report.md').is_file() or not (root / 'candidates.jsonl').is_file()
                        or summary['snapshot'] != digest(load(root / 'candidates.jsonl'))):
                    status = 'PARTIAL'
            except (OSError, KeyError, ValueError):
                status = 'PARTIAL'
        yield name, status, ' '.join(f'{k}={v}' for k, v in row.items())


def report(root):
    if not (Path(root) / 'status.json').exists():
        return legacy(root)
    return [(k, status == 'COMPLETE', detail, k) for k, status, detail in stages(root)]


def show(root, plan=False):
    root = Path(root)
    if (root / 'status.json').exists():
        rows = list(stages(root))
    elif (root / 'lean-statements.json').exists():
        print('旧实验目录：只显示观测计数，无法验证全流程完成。')
        rows = [(s, 'PARTIAL' if ok else 'UNVERIFIED', detail) for s, ok, detail, _ in legacy(root)]
    else:
        rows = [(k, 'NOT_STARTED', '') for k in STAGES]
    for name, status, detail in rows:
        print(f'{status:12} {name:12} {detail}')
    if plan:
        print('下一步：', next((k for k, v, _ in rows if v != 'COMPLETE'), '完成'))
    return 0


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', required=True)
    sys.exit(show(ap.parse_args().root, True))
