"""Serialize Codex's explicit per-case annotations, not a general NLP splitter.

Anchors below are manual boundary decisions. No Lean text is read.
"""
from pathlib import Path
import hashlib
import json

BASE = Path(__file__).resolve().parent
D, C, R, U = 'declaration', 'condition', 'conclusion', 'undetermined'

# Each parent: (start in original input, prefix, [(block start, role)], issues).
# First block start '' means the entire beginning after prefix.
SPECS = {
 'p01': [
  ('Let \\mathcal', '', [('', D)], []),
  ('Let m ', '', [('', D)], []),
  ('Then there exists an integral', 'Then', [('', R)], []),
  ('Indeed,', '', [('', R)], [
   'Indeed 引出的不是单纯重述：包含坐标构造、切片性质和带 if 的附带结论。当前无补充/细化关系字段，保守保留整个句子。',
   '若按分号及 and if 切开，后续 these slices 对前段的引用、坐标存在性覆盖范围无法记录；subject_from 不能承担这些关系。'])],
 'p02': [
  ('Let \\varphi', '', [('', D)], []),
  ('Let X ', '', [('', D), ('and let Y ', D)], []),
  ('If X ', '', [('', C), ('and if X1 ', C), ('then [X,X1]', R)], [
   '可识别两个前提和一个结论，但 schema 没有表示二者合取后共同约束结论的关系；and 与 then 仅留在原文。'])],
 'p03': [
  ('Let X ', '', [('', D)], []),
  ('Then the following', 'Then', [('', R)], [
   '当前没有等价组及成员字段；整段作为一个结论可保留文字，但不能结构化识别 (a)(b)(c)。',
   '(a)(b)(c) 之间无句号，靠编号才能分项；(b)(c) 的 If/Whenever 是项内条件，不能升成整个定理的前提。'])],
 'p04': [
  ('Assume that', '', [('', D), ('that n ', D), ('that P ', D), ('and that d', C)], [
   '同一 Assume 链混合对象引入与对已有对象的限制；按规则选择前三段声明、末段条件，但共享 Assume 以及合取关系未表示。']) ,
  ('Then P ', 'Then', [('', R)], [
   'unique manifold structure 的 such that 限制与 where i 引入的局部说明保留同块；where 不在 explanations 的明确触发词中，未擅自扩展。']),
  ('Moreover,', '', [('', R), ('and the dimension', R)], [
   'Moreover 是附加结论标记但不在 prefix 明示词中，保守留在块内；i 和 P 的跨句承接没有字段。'])],
 'p05': [
  ('There exists', '', [('', R)], [
   '存在唯一的断言包含 such that 后的 (1)(2) 两项限制；当前无带编号的限制组，保留为一个结论。',
   '不能把 d 的描述单独当背景声明，否则可能把“存在唯一这样的对象”降成“已给对象满足性质”；第 (2) 项的 Whenever 只属于该限制项。'])],
 'p06': [
  ('If an abstract', '', [('', C), ('then it ', R), ('and in this manifold', R), ('and hence ', R)], [
   'If 引导主干条件且嵌入对象描述，按条件句处理；“有对象说明则声明”的优先规则仍有重叠。',
   'that is 括号作为条件内解释；where i 保留原块，不自动标注。',
   'it、this manifold structure、hence 表示承接及推论；各结论没有前序声明块可供 subject_from 引用，均留 null。'])],
 'p07': [
  ('Let M ', '', [('', D)], []),
  ('Then the following', 'Then', [('', U), ('(a) ', R)], [
   'the following are equivalent: 是关系引导语，不是对象声明、条件或独立结果项，按 undetermined 保留；(a) 是等价成员而非单独断言为真。']),
  ('(b) There', '', [('', R)], [
   '以句号作为父句边界使等价列表跨父句；当前无法关联其为同一等价组。项内 whenever 保留，不拆成全局条件。',
   '来源的并集公式缺少明显的被并项，按原文保留，不用参考形式化修补。']),
  ('(c) There', '', [('', R)], ['此 conclusion 仅为现有枚举下的成员角色占位，不表示该项无条件成立；等价关系仍需从完整原文恢复。'])],
 'p08': [
  ('Let U ', '', [('', D), ('and let E^k', D)], []),
  ('Then for each', 'Then', [('', R)], [
   'for each k 与存在 h_k 的结构在块内保留；公式又出现 h_(k+1)。当前粗粒度不能区分逐 k 独立选择与整体算子族，不能通过切块补充选择解释。'])],
 'p09': [
  ('Any Clifford', '', [('', R)], [
   'applied to … followed by … 是主语内部修饰，逗号不应拆成独立条件；整句可直接作为结论。',
   'efficiently / in the strong sense 的具体含义来自上下文，不属于切分任务；可切分不代表这些术语已被验证。'])],
 'p10': [
  ('Let R ', '', [('', D), ('and let M ', D)], []),
  ('Then M ', 'Then', [('', R)], ['原文 M free 缺少系词，原样保留，不补 is。']),
  ('In fact,', '', [('', C), ('then x_1', R)], [
   'In fact 是补充/细化而非独立条件内容；无所属字段，只能随 if 前件保留，未增加新的 prefix 词。',
   'whose residue classes … 限定前件中的元素，不按逗号或关系词另拆；此句与上一结论的细化关系没有表示。'])],
 'p11': [
  ('The following', '', [('', U)], [
   '等价引导语混合 concerning a module M 的对象范围；四种现有 role 无法准确表达关系容器，整体 undetermined。']),
  ('(i) ', '', [('', R)], ['(i) 仅是等价成员，不是定理独立断言的结论。']),
  ('(ii) ', '', [('', R)], ['成员与组的从属关系没有字段；for all N 留在成员原文内。']),
  ('(iii) ', '', [('', R)], [
   'in other words 是明显重述，但不在规则明确列出的解释触发词中；保守不填 explanations，并记录需要补充的边界。',
   'Tor-dimension 0 只重述第 (iii) 项，不应成为第四个等价成员。'])],
 'p12': [
  ('Let E ', '', [('', D), ("and let R'", D)], []),
  ('Let f', '', [('', D)], []),
  ('Let x_1', '', [('', D)], []),
  ('Then there exists', 'Then', [('', R)], []),
  ('If F ', '', [('', C), ('then the natural', R)], [
   '条件及结论可以切出，但它与前句是附加陈述还是同一见证下的续句，当前无篇章关系记录。',
   '源文 F 与前文 E 不一致；审校约定明确校正为 E，但本轮以来源文本切分，保留 F 和 finitelly，不偷偷改写。'])],
 'p13': [
  ('Let R ', '', [('', D)], []),
  ('Then there is', 'Then', [('', R)], [
   'say L_1,...,L_s 为存在性结论中的命名，既非事先声明也不在 explanations 已列触发词中，整体保留。']),
  ('If R_i=', '', [('', U), ('then R_i ', R), ('and R is ring', R)], [
   'If R_i=… is the sum … 同时具有显式条件句和构造声明特征，按现有优先规则不能唯一决定，前段标 undetermined。',
   'which is also a ring 和括号说明留在第一个结论块中；R_i 从构造到多个结论的共享关系不等同于 subject_from。']),
  ('Each R_i ', '', [('', R)], ['Each R_i 跨句沿用前面命名，当前无跨句关联字段。']),
  ('If e_i ', '', [('', U), ('then 1=', R), ('and R_i=', R)], [
   'If e_i is its unit element 同时选定对象并引出条件，声明/条件优先级不明，前段标 undetermined。',
   'its 指向前句对象，不能用只允许同句前序声明的 subject_from 表示。']),
  ('We have ', '', [('', R), ('if i', C)], [
   '此处条件后置；可以按原序分成结论和条件，但 schema 没有记录后置条件仅修饰该结论，不能机械按前件先出现处理。'])],
 'p14': [
  ('A bounded', '', [('', R)], [
   '当且仅当及两侧命题整体留在结论中，当前没有 iff 关系和两侧边界。',
   '主语同时携带有界性和对象引入；右侧 its 指代左侧对象。把两边直接切成 condition/conclusion 会误导成单向条件。',
   'discountinuities 按来源保留；不在切分阶段做文字校订。'])],
 'p15': [
  ('Let H ', '', [('', D)], ['Let H … and T… 是一个 Let 引导的复合对象引入，按对象列表不强拆的规则保留；与重复 let 的两块写法粒度不同。']),
  ('Then T ', 'Then', [('', R)], [
   'iff 双侧与右侧 for every … one has … 整体留为结论；无法输出两个对等的待比较成员。',
   'compact 的解释不应在切分阶段展开；需要的是双条件文本关系，而不是术语词表。'])],
}

