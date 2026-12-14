# p03 · 光滑向量场的三种刻画 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `A`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `7GLP-GLB`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.1 | 已定位 | 模型 | 原文“Let X be a vector field on M”首次明写 M 与 X：parameter.0 声明 M : SmoothManifold，parameter.1 声明 X : Field M；向量场的类型由此对应，C∞ 性质不在本块。 |
| b2 | B | 部分定位 | 模型 | “(a) X is C^∞”直接对应等价式的首项 B = SmoothField M X，取该项不占用后文独立展开的分支。　未判定部分 “the following are equivalent”对应的外层 and(iff(B,C), iff(C,D)) 只出现在整棵 A 中；取 A 会覆盖后文独立分支，目录中没有仅表示该外层等价连接的最小键，故外层等价关系未定位。 |
| b3 + b4 + b5 | ^A + C | 已定位 | 模型 | 三块合述分支 (b)：c : SmoothChart M 对应坐标系统；fun x =&gt; (chartVector M c x (X x)).ofLp i 对应 X 在坐标卡中的系数 a_i；SmoothScalarOn ... c.chart.source 对应所有 a_i ∈ C^∞(U)。C 是等价式中的命名命题 coefficientsSmooth，^A 的 let 定义值直接承载这些量词与光滑性条件。 |
| b6 + b7 + b8 | D | 部分定位 | 模型 | 三块合述分支 (c)：V 开于 M、f ∈ C∞(V) 时 X(f) ∈ C∞(V)，整体对应等价式中的命名命题 D = ActsSmoothlyOnFunctions M X。　未判定部分 目录中的 D 只有不透明名称，未展开 V 为开集、f 光滑及 X(f) 光滑等内部条件，无法逐项定位。 |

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

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
