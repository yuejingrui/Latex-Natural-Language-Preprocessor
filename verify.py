"""Local integrity checks for a completed run and, optionally, its offline replay."""
from collections import Counter
from pathlib import Path
import argparse
import sys

sys.dont_write_bytecode = True
from matching.inputs import check, read, sha, compact
from matching.bridge import unpack
from matching.candidates import retrieve
from matching.decisions import decide, merge, resolve_paths, units
from matching.payload import request, fingerprint
from matching.report import counts, save


def verify_case(folder, record, prompt, compare_with=None):
    result = read(folder/'result.json')
    case, rows, model = result['case'], result['matches'], result['model']
    check(not result['errors'] and not record.get('errors'), '存在未处理的执行错误')
    check((case['round'],case['id'],case['active']) == (record['round'],record['id'],record['view']), '题号或视图')
    for path, digest in case['input_hashes'].items():
        check(sha(path)==digest, f'源文件摘要不一致 {path}')
    blocks = case['nl']['blocks']
    for b in blocks:
        lo, hi = b['source_span']
        check(compact(b['text'])==compact(case['nl']['source'][lo:hi]), '块文本与原文区间不符')
    check(Counter(b['id'] for b in blocks)==Counter(b for r in rows for b in r['blocks']), '块遗漏或重复')
    catalog = case['views'][case['active']]['catalog']
    check(counts(rows)==record['counts'], '汇总数量')
    check(sorted(units(catalog,catalog)-{u for r in rows for x in r['locations'] for u in x['units']})
          ==result['unreferenced'], '未引用范围')
    hints = retrieve(case)
    check(hints==result['candidates'], '候选与当前程序不一致')
    fixed = decide(case, hints)
    req = request(case,hints,fixed,prompt)
    reply = None
    if req is None:
        check(model['mode']=='not_needed' and not (folder/'request.json').exists(), '无剩余项仍发出请求')
    else:
        check(req==read(folder/'request.json') and fingerprint(req)==model['request_sha256'], '请求内容或摘要不符')
        if model['mode'] in ('flash','replay'):
            raw = (folder/'response.txt').read_text(encoding='utf-8')
            decoded = unpack(raw)
            for k in ['nonce','usage','repairs']:
                check(decoded[k]==model.get(k) and decoded[k]==record.get(k), f'回复元数据不符 {k}')
            if model['mode']=='replay':
                origin = Path(model['replayed_from'])
                check(raw==(origin/'response.txt').read_text(encoding='utf-8') and req==read(origin/'request.json'),
                      '重放时改变了原始请求或回复')
            reply = decoded['reply']
        else:
            check(model['mode']=='program', '未知回复来源')
    validated, errors = merge(case,fixed,reply,'程序证据不足，未启用模型')
    check(not errors and resolve_paths(case,validated)==rows, '原始回复、位置、状态或分组不符')
    if compare_with is not None:
        other = read(compare_with/'result.json')
        check(all(other[k]==result[k] for k in ('case','matches','unreferenced','errors','candidates')), '两批内容有差别')
        for k in ('nonce','usage','repairs','request_sha256'):
            check(model.get(k)==other['model'].get(k), f'两批 {k} 有差别')
    return result


def verify(directory, against=None):
    manifest = read(directory/'manifest.json')
    check(manifest['status']=='success', '完整性检查要求该批次执行成功，详见 report.md')
    prompt = (directory/'prompt.md').read_text(encoding='utf-8')
    expected = [f'{r}/{i}' for r in manifest['rounds'] for i in manifest['ids']]
    check(expected == [c['folder'] for c in manifest['cases']], '命题或轮次缺失')
    if against is not None:
        check([c['folder'] for c in read(against/'manifest.json')['cases']]==expected, '两批命题或轮次不同')
    totals, nonces = Counter(), []
    entries = []
    for record in manifest['cases']:
        relative = record['folder']
        try:
            result = verify_case(directory/relative, record, prompt, against/relative if against else None)
        except Exception as exc:
            raise ValueError(f'{relative} 检查失败，{exc}') from exc
        totals.update(counts(result['matches']))
        if record.get('nonce'):
            nonces.append(record['nonce'])
        c = result['case']
        source = {b['id']:b for b in c['nl']['blocks']}
        for row in result['matches']:
            texts = [{k:source[b][k] for k in ('id','text','role','source_span')} for b in row['blocks']]
            entries.append(dict(round=c['round'],id=c['id'],view=c['active'],result=relative+'/result.json',
                                fragments=texts,**row))
    check(dict(totals)==manifest['totals'], '批次总计不符')
    check(read(directory/'correspondence.json')==dict(run=directory.name,entries=entries,missing=[]), '对应总表不符')
    report=dict(run=directory.name,against=against.name if against else None,cases=len(expected),
                groups=len(entries),counts=dict(totals),nonces=nonces)
    save(directory/'verification.json',report)
    return report


if __name__=='__main__':
    ap=argparse.ArgumentParser(description='核对批次内一致性，可选与来源批次逐组比对。不会启动模型。')
    ap.add_argument('directory',type=Path)
    ap.add_argument('--against',type=Path)
    args=ap.parse_args()
    print(verify(args.directory,args.against))
