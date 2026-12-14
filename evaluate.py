"""Post-run comparison only. The runtime never imports the previous reading notes."""
import argparse
from collections import Counter
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from matching.inputs import check, read, sha
from matching.decisions import units
from matching.report import save
from review import make_review

HERE = Path(__file__).resolve().parent
REFERENCE = (HERE.parent / '形式化侧方法复核_2026-12-08' / '跨侧比较_2026-12-09'
             / '子树与逻辑块对照_2026-12-14' / 'observations.json')

LABELS = {'identical':'位置相同', 'same_units':'范围相同，分组有别', 'overlap':'局部交集',
          'different':'无交集', 'empty':'未定位', 'boundary':'越过区间', 'context':'仅外层范围有别'}


def selected(item):
    return ('^' if item['mode'] == 'head_only' else '') + item['key']


def compare(result, note, blocks=None, expected=None):
    case = result['case']
    rnd = case['round']
    view = case['active']
    catalog = case['views'][view]['catalog']
    expected = expected or note['targets'][view]
    blocks = blocks or [b['id'] for b in note['nl'][rnd]]
    wanted = {selected(t) for t in expected}
    for t in expected:
        check(set(t['paths']) <= set(catalog[selected(t)]['paths']), '参考路径与树不一致')
    rows = [row for row in result['matches'] if set(blocks).intersection(row['blocks'])]
    actual = {k for row in rows for k in row['targets']}
    actual_blocks = {k for row in rows for k in row['blocks']}
    wanted_units = units(catalog, wanted)
    actual_units = units(catalog, actual)
    diff = wanted_units ^ actual_units
    if actual_blocks != set(blocks):
        status = 'boundary'
    elif not actual:
        status = 'empty'
    elif wanted == actual:
        status = 'identical'
    elif wanted_units == actual_units:
        status = 'same_units'
    elif actual_units & wanted_units and all(catalog[k]['kind']=='outer' for k in diff):
        status = 'context'
    elif actual_units & wanted_units:
        status = 'overlap'
    else:
        status = 'different'
    states = {b: row['status'] for row in rows for b in row['blocks']}
    top = {h['key'] for b in blocks for h in result['candidates'][b]['ranked'][:6] if h['shared']}
    return dict(id=case['id'], round=rnd, view=view, blocks=blocks, expected=sorted(wanted),
                actual=sorted(actual), actual_blocks=sorted(actual_blocks), comparison=status,
                reference_open=any(t['unresolved'] for t in expected),
                model_or_program_states=states,
                located_all=all(states.get(b)=='matched' for b in blocks),
                sources=sorted({row['by'] for row in rows}),
                missing_units=sorted(wanted_units-actual_units), extra_units=sorted(actual_units-wanted_units),
                reference_in_top=sorted(wanted & top), reference_outside_top=sorted(wanted-top),
                note=note['caveat'], reasons=[row['reason'] for row in rows])


def evaluate(directory, reference):
    data = read(reference)
    manifest = read(directory/'manifest.json')
    check(manifest['status'] in ('success', 'partial'), '仅对终态运行进行评测')
    checks, details, missing = [], [], []
    for record in manifest['cases']:
        path = directory / record['folder'] / 'result.json'
        if not path.is_file():
            missing.append(record['folder'])
            continue
        result = read(path)
        case = result['case']
        check(case['baseline']==data['info']['nl'], '自然语言版本不同')
        ref = data['cases'][case['id']]
        rnd = case['round']
        current = case['nl']
        check(current['source'] == ref['source'], '原文不同')
        check([(b['id'], b['source_span'], b['role']) for b in current['blocks']] ==
              [(b['id'], b['source_span'], b['role']) for b in ref['nl'][rnd]['blocks']], '原始分块不同')
        check(current['relations']==ref['nl'][rnd]['relations'], '原始关系不同')
        for note in ref['analysis']['candidates']:
            checks.append(compare(result, note))
            for b, targets in note.get('parts', {}).get(rnd, {}).items():
                details.append(compare(result, note, [b], targets))
    report = ['# 对照已有分析候选', '', f'[查看匹配运行](report.md)　{directory.name}', '',
              '每轮每组计一次。先核对原文、块边界、角色、关系和位置路径，再取各块实际目标的并集。'
              '跨出参考块组单列。“位置相同”要求原子、整树、头、外层键完全相同。“范围相同”允许将整树列成头与下级。'
              '“仅外层范围有别”要求有交集且仅外层组件不同。状态与位置分开统计。', '',
              '这是与有限分析候选的重合情况，不是保真度或语义准确率。'
              '在旧材料中带问号的组单列。没有参考的块不纳入分母。', '']
    summary = {}
    for rnd in manifest['rounds']:
        rows = [r for r in checks if r['round']==rnd]
        closed = [r for r in rows if not r['reference_open']]
        stats = dict(total=len(rows), open=len(rows)-len(closed), closed=len(closed),
                     categories=dict(Counter(r['comparison'] for r in closed)),
                     all_matched_exact=sum(r['comparison']=='identical' and r['located_all'] for r in closed),
                     top_contains_all=sum(not r['reference_outside_top'] for r in closed),
                     covered_blocks=sum(len(r['blocks']) for r in rows))
        summary[rnd] = stats
        desc = '，'.join(f'{LABELS[k]} {n}' for k, n in stats['categories'].items())
        report += [f"## {rnd} 轮", '', f"对照 {len(rows)} 组，旧候选位置含问号 {stats['open']} 组。"
                   f"其余 {len(closed)} 组中，{desc}。位置相同且所有块均报已定位 {stats['all_matched_exact']} 组。", '',
                   '| 题目与块 | 旧候选 | 实际位置 | 位置对照 | 实际状态 |', '|---|---|---|---|---|']
        for r in rows:
            title = r['id'] + ' ' + '+'.join(r['blocks'])
            state = ' / '.join(sorted(set(r['model_or_program_states'].values())))
            prefix = '待定参考 · ' if r['reference_open'] else ''
            report.append(f"| [{title}]({rnd}/{r['id']}/report.md) | {', '.join(r['expected'])} | "
                          f"{', '.join(r['actual']) or '—'} | {prefix}{LABELS[r['comparison']]} | {state} |")
        report += ['']
    if details:
        report += ['## 分块细查', '', '仅对已有细分记录的组补查子区间。此处不重复计数。', '']
        for d in details:
            report += [f"- {d['round']}/{d['id']} {d['blocks'][0]}　参考 {', '.join(d['expected'])}，"
                       f"实际 {', '.join(d['actual']) or '—'}，{LABELS[d['comparison']]}"]
    if missing:
        report += ['', '无法读取结果的输入　'+'、'.join(missing)]
    save(directory/'evaluation.json', dict(reference_sha256=sha(reference), summary=summary,
                                           checks=checks, details=details, missing=missing))
    save(directory/'evaluation.md', '\n'.join(report)+'\n')
    if checks:
        make_review(directory)
    return summary


if __name__=='__main__':
    parser = argparse.ArgumentParser(description='运行结束后对照独立存放的候选范围')
    parser.add_argument('directory',type=Path)
    parser.add_argument('--reference',type=Path,default=REFERENCE)
    args = parser.parse_args()
    print(evaluate(args.directory, args.reference))
