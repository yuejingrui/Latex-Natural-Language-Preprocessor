# 自然语言逻辑块与 Lean 子树匹配

**[打开 15 题双轮对照页](examples/20261214-192758-e16c7443/review.html)**　[对应关系总表](examples/20261214-192758-e16c7443/correspondence.md)　[机器可读 JSON](examples/20261214-192758-e16c7443/correspondence.json)　[逐题审阅](逐题审阅.md)

2026-12-14 的交付结果来自 30 份真实模型回复，按修订后的范围校验规则离线重放。167 个块合计 148 个判定组，136 块已定位、28 块部分定位、3 块未判定。[汇总与验证码](examples/20261214-192758-e16c7443/report.md)　[旧候选对照](examples/20261214-192758-e16c7443/evaluation.md)　[两轮原文区间](examples/20261214-192758-e16c7443/stability.md)　[核验记录](examples/20261214-192758-e16c7443/verification.json)

本模块将已切分的自然语言逻辑块匹配到 Lean 子树，可直接建树，也可读取已有形式树。对应表记录选取范围、依据和未判定部分。这里的“已定位”限定在当前提供的定义层级，不能据此推断命题等价、翻译保真或证明正确。

## 从 Lean 建树到匹配

[formal_pipeline](formal_pipeline/README.md) 从已编译的 Lean 工程提取声明、假设、量词和局部绑定，生成结论子树并核验。准备好自然语言分块和工程后，在根目录运行 `python -B -X utf8 run.py --build-formal --mode program` 即可用本次新树生成对应表。改用 `--mode flash` 可让模型判断剩余项。省略 `--build-formal` 时沿用配置中的已有形式树。仅安装 Lean 4.36.0 和 Python 后，可用 `python -B -X utf8 formal_pipeline/test_end_to_end.py` 跑通独立示例。

[运行入口](run.py)　[提示词](prompts/match.md)　[模型调用说明](模型调用说明.md)　[修改前的错误审阅](审阅记录.md)　[测试与已知问题](测试与已知问题.md)

## 怎样读一条对应

先读自然语言块，分清当前块自己表达了哪些限定，又有哪些内容另起一块。再看 Lean 树里最小的可见承载范围。若必要信息在目标树外，外层声明和假设也能与树内位置组成一行。

| 形式位置 | 取到的内容 |
|---|---|
| `K` | 以 K 为根的整棵子树。若 K 是原子，只取这片叶子 |
| `^K` | K 的量词或 let 头，包括绑定、类型及可见的定义值。正文仍可被其他块使用 |
| `parameter.n` | 外层单个组件，可能是对象声明、类型类实例、条件或假设 |
| `^K + L` | 同一行的一组位置。若 L 是 K 的一个条件分支，K 的其他分支不在这个范围内 |
| 多个原文块共用一行 | 这些块合看才有依据定位的范围。不能自动把整行的每个目标再分给每一个块 |

例如“任取一个对象，若它满足条件，则有结论”写成一个块，完整量词树可一次选中。当前件和结果分块时，可由前块取头和条件分支，后块单取结果。若形式侧只给出命名谓词，几个原文限制可能只能共同指向该谓词。此时保留能够定位的层级，内部判不清时写入剩余疑点。

审阅页中选择原文块、形式位置或表格行可核对相应范围。选择“当前块的提取与检索依据”可查看表面线索和排序靠前的候选。“全批疑点”按判定组跳转到部分定位和未判定项。切换分块轮次沿原文去空白后的起点寻找相应块。旧分析候选只会在独立对照后显示，不参与运行。

## 处理顺序

