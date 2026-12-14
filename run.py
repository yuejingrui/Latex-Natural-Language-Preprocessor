"""Command-line entry point for independent NL-to-formal matching runs."""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from uuid import uuid4
import argparse
import json
import sys
import traceback

sys.dont_write_bytecode = True
from matching.bridge import Flash, ApprovalRequired, LAUNCHER, unpack
from matching.inputs import load_case, read, identifier, sha, check
from matching.candidates import retrieve
from matching.decisions import decide, merge, resolve_paths, units
from matching.payload import fingerprint, request, PROMPT
from matching.report import save, case_report, batch_report, counts
from review import make_review

ROOT = Path(__file__).resolve().parent
ZONE = timezone(timedelta(hours=8))


def load_config(path):
    cfg = read(path)
    cfg['formal'] = (path.parent / cfg['formal']).resolve()
    cfg['rounds'] = {identifier(k): (path.parent / v).resolve() for k,v in cfg['rounds'].items()}
    return cfg


def infer(folder, req, args, bridge, relative):
    info = dict(mode=args.mode)
    if req is None:
        info['mode'] = 'not_needed'
        return info, None, []
    digest = fingerprint(req)
    info['request_sha256'] = digest
    save(folder/'request.json', req)
    if args.mode == 'program':
        return info, None, []

    def log(event):
        with (folder/'events.jsonl').open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(dict(event, time=datetime.now(ZONE).isoformat()), ensure_ascii=False) + '\n')
    try:
        if args.mode in {'replay','resume'}:
            past = args.replay / relative
            check(fingerprint(read(past/'request.json')) == digest, '重放请求与当前输入或提示词不同')
            previous = past/'response.txt'
            if args.mode == 'resume' and not previous.is_file():
                info.update(mode='flash', retried_from=str(past.resolve()))
                log(dict(status='missing_response_retry', source=str(past)))
                text = bridge.call(req, log)
            else:
                text = previous.read_text(encoding='utf-8')
                info.update(mode='replay', replayed_from=str(past.resolve()))
        else:
            text = bridge.call(req, log)
        save(folder/'response.txt', text)
        parsed = unpack(text)
        info.update(nonce=parsed['nonce'], usage=parsed['usage'], repairs=parsed['repairs'])
        if parsed['repairs']:
            log(dict(status='text_escape_repair', count=parsed['repairs']))
        check(isinstance(parsed['reply'],dict), '模型没有返回 JSON 对象')
        return info, parsed['reply'], []
    except ApprovalRequired:
        raise
    except Exception as exc:
        message = f'{type(exc).__name__} {exc}'
        save(folder/'failure.log', traceback.format_exc())
        log(dict(status='error', message=message))
        bridge.close()
        return info, None, [message]


def process(case, directory, args, bridge, prompt):
    relative = case['round'] + '/' + case['id']
    folder = directory / relative
    candidates = retrieve(case)
    fixed = decide(case, candidates)
    req = request(case, candidates, fixed, prompt)
    model, reply, errors = infer(folder, req, args, bridge, relative)
    rows, warnings = merge(case, fixed, reply, '模型调用或解析失败，详见日志' if errors else '程序证据不足，未启用模型')
    errors.extend(warnings)
    all_units = units(case['views'][case['active']]['catalog'], case['views'][case['active']]['catalog'])
    used = units(case['views'][case['active']]['catalog'], [k for row in rows for k in row['targets']])
    result = dict(case=case, candidates=candidates, matches=resolve_paths(case,rows), model=model,
                  unreferenced=sorted(all_units - used), errors=errors)
    save(folder/'result.json', result)
    save(folder/'report.md', case_report(result))
    return dict(id=case['id'], round=case['round'], folder=relative, view=case['active'],
                counts=counts(rows), errors=errors, nonce=model.get('nonce'), usage=model.get('usage'),
                repairs=model.get('repairs',0), mode=model['mode'],
                disputed=[r['blocks'] for r in rows if 'disputed' in r])


