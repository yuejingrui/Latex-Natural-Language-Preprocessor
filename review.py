"""Render an offline view of previously saved results and optional post-run comparisons."""
from pathlib import Path
import argparse
import json
import sys

sys.dont_write_bytecode = True
from matching.inputs import read, check
from matching.report import save, correspondence


def make_review(directory):
    manifest = read(directory/'manifest.json')
    checks = directory/'evaluation.json'
    evaluation = read(checks)['checks'] if checks.is_file() else []
    data = []
    for record in manifest['cases']:
        path = directory/record['folder']/'result.json'
        if not path.is_file():
            continue
        result = read(path)
        case = result['case']
        view = case['views'][case['active']]
        notes = [e for e in evaluation if e['id'] == record['id'] and e['round'] == record['round']]
        hints = {b:dict(top=[x for x in c['ranked'][:6] if x['shared']],
                        groups=c['combinations'][:4], attached=c['attached'])
                 for b,c in result['candidates'].items()}
        data.append(dict(id=case['id'], title=case['title'], rnd=case['round'], nl=case['nl'],
                         view=view, rows=result['matches'], missing=result['unreferenced'], notes=notes, hints=hints,
                         warnings=case['nl']['warnings'] + result['errors'], folder=record['folder'],
                         nonce=record.get('nonce'), mode=result['model']['mode']))
    check(data, '该批没有可显示的匹配结果')
    correspondence(directory,manifest)
    template = Path(__file__).with_name('review.template.html').read_text(encoding='utf-8')
    payload = json.dumps(dict(records=data, run=directory.name, mode=manifest['mode'],
                              baseline=manifest['baseline'], errors=len(manifest['cases'])-len(data),
                              hasStability=(directory/'stability.md').is_file()),
                         ensure_ascii=False, separators=(',', ':')).replace('<',r'\u003c')
    check(template.count('<!--DATA-->')==1,'审阅页模板错误')
    save(directory/'review.html',template.replace('<!--DATA-->',payload))
    print(directory/'review.html',len(data))


if __name__=='__main__':
    ap=argparse.ArgumentParser(description='生成离线匹配对照页')
    ap.add_argument('directory',type=Path)
    make_review(ap.parse_args().directory)
