from collections import Counter
import json
from pathlib import Path
from uuid import uuid4

STATE = {'matched':'已定位', 'partial':'部分定位', 'undetermined':'未判定'}
ORIGIN = {'model':'模型','program':'程序','unresolved':'未决'}


def save(path, content):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.' + uuid4().hex + '.tmp')
    if not isinstance(content, str):
        content = json.dumps(content, ensure_ascii=False, indent=2) + '\n'
    tmp.write_text(content, encoding='utf-8')
    tmp.replace(path)


def cell(s):
    return str(s).replace('|', r'\|').replace('\n', ' ').replace('<', '&lt;').replace('>', '&gt;')


def counts(rows):
    counter = Counter()
    for row in rows:
        for name in (row['by'], row['status'], 'total'):
            counter[name] += len(row['blocks'])
    return dict(counter)


def correspondence(directory, manifest):
    """Export one record per decision group, preserving shared targets and every source ID."""
    entries, missing = [], []
    lines = ['# 原文逻辑块与形式位置总表', '', '[逐块审阅](review.html)　[批次汇总](report.md)　[机器表](correspondence.json)', '',
             '每行保留一个原始判定组。多个原文块可能合用一行。^ 只取头部，普通字母取完整子树，'
             '外层对象及假设单列。位置编号只在本题所列视图内有效。', '']
    for record in manifest['cases']:
        folder = directory / record['folder']
        if not (folder/'result.json').is_file():
            missing.append(record['folder'])
            continue
        result = json.loads((folder/'result.json').read_text(encoding='utf-8'))
        case = result['case']
        source = {b['id']:b for b in case['nl']['blocks']}
        title = f"{case['round']} / {case['id']}　{case['title']}"
        lines += [f"## [{title}]({record['folder']}/report.md)　{case['active']}", '',
                  '| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |', '|---|---|---|---|---|---|---|']
        for row in result['matches']:
            fragments = [{k:source[b][k] for k in ['id','text','role','source_span']} for b in row['blocks']]
            entries.append(dict(id=case['id'], round=case['round'], view=case['active'], fragments=fragments,
                                result=record['folder']+'/result.json', **row))
            values = [' + '.join(row['blocks']), ' '.join(b['text'] for b in fragments),
                      ' + '.join(row['targets']) or '空', STATE[row['status']], ORIGIN[row['by']], row['reason'],
                      row['remaining'] if row['remaining']!=row['reason'] else '见依据']
            lines.append('| ' + ' | '.join(map(cell,values)) + ' |')
        lines.append('')
    if missing:
        lines.append('缺少结果的输入　'+'、'.join(missing))
    save(directory/'correspondence.json',dict(run=directory.name, entries=entries, missing=missing))
    save(directory/'correspondence.md','\n'.join(lines)+'\n')


def case_report(result):
    case, rows = result['case'], result['matches']
    notes = result['model']
    view = case['views'][case['active']]
    catalog = view['catalog']
    lines = [f"# {case['id']} · {case['title']} · {case['round']} 轮", '',
             f"自然语言 {case['baseline']}　形式视图 {case['active']}　模型 {notes['mode']}", '',
             f"目标 `{view['formula']}`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。"
             "同一行的多个位置共同支持一组原文。", '']
    if notes.get('nonce'):
        lines += [f"ModelBridge 验证码 `{notes['nonce']}`", '']
    if notes.get('repairs'):
        lines += [f"说明文字中的 LaTeX 反斜杠已补转义 {notes['repairs']} 处。[原始回复](response.txt)", '']
    for issue in case['nl']['warnings'] + result['errors']:
        lines += [f'**运行提示**　{cell(issue)}', '']
    for item in case['nl']['issues']:
        lines += ['原分块提示　' + cell(item.get('detail', item) if isinstance(item, dict) else item), '']
    lines += ['## 对应关系', '', '| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |',
              '|---|---|---|---|---|']
    for row in rows:
        reason = row['reason']
        if row['remaining'] and row['remaining'] != reason:
            reason += '　未判定部分 ' + row['remaining']
        lines.append('| ' + ' | '.join(map(cell, [' + '.join(row['blocks']), ' + '.join(row['targets']) or '—',
                    STATE[row['status']], ORIGIN[row['by']], reason])) + ' |')
    lines += ['', '## 原文与候选', '', '| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |', '|---|---|---|---|']
    for block in case['nl']['blocks']:
        shortlist = [h['key'] for h in result['candidates'][block['id']]['ranked'][:6] if h['shared']]
        lines.append(f"| {block['id']} | {block['role']} | {cell(block['text'])} | {', '.join(shortlist) or '—'} |")
    lines += ['', '## 形式位置', '', '| 位置 | 所属 | 表达式 | 节点路径 |', '|---|---|---|---|']
    for key, node in catalog.items():
        lines.append(f"| {key} | {node['within'] or '—'} | {cell(node['text'])} | {', '.join(node['paths'])} |")
    lines += ['', '## 仍未引用的形式位置', '', '、'.join(result['unreferenced']) or '无', '',
              '此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。', '',
              '[机器记录](result.json)']
    return '\n'.join(lines) + '\n'