def execute(args, output_root=ROOT):
    stamp = datetime.now(ZONE).strftime('%Y%m%d-%H%M%S') + '-' + uuid4().hex[:8]
    directory = output_root/'runs'/stamp
    directory.mkdir(parents=True)
    print(directory, flush=True)
    bridge = Flash(args.launcher)
    manifest = dict(mode=args.mode, status='running', cases=[], start=datetime.now(ZONE).isoformat())
    try:
        cfg = load_config(args.config)
        ids = args.ids or sorted(d.name for d in cfg['formal'].iterdir() if d.is_dir() and (d/'structure.json').is_file())
        rounds = args.rounds or list(cfg['rounds'])
        check(ids and rounds and set(rounds) <= cfg['rounds'].keys(), '没有题目或轮次无效')
        check(len(set(ids)) == len(ids) and len(set(rounds)) == len(rounds), '题号或轮次重复')
        for k in [*ids,*rounds]:
            identifier(k)
        manifest.update(ids=ids, rounds=rounds, view=args.view, baseline=cfg['baseline'],
                        formal=str(cfg['formal']), config_sha256=sha(args.config),
                        code={p.relative_to(ROOT).as_posix():sha(p) for p in [*sorted((ROOT/'matching').glob('*.py')),ROOT/'run.py',PROMPT,LAUNCHER]})
        if args.replay:
            origin = read(args.replay/'manifest.json')
            check(origin['status'] in ('success','partial'), '输入批次必须已经结束')
            manifest['source_run'] = str(args.replay.resolve())
            if args.mode == 'resume':
                check(origin['mode'] in ('flash','resume'), '只能补跑真实调用批次')
        if args.mode in ('flash','resume'):
            manifest['launcher'] = str(args.launcher.resolve())
        prompt = PROMPT.read_text(encoding='utf-8')
        check(prompt.strip(), '模型提示词不能为空')
        save(directory/'prompt.md', prompt)
        batch_report(directory, manifest)
        for rnd in rounds:
            for pid in ids:
                print(f'{rnd}/{pid}', flush=True)
                try:
                    case = load_case(cfg, pid, rnd, args.view)
                    item = process(case, directory, args, bridge, prompt)
                except ApprovalRequired:
                    raise
                except Exception as exc:
                    folder = directory/rnd/pid
                    save(folder/'failure.log', traceback.format_exc())
                    save(folder/'report.md', f'# {rnd}/{pid} 未判定\n\n{exc}\n\n[日志](failure.log)\n')
                    item = dict(id=pid, round=rnd, folder=rnd+'/'+pid, errors=[str(exc)])
                print(json.dumps(item, ensure_ascii=False), flush=True)
                manifest['cases'].append(item)
                batch_report(directory, manifest)
        manifest['status'] = 'partial' if any(c['errors'] for c in manifest['cases']) else 'success'
        if any('counts' in c for c in manifest['cases']):
            batch_report(directory, manifest)
            make_review(directory)
    except BaseException as exc:
        manifest['status'] = 'blocked' if isinstance(exc,ApprovalRequired) else 'failed'
        manifest['failure'] = str(exc)
        save(directory/'failure.log', traceback.format_exc())
        raise
    finally:
        bridge.close()
        manifest['end'] = datetime.now(ZONE).isoformat()
        batch_report(directory, manifest)
        save(output_root/'latest.json', dict(run=directory.name,status=manifest['status']))
    print(manifest['status'], manifest['totals'])
    return 0 if manifest['status']=='success' else 2


def cli():
    ap = argparse.ArgumentParser(description='已有自然语言块与 Lean 形式位置匹配')
    ap.add_argument('--config', type=Path, default=ROOT/'inputs.json')
    ap.add_argument('--ids', nargs='+')
    ap.add_argument('--rounds', nargs='+')
    ap.add_argument('--view', choices=['original','expanded','auto'], default='auto')
    ap.add_argument('--mode', choices=['program','flash','replay','resume'], default='program')
    ap.add_argument('--replay', type=Path)
    ap.add_argument('--launcher', type=Path, default=LAUNCHER)
    args = ap.parse_args()
    if (args.mode in {'replay','resume'}) != bool(args.replay):
        ap.error('离线重放 replay 或补跑 resume 须指定 --replay 目录')
    return execute(args)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(cli())
