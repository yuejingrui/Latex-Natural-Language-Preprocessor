# 建树说明（agent_b）

输入：`rules.md` v0.5、`cases.json`（15 条）。输出：`outputs.json`，15 个元素，顺序与输入一致。

## JSON 语法

首次完整语义产出写入 `outputs.json`。写入过程因单次工具调用内容过长而分块落盘，但 15 棵树均为手工推理结果，未用脚本生成逻辑树；校验后未改写任何语义。无纯 JSON 语法错误需要修复。

## 规则未明确处的处理（规则歧义）

1. **局部定义在 `definitions` 中的节点形态**：rules.md 只规定 `Let` 的 `args=[value,body]`，未规定“谓词/关系定义”如何落在 `definitions` 数组。本产出统一用 `Forall`（或外层 `Iff`）+ `Iff(Definiendum, Definiens)` 表示，定义节点 ID 作为相应算符的 `basis`。`Let` 未用于此类定义。
2. **匿名函数 `x ↦ g(f(x))`**：rules.md 未给 Lambda 节点。p13 用绑定节点 `{"op":"Lambda","bind":[...],"args":[body]}` 表示该函数，再作为 `Injective` 的参数。Lambda 未登记为算符。
3. **参数自带的性质**：p12“injective function”、p21“surjection”、p23“nondecreasing”在句法上是参数修饰语。本产出把参数登记到 `parameters`/`objects`，把性质放入 `assumptions`（p23 另在 `definitions` 中给出 Nondecreasing 的含义）。
4. **局部定义符号的作用域**：rules.md 要求局部定义变量作用域为“定义后的正文”，但 `definitions` 与 `assumptions/conclusion` 平级，没有单一的“正文”节点。本产出把 Even、R、Preimage、Nondecreasing 的 `scope.at` 设为当前命题 ID，定义形参设为对应绑定节点 ID。
5. **`Eq`/`Le`/`Lt` 的归类**：rules.md 第 8 条直接把 `Eq`、`Lt` 写作节点名，故按逻辑关系名使用；其中 `Le`、`Lt` 同时登记进 `operators`（`basis=standard`），`Eq` 作为核心逻辑等词不登记。整数与自然数上的 `+` 因类型/含义不同使用不同算符 ID（`AddNat`/`AddInt`），`-` 用 `SubInt`。
6. **p21 的 `iff` 辖域**：原文为“For every y, P(y) implies Q(y) if and only if for every x, ...”。按逗号与两个完整量化句并列，取 `Iff(Forall y(...), Forall x(...))`，而非 `Forall y(Iff(...))`；后者会迫使所有 y 一致，非原意。
7. **p20 的性质定义**：Reflexivity/Symmetry/Transitivity 各自针对本命题的 R 定义，三处绑定的 x/y/z 作用域不同，分别登记为不同对象 ID。
8. **p25 “that solution”**：以“唯一解存在”与“任一解等于 b-a”两个合取支表示（`ExistsUnique` + `Forall` 蕴含），未把 `x=b-a` 塞进唯一性条件内部。
9. **p05 定义位置**：原文定义句在结论句之后；按 `tree` 的固定分区放入 `definitions`，不改变其语义作用范围。
10. **p24 两个存在性前提**：作为 `assumptions` 数组的两个独立元素，而非合并为一个 `And` 节点。
