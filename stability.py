"""Post-run diagnostics for two segmentations of the same source. Never resolves matches."""
import argparse
import json
from collections import Counter
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from matching.inputs import read, check
from matching.report import save, cell, STATE
from matching.decisions import units


LABELS = {
    'identical': '位置相同', 'same_units': '范围相同', 'different': '范围不同',
    'crossing': '合并行越界', 'empty': '至少一侧无位置', 'gap': '区间覆盖不同'
}


def summarize(result, blocks):
    selected = {b['id'] for b in blocks}
    rows = [r for r in result['matches'] if selected.intersection(r['blocks'])]
    actual = {b for r in rows for b in r['blocks']}
    check(selected <= actual, '缺少块结果')
    keys = sorted({key for r in rows for key in r['targets']})
    return dict(blocks=[b['id'] for b in blocks], targets=keys, crossing=sorted(actual - selected),
                states=sorted({r['status'] for r in rows}))


def compare_intervals(left, right):
    a, b = left['case'], right['case']
    check(a['id']==b['id'] and a['nl']['source']==b['nl']['source'], '命题或原文不一致')
    check(a['active']==b['active'] and a['views'][a['active']]==b['views'][b['active']], '工作视图不同')
    catalog = a['views'][a['active']]['catalog']
    x, y = a['nl']['blocks'], b['nl']['blocks']
    # Span coordinates exclude whitespace. Prefixes may introduce genuine uncovered gaps.
    boundaries = sorted({v for item in x for v in item['span']} & {v for item in y for v in item['span']})
    boundaries = sorted(set(boundaries) | {min(x[0]['span'][0], y[0]['span'][0]),
                                             max(x[-1]['span'][1], y[-1]['span'][1])})
    items = []
    for lo, hi in zip(boundaries, boundaries[1:]):
        one, two = ([k for k in side if lo <= k['span'][0] and k['span'][1] <= hi] for side in (x, y))
        if not one and not two:
            continue
        first, second = summarize(left, one), summarize(right, two)
        def coverage(group):
            intervals = []
            for entry in group:
                start, end = entry['span']
                if intervals and intervals[-1][1] == start:
                    intervals[-1][1] = end
                else:
                    intervals.append([start, end])
            return intervals
        if coverage(one) != coverage(two):
            kind = 'gap'
        elif first['crossing'] or second['crossing']:
            kind = 'crossing'
        elif not (first['targets'] and second['targets']):
            kind = 'empty'
        elif first['targets'] == second['targets']:
            kind = 'identical'
        elif units(catalog,first['targets']) == units(catalog,second['targets']):
            kind = 'same_units'
        else:
            kind = 'different'
        items.append(dict(id=a['id'], span=[lo,hi], left=first, right=second, comparison=kind,
                          shape=f'{len(one)}:{len(two)}', same_states=first['states']==second['states'],
                          fully_matched=first['states']==second['states']==['matched']))
    for group, field in [(x,'left'), (y,'right')]:
        check([k['id'] for k in group]==[v for item in items for v in item[field]['blocks']], '区间没有覆盖所有块')
    return items