def batch_report(directory, manifest):
    records = manifest['cases']
    totals = Counter()
    for item in records:
        totals.update(item.get('counts', {}))
    manifest['totals'] = dict(totals)
    skipped = sum('counts' not in item for item in records)
    lines = ['# 逻辑块与 Lean 位置对应', '',
             f"运行 `{directory.name}`　模式 {manifest['mode']}　状态 {manifest['status']}", '',
             f"按原文块统计，共 {totals['total']} 块。已定位 {totals['matched']}，部分定位 {totals['partial']}，"
             f"未判定 {totals['undetermined']}。其中程序直接定位 {totals['program']} 块。", '',
             f'处理 {len(records)} 份输入，其中 {skipped} 份没有产生可计数的块结果。多个块共享一个目标时，逐块计数。', '',
             '| 命题 | 轮次 | 视图 | 回复来源 | 程序 | 模型处理 | 已定位 | 部分 | 未判定 | 验证码 |', '|---|---|---|---|---:|---:|---:|---:|---:|---|']
    if (directory/'review.html').exists():
        links = [('逐块审阅','review.html'),('对应总表','correspondence.md'),('机器表','correspondence.json'),
                 ('旧候选对照','evaluation.md'),('两轮区间对照','stability.md')]
        lines[2:2] = ['　'.join(f'[{title}]({name})' for title,name in links if (directory/name).is_file()), '']
    for item in records:
        cnt = Counter(item.get('counts', {}))
        path = item['folder'] + '/report.md'
        lines.append(f"| [{item['id']}]({path}) | {item['round']} | {item.get('view', '错误')} | {item.get('mode','—')} | "
                     f"{cnt['program']} | {cnt['model']} | {cnt['matched']} | {cnt['partial']} | "
                     f"{cnt['undetermined']} | {item.get('nonce') or '—'} |")
    if manifest.get('source_run'):
        lines += ['', '来源批次　`' + Path(manifest['source_run']).name + '`']
    for record in records:
        if record.get('repairs'):
            lines += ['', f"说明文字转义修复　{record['folder']} 共 {record['repairs']} 处。"]
        for blocks in record.get('disputed',[]):
            lines += ['', f"**未采用的部分候选**　[{record['folder']} {' + '.join(blocks)}]"
                      f"({record['folder']}/report.md) 与另一行的完整定位范围重叠。原判断已保留在机器记录。"]
    lines += ['', '## 运行异常', '']
    lines.extend(f"- {i['round']}/{i['id']}　{e}" for i in records for e in i.get('errors', []))
    if manifest.get('failure'):
        lines += [str(manifest['failure']), '', '[失败日志](failure.log)']
    elif not any(i.get('errors') for i in records):
        lines.append('无。原始分块中的附着冲突另见各题。')
    save(directory/'report.md', '\n'.join(lines)+'\n')
    save(directory/'manifest.json', manifest)