EXPLANATIONS = {
 'p06': [('(that is,', ') which makes')],
}

def ranges(text, starts):
    positions = []
    cursor = 0
    for anchor in starts:
        pos = cursor if anchor == '' else text.index(anchor, cursor)
        positions.append(pos)
        cursor = pos + max(1, len(anchor))
    assert not text[:positions[0]].strip(), (text, starts)
    return [text[a:b].strip() for a, b in zip(positions, positions[1:] + [len(text)])]

def materialize():
    source = [json.loads(line) for line in (BASE/'source.jsonl').read_text(encoding='utf-8-sig').splitlines() if line.strip()]
    results = []
    for case in source:
        spec = SPECS[case['id']]
        texts = ranges(case['text'], [s[0] for s in spec])
        row = {'id': case['id'], 'sentences': [], 'issues': []}
        number = 0
        for i, (text, (_, prefix, blocks, notes)) in enumerate(zip(texts, spec), 1):
            assert text.startswith(prefix)
            parts = ranges(text[len(prefix):].lstrip(), [b[0] for b in blocks])
            sentence = {'id': f's{i}', 'text': text, 'prefix': prefix, 'blocks': []}
            for fragment, (_, role) in zip(parts, blocks):
                number += 1
                block = {'id': f'b{number}', 'role': role, 'text': fragment, 'subject_from': None, 'explanations': []}
                for start, end in EXPLANATIONS.get(case['id'], []):
                    if start in fragment:
                        a = fragment.index(start)
                        b = fragment.index(end, a) + 1
                        block['explanations'].append(fragment[a:b])
                sentence['blocks'].append(block)
                if role == U:
                    row['issues'].append({'at': block['id'], 'detail': notes[0]})
            for note in notes:
                row['issues'].append({'at': sentence['id'], 'detail': note})
            row['sentences'].append(sentence)
        results.append(row)
    (BASE/'outputs.json').write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    md = ['# 15 条命题逐条试切（v0.7.1）', '', '主 agent 人工按当前规则选定边界；程序仅按选定的原文锚点保存片段。不是自动切分器，也不是 DeepSeek 重复实验。', '', 'D=声明，C=条件，R=结论，U=未定。R 在等价列表中只是现有角色下的占位，不代表每个成员被独立断言为真。', '']
    labels = {D: 'D', C: 'C', R: 'R', U: 'U'}
    for case, row in zip(source, results):
        md += [f'## {row["id"]} — {case["title"]}', '']
        for sentence in row['sentences']:
            md += [f'### {sentence["id"]}（prefix={sentence["prefix"]!r}）', '']
            for block in sentence['blocks']:
                md += [f'**{block["id"]} · {labels[block["role"]]}**', '', block['text'], '']
                if block['explanations']:
                    md += ['解释标注：'+ ' / '.join(block['explanations']), '']
        md += ['**执行中遇到的问题**', '']
        md += [f'- `{issue["at"]}`：{issue["detail"]}' for issue in row['issues']]
        md += ['']
    (BASE/'逐条试切.md').write_text('\n'.join(md), encoding='utf-8')
    print(f'Saved {len(results)} cases')

if __name__ == '__main__':
    materialize()
