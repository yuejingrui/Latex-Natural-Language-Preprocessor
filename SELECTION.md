# 选句

从切分产物里挑出论文的命题，产出 `selection.jsonl`：每条命题有哪些句子、每句在命题里起什么作用、需要带上哪些正文上下文、约定和被引用的内容。比如 `\begin{theorem}Let $X$ be compact. Then $X$ is bounded.\end{theorem}` 会成为一条 `purpose: assertion` 的命题，第一句 `role: premise`、第二句 `role: conclusion`。

只有措辞或结构能确定、没有第二种读法的才由脚本判定；其余写成选项固定的问题交给模型或人。选句不调用模型，也不依赖任何形式化结果。

## 运行

输入是切分的输出目录 `OUT`（`sentences.jsonl`、`formulas.json`、`content_blocks.json`、`split_status.json`）。

```sh
python3 scripts/selection.py --run OUT --paper ID              # 选句，写出待答问题
python3 pipeline/scripts/ask_select.py --run OUT               # 按种类列出未答的问题
python3 pipeline/scripts/ask_select.py --run OUT --answer      # 问模型，答案写入 OUT/selection_answers.json
python3 pipeline/scripts/ask_select.py --run OUT --merge       # 带着答案重跑 selection.py
```

`--paper` 省略时取 `OUT` 的目录名。`selection.py` 只用 Python 标准库；同一输入跑两次结果逐字节相同。`ask_select.py` 使用 `pipeline/scripts/pending_names.py` 的模型配置，可用 `--backend`、`--model`、`--limit`、`--workers` 调整。

答案按问题 id 保存。id 由问题种类、单元、句子和句子原文算出，重新切分后原文变了，旧答案自动失效。回填可能产生新问题（例如一个单元的用途答出后，它的句子需要判断角色），`--merge` 后若还有未答的问题会提示再跑一次 `--answer`。

## 输出

| 文件 | 内容 |
|---|---|
| `selection.jsonl` | 一行一条命题：`id`、`env`、`purpose`、`asserted`、`section_scope`、`sentences`（每句带 `role` 与 `role_by: rule/model`）、`items`、`context_candidates`、`context`、`conventions`、`carried`、`unresolved_refs`、`cites`、`footnotes`、`owned_by`、`flags` |
| `selection_llm_todo.json` | 未答的问题：`id`、`kind`、`unit`、`sid`、`question`、`options`、`evidence`（句子 id） |
| `selection_prose.jsonl` | 判为需要保留的正文段落：`unit`、`sids`、`kind`、`section`、`by` |
| `selection_todo.json` | 用途归不了类、也还没答的单元 |
| `selection.meta.json` | 计数：命题、条目、各角色、待答角色、各类问题、带上的引用（按种类）、对不上的引用、账本各项 |

正文段落不进 `selection.jsonl` 的命题流：正文里的结论要不要当作命题，会改变下游的输入，需要单独决定。

## 规则

| 规则 | 脚本判定 | 交给模型 |
|---|---|---|
| 1 命题与条目 | 一个定理类单元是一条命题；`thm/item2` 等条目单元并回所属命题。`/item1` 里句首没有条目编号的句子是命题正文（前提或引出条目的句子），不算条目 | — |
| 1.4 嵌套 | 外层是命题、内层不是时，内层句子记入外层的 `owned_by` | 内外都是命题时：并入还是分开 |
| 2 用途 | 环境名在精确名单里：`theorem`、`lemma`、`proposition`、`corollary`、`claim`、`sublemma`、`fact`、`observation` 为断言；`definition`；`notation`、`convention`、`terminology` 为记号；`assumption`、`hypothesis`、`setting`、`setup` 为设定；`conjecture`、`question` 为未断言。`remark`、`example`、`proof` 等不保留 | 名单外的环境 |
| 3 保留与断言 | 保留断言、定义、记号、设定、未断言五类；未断言的 `asserted: false` | — |
| 4 句子角色 | 只公式的句子为 `formula`，只引用的为 `reference`；后面紧跟条目、内容为 `Then` 或以冒号结尾的 `Then … the following` 为 `leadin`；其余按 `data/selection_markers.json` 里 `certainty: certain` 的句首词判 | 其余句子 |
| 5 上下文 | 只生成候选：命题之前、同节或上级节、句首为 `Let`、`Denote`、`Fix`、`We define` 等或含 `we say`、`is called` 的正文句 | 每个候选是否需要 |
| 6 约定 | 句首为 `Throughout`、`Henceforth`、`From now on`、`Unless otherwise stated` 的是约定；句中写明 `this paper`、`the paper`、`this section` 等时直接定范围 | 没写明范围的：全文、本节，还是本节此后（答本节此后时，只挂到该句之后的命题） |
| 7 引用闭包 | `\ref` 指向命题时带上它的句子和全部条目；指向条目、其他单元或公式标签时带上对应句子。只展开一层 | — |
| 8 后置定义 | 句中 `, where` 之后有公式或引用时标 `has_where`，句子不拆 | — |
| 9 引言重述 | 节标题含 `Introduction` 的命题标 `in_introduction`；与后文命题词重合度不低于 0.5 的生成候选对 | 候选对是否同一条命题 |
| 10 脚注 | 已解析的脚注块作为命题的 `footnotes` 保留 | — |
| 11 正文段落 | 一句都没被以上规则用到、且不全是公式或引用的正文段落出题 | 段落类型与是否保留 |