| 步骤 | 自动处理内容 | 边界 |
|---|---|---|
| 读取与核对 | [inputs.py](matching/inputs.py) 核对命题编号、句前缀及文本覆盖，保存原文区间。校验形式树归属、作用域、可达性和重复出现路径 | 跨块附着冲突作为警告保留。输入结构损坏时明确报告失败 |
| 提取表面线索 | [features.py](matching/features.py) 提取显式符号、声明片段、公式片段、术语、运算符和量词提示。统一部分 LaTeX、希腊字母和数字下标 | 不补隐式量词，不重建整套原文谓词树。下标基名只作检索线索 |
| 检索位置 | [candidates.py](matching/candidates.py) 逐题索引头部、完整子树及外层。沿 let 引用加入定义线索。较少见的共享词权重较高 | 符号相同、角色相同、排名第一、仅剩一个位置都不能直接判定 |
| 选择范围 | 利用局部附着、量词、正文归属生成头加分支、同域合取及外层组合。完整目录保留给模型 | 不用一对一假设，不把跨题或跨视图的相同字母当成同一个位置 |
| 程序直接判定 | [decisions.py](matching/decisions.py) 只接纳完整短公式、简单主谓短句及有序关系短句中的唯一可靠位置。判定要求对齐显式变量及可见参数 | 声明、带附属块的头、否定歧义、重名变量、多个竞争位置及程序行争用同一目标时回退 |
| 模型决定剩余项 | [payload.py](matching/payload.py) 将一题一轮的待判块、已锁定项、原文、关系、位置目录及检索建议交给模型。模型可选排名外的位置 | 只做一次剩余项判读。返回后校验 JSON、合法引用和范围冲突，不再对模型的语义判断做约束求解 |
| 汇总 | [report.py](matching/report.py) 生成逐题记录和对应总表。[review.py](review.py) 生成离线交互页 | 已定位、部分定位、未判定分别统计。程序、模型、未决也分列 |

排序在同题内进行。每条共用线索的稀有度为 `1 + log₂((目录大小 + 1) / (含该线索的位置数 + 1))`。术语、变量、运算符、下标基名的权重依次为 2、1、0.7、0.4。另有角色、量词、附着和子树规模调节。数字仅供检索，不是置信概率。模型收到排名前六中有共用线索的键和至多四组范围建议，以及完整位置目录。

## 运行

下载本分支后可直接在浏览器打开 [review.html](examples/20261214-192758-e16c7443/review.html)，也可在 GitHub 阅读[逐题报告](examples/20261214-192758-e16c7443/report.md)。两种方式都无需安装模型服务。`examples/` 只收录最终批次，原始请求、回复和匹配结果均保留。记录中的输入文件与来源批次路径已转换为相对项目根目录的路径。历史试跑、日志、机器配置和上游工作区数据未随分支发布。

在本目录使用 PowerShell。离线途径只用 Python 标准库，实际测试环境为 Python 3.13。真实模型调用另需本机已配置的 ModelBridge 和支持 TypeScript 的 Node.js，本次使用 Node.js 24。无须启动网页服务或重新运行 Lean。

```powershell
python -B -X utf8 -m unittest discover -s tests
```

以上测试使用独立构造的输入。运行下列命令前，需要先按“换入其他命题”配置两侧的上游文件。默认的 [inputs.json](inputs.json) 指向原研究工作区中本模块的同级目录。

```powershell
python -B -X utf8 run.py --mode program
python -B -X utf8 run.py --mode flash
```

`program` 离线生成待发请求，未启用模型的剩余块统一标为未判定。`flash` 会向已配置的服务发送待判内容。仅需部分输入时可附加 `--rounds A` 和 `--ids 题号1 题号2`，按实际目录名替换。未指定时按配置发现所有命题及轮次。

每次执行都在 `runs` 下新建独立目录，首行打印路径，最后更新 `latest.json`。该指针只标记最近结束的一次运行，也可能指向试跑或重放。无运行异常时退出码为 0，仍可有未判定的数学内容。存在输入、模型、校验等异常时查阅批次状态、逐题报告及日志。

以下命令中将 `<批次号>` 替换为目标目录名。重放和补跑也会生成新目录，继续评测时要选对应的新目录。

```powershell
$run = 'runs/<批次号>'
python -B -X utf8 run.py --mode replay --replay $run
python -B -X utf8 run.py --mode resume --replay $run
python -B -X utf8 evaluate.py $run
python -B -X utf8 stability.py $run
python -B -X utf8 review.py $run
python -B -X utf8 verify.py $run
```