def compare_run(directory, rounds=None):
    manifest = read(directory/'manifest.json')
    check(manifest['status'] in ('success','partial'), '须等批次结束')
    rounds = rounds or manifest['rounds']
    check(len(rounds)==2 and len(set(rounds))==2 and set(rounds)<=set(manifest['rounds']), '需要两个不同轮次')
    left, right = rounds
    items, skipped, inputs = [], [], []
    for pid in manifest['ids']:
        files = [directory/rnd/pid/'result.json' for rnd in rounds]
        if not all(p.is_file() for p in files):
            skipped.append(pid)
            continue
        a, b = map(read, files)
        items.extend(compare_intervals(a,b))
        if not (a['model'].get('request_sha256') and b['model'].get('request_sha256')):
            continue
        r, s = (read(f.parent/'request.json') for f in files)
        u, v = json.loads(r['files']), json.loads(s['files'])
        changes = sorted(k for k in set(u) | set(v) if u.get(k)!=v.get(k))
        if (r['task'],r['mode']) != (s['task'],s['mode']):
            changes.append('task/mode')
        def signature(result, include_status):
            return sorted((sorted(row['blocks']),sorted(row['targets']),row['status'] if include_status else '')
                          for row in result['matches'] if row['by']=='model')
        both = all(not res['errors'] and res['model']['mode'] in ('flash','replay') for res in (a,b))
        inputs.append(dict(id=pid, identical_request=r==s, changed_fields=changes, both_replies=both,
                           same_groups_and_targets=signature(a,False)==signature(b,False) if both else None,
                           same_with_states=signature(a,True)==signature(b,True) if both else None))
    check(items, '没有可比较的结果')
    stats = {}
    lines = ['# 两轮原文区间对照', '', '[对应表](report.md)　[机器明细](stability.json)', '',
             '按同一原文去空白后的字符区间取共同边界。句前缀单列，不用块号对齐。'
             '比较一个区间内的全部位置，范围按头、叶子及外层位置计算。'
             '跨段合并行无法单独分配，单列并显示涉及整行的目标。', '',
             '定位状态也可能不同。部分定位只比已经列出的范围。空目标不算一致。'
             '相同原文及模型产生的两轮结果有相关性，此处只衡量本批输出的变化。', '']
    if inputs:
        repeated = [x for x in inputs if x['identical_request'] and x['both_replies']]
        lines += ['## 两轮请求与模型输出', '',
                  f"两轮完整请求相同且都有有效模型回复的共 {len(repeated)} 题，"
                  f"其中分组与位置均相同的 {sum(x['same_groups_and_targets'] for x in repeated)} 题，"
                  f"状态也相同的 {sum(x['same_with_states'] for x in repeated)} 题。", '',
                  '仅比较模型部分，忽略位置排列与理由措辞。调用重放沿用同一份回复，不能当作重新取样。'
                  '请求不同的题目仍可比较原文区间，分歧也可能来自输入变化。', '',
                  '| 题目 | 有差异的请求字段 | 模型分组及位置相同 | 连同状态也相同 |','|---|---|---|---|']
        label = {None:'无有效双份回复',True:'是',False:'否'}
        for x in inputs:
            fields = '相同请求' if x['identical_request'] else ', '.join(x['changed_fields']) or '序列化'
            lines += [f"| {x['id']} | {fields} | {label[x['same_groups_and_targets']]} | {label[x['same_with_states']]} |"]
        lines += ['']
    for shape in sorted({it['shape'] for it in items}):
        rows = [it for it in items if it['shape']==shape]
        counts = Counter(r['comparison'] for r in rows)
        stats[shape] = dict(total=len(rows), categories=dict(counts),
                            different_states=sum(not r['same_states'] for r in rows),
                            exact_and_matched=sum(r['fully_matched'] and r['comparison']=='identical' for r in rows))
        detail = '，'.join(f'{LABELS[k]} {v}' for k,v in counts.items())
        lines += [f"## {shape}　共 {len(rows)} 段", '', f"{detail}。两轮状态集合不同 {stats[shape]['different_states']} 段。", '',
                  f'| 命题 | {left} 轮块与位置 | {right} 轮块与位置 | 范围 | 两轮状态 |',
                  '|---|---|---|---|---|']
        for r in rows:
            def show(side,rnd):
                text = '+'.join(side['blocks']) or '空'
                extra = '（含相邻块）' if side['crossing'] else ''
                return f"[{text}]({rnd}/{r['id']}/report.md)　" + (', '.join(side['targets']) or '空') + extra
            states = ' / '.join('、'.join(STATE[k] for k in r[s]['states']) or '空' for s in ('left','right'))
            lines.append(f"| {r['id']} | {show(r['left'],left)} | {show(r['right'],right)} | "
                         f"{LABELS[r['comparison']]} | {cell(states)} |")
        lines.append('')
    if skipped:
        lines += ['缺少可比较结果的命题　' + '、'.join(skipped)]
    save(directory/'stability.json', dict(rounds=rounds,summary=stats,skipped=skipped,requests=inputs,items=items))
    save(directory/'stability.md', '\n'.join(lines)+'\n')
    return stats


if __name__=='__main__':
    parser = argparse.ArgumentParser(description='对照两轮分块及其实际定位')
    parser.add_argument('directory', type=Path)
    parser.add_argument('--rounds', nargs=2)
    args=parser.parse_args()
    print(compare_run(args.directory,args.rounds))