规则 4 的判定条件：定义词只在定义类命题里用，其余词只在非定义类命题里用；接续词不用于命题首句；结论词不用于紧接条目之前的句子；含 `if`、`then`、`unless`、`whenever` 的句子不按前提词判。

## 关键词表

`data/selection_markers.json` 每条有 `kind`、`regex`、`position`、`certainty`、`condition`、`meaning`、`example`。选句只用 `certainty: certain` 的角色词（前提、结论、接续、定义四类）；`candidate` 的词不参与判定，只作为扩表的候选。要让一个词参与判定，把它改为 `certain` 之前应确认它在命题里没有第二种读法。

## 问题种类

| `kind` | 问什么 | 选项 |
|---|---|---|
| `purpose` | 名单外的环境是什么 | `assertion`、`definition`、`notation`、`setup`、`open`、`drop`、`abstain` |
| `nested` | 内层命题是否并入外层 | `merge`、`separate`、`abstain` |
| `role` | 句子在命题里的作用 | `premise`、`conclusion`、`continuation`、`definition`、`leadin`、`abstain` |
| `context` | 理解命题是否需要该候选句 | `need`、`not-needed`、`abstain` |
| `convention_scope` | 约定的范围 | `paper`、`section`、`from-here`、`abstain` |
| `restated` | 两条命题是否相同 | `same`、`different`、`abstain` |
| `paragraph` | 正文段落的类型与是否保留，两个字段分开答 | `kind`：`definition`、`assertion`、`setup`、`argument`、`navigation`、`other`；`keep`：`yes`、`no`、`abstain` |

`abstain` 和无效答案不写入，问题保持未答。模型答案在产物里标 `by: model`，与规则判定分开。

## 账本

写入 `data/issue_kinds.json` 登记的种类，均为 `gate: none`：

| 种类 | 含义 |
|---|---|
| `select:paper-pending` | 整篇不足十句或有待执行的 TeX 块，跳过选句 |
| `select:no-purpose` | 用途归不了类、尚未答复的单元 |
| `select:role-pending` | 角色未定的句子 |
| `select:ref-unresolved` | `\ref` 目标不是单元、条目或公式标签 |
| `select:self-enclosed` | 句子的外层单元链包含它自己，该项跳过 |
| `select:llm-pending` | 仍有未答的问题 |
| `select:paragraph-pending` | 仍有未答的正文段落问题 |

## 测试

```sh
python3 tests/probe_select.py
```

夹具写在探针内，不调用模型。覆盖条目并回与引导句、角色判定、名单外环境、上下文候选、约定范围、嵌套、引言重述、引用闭包与脚注、正文段落题、两次运行逐字节相同、各类答案的回填，以及未切分的论文被跳过。

## 已知限制

- 机械判定的角色只核对过结构事实，没有人工抽检语义；模型答案同样没有人工抽检。
- 上下文候选只看句首触发词和章节前缀，候选之外的必要上下文不会被问到；正文段落题部分弥补了这一点。
- 引言重述只按词重合度生成候选，改写较大的重述会漏掉。
- `\ref` 指向节、图或条目标签时，切分产物里没有这些标签，记为对不上的引用。
