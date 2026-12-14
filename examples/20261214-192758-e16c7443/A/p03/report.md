# p03 · 光滑向量场的三种刻画 · A 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `A`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `GXES-G5K`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.1 | 已定位 | 模型 | 原文“Let X be a vector field on M”中的 X 对应参数声明 X : Field M，Field M 即 M 上向量场的类型。 |
| b2 | B | 已定位 | 模型 | 分支“(a) X is C^∞”对应 B 的 SmoothField M X；“the following are equivalent”是列举引导语，等价关系由 A 中的关系结构聚合。 |
| b3 + b4 + b5 | ^A | 已定位 | 模型 | ^A 的定义值为 ∀ (c : SmoothChart M) (i : Fin M.dim), SmoothScalarOn M (fun x =&gt; (chartVector M c x (X x)).ofLp i) c.chart.source；其中坐标卡 c 对应 (U, x_i)，指标 i 对应系数 a_i，chartVector 的坐标分量对应由 X\|U = Σ a_i ∂/∂x_i 定义的函数 a_i，SmoothScalarOn … c.chart.source 对应 a_i ∈ C^∞(U)。三块合起来正是该 coefficientsSmooth 定义。 |
| b6 + b7 + b8 | D | 部分定位 | 模型 | 三块合起来给出 (c) 的“V 为 M 中开集、f ∈ C^∞(V)，则 X(f) ∈ C^∞(V)”，整体聚合对应 D 的 ActsSmoothlyOnFunctions M X。　未判定部分 目录中的 D 未展开其内部定义，因而 V 为开集、f 的光滑性以及 X(f) 光滑这三个子条件不能逐项定位。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let X be a vector field on M. | A, parameter.1, B, C, ^A, D |
| b2 | conclusion | the following are equivalent: (a) X is C^\infty | B, C, D, ^A, parameter.1, A |
| b3 | condition | (b) If (U, x1, ..., X_d) is a coordinate system on M, | B, C, D, ^A, parameter.1, parameter.0 |
| b4 | condition | and if {a_i} is the collection of functions on U defined by X\|U=\sum_{i=1}^{d} a_i \partial/\partial x_i, | A, D, C, ^A, B, parameter.1 |
| b5 | conclusion | then a_i\in C^\infty(U) | — |
| b6 | condition | (c) Whenever V is open in M | B, C, D, ^A, parameter.0, parameter.1 |
| b7 | condition | and f\in C^\infty(V), | — |
| b8 | conclusion | then X(f)\in C^\infty(V). | B, C, D, ^A, parameter.1, A |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | M : SmoothManifold | parameter.0 |
| parameter.1 | — | X : Field M | parameter.1 |
| B | A | SmoothField M X | goal.body.0.0 |
| C | A | coefficientsSmooth | goal.body.0.1, goal.body.1.0 |
| D | A | ActsSmoothlyOnFunctions M X | goal.body.1.1 |
| ^A | — | let coefficientsSmooth : Prop := ∀ (c : SmoothChart M) (i : Fin M.dim), SmoothScalarOn M (fun x =&gt; (chartVector M c x (X x)).ofLp i) c.chart.source | goal |
| A | — | let coefficientsSmooth : Prop := ∀ (c : SmoothChart M) (i : Fin M.dim), SmoothScalarOn M (fun x =&gt; (chartVector M c x (X x)).ofLp i) c.chart.source · and(iff(B, C), iff(C, D)) | goal |

## 仍未引用的形式位置

C、parameter.0

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