- `replay` 从同请求的原始回复重新解析，离线进行。`resume` 仅补已结束的真实批次中请求相同且没有收到正文的项，可能产生新调用。两者都拒绝套用已改变的请求。
- `evaluate.py` 仅供已有分析候选的独立对照，默认读取此前保存的 observations.json。新数据不需要这一步。可用 `--reference` 显式指定同格式对照材料。
- `stability.py` 按共同原文区间对照两个分块轮次。多于两个轮次时用 `--rounds` 指定两个轮次。分块不同可比较目标并集，跨区间的合并行另列。
- `review.py` 从现有结果重新生成离线页和总表，适合在补充对照后刷新链接。
- `verify.py` 核验成功批次、输入摘要、请求、原始响应、位置、分组与总表。给重放目录附加 `--against 原批次路径` 可比较两次判定及验证码，原始文件应仍可访问。

### 在原工作区复现本次交付

完整重放需要原分块和形式树。最后一步还需要历史对照材料。分支内的示例可以直接作为回复来源。`verify.py` 运行在新生成的目录上，避免把归档中的相对路径与本地生成的绝对路径直接比较。

```powershell
python -B -X utf8 run.py --mode replay --replay examples/20261214-192758-e16c7443
$replayed = 'runs/' + (Get-Content -Raw -LiteralPath latest.json | ConvertFrom-Json).run
python -B -X utf8 verify.py $replayed
python -B -X utf8 stability.py $replayed
python -B -X utf8 evaluate.py $replayed
```

这一组命令不调用模型。第一条读取留存的服务回复，第二条取新批次名，第三条检查批次内部一致性，后两条补充两轮对照和旧分析对照。

## 换入其他命题

复制 [inputs.json](inputs.json) 为新配置，传入 `--config 路径`。配置中的相对路径以该配置文件为基准。`baseline` 是自然语言标识，`rounds` 将轮次名映射到分块目录，`formal` 指向保存形式树的批次。每个命题使用双方共有的编号，程序没有预置题号列表。目录与文件沿用以下上游格式。

```text
分块目录/<命题编号>.json
形式批次/<命题编号>/structure.json
形式批次/<命题编号>/conclusion/conclusion.json
形式批次/<命题编号>/conclusion_expanded/conclusion.json    可选
```

自然语言读取 sentences、prefix、blocks、role、declaration_spans、subject_from 和 relations。形式侧读取 external_components、blocks、relations、root、scope、references、occurrences 等。`structure.json` 中的 natural_language 用作原文。原文位置 source_span 按 Unicode 码点从零计数、左闭右开，span 去除空白后计数。

默认 `--view auto` 优先已有的一层展开，否则保留原视图。`--view original` 强制原视图，`--view expanded` 在没有展开输入时会报告缺失。建树时可用 `--unfold` 指定允许展开一层的定义全名。

## 结果文件

| 文件 | 内容 |
|---|---|
| review.html | 双栏审阅，可离线打开 |
| correspondence.md、correspondence.json | 全部判定组、块号、原文、范围、状态、来源、理由、剩余疑点。机器表另带位置路径、绑定和区间 |
| report.md、manifest.json | 运行来源、统计、逐题入口、错误、模型用量及验证码。清单另记配置与代码摘要 |
| prompt.md | 本批运行的提示词快照 |
| 轮次/命题/result.json | 两侧材料、候选排序、组合建议、模型元数据、最终匹配和未引用位置 |
| 轮次/命题/request.json、response.txt、events.jsonl | 分别按实际执行保存请求、原始回复和调用事件。异常见 failure.log |
| evaluation.md、stability.md 与对应 JSON | 可选的旧候选重合情况和两轮区间对比 |
| verification.json | 通过完整性核验时的计数及验证码 |

**使用约束**　外层背景经常没有独立的原文块。未引用的形式位置只说明没有被本次结果选中。一个位置被不同原文块复用时保留复用标记。模型输出引用不存在、父子范围争用或缺行时，受影响的内容回到未判定。仅当一行明确、另一行部分定位且两行取了相交的不同键，保留独立有效的明确行。未采用的部分候选仍可在 `disputed` 查看。
