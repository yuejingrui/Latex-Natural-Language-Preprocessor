# p14 · Riemann 可积的 Lebesgue 判别准则 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `iff(A, B)`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `F3EQ-YPX`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | A + parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次给出函数 f: [a,b] → ℝ，对应 parameter.2、parameter.0、parameter.1；“bounded”对应 parameter.3 的界条件；“Riemann integrable”对应结论 A（RiemannIntegrableOn f a b）。 |
| b2 | B | 已定位 | 模型 | “its set of discontinuities has Lebesgue measure zero”对应 B：在 Icc a b 上不连续的点集测度 volume 为 0；其中 f、a、b 是承接前块的引用。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | conclusion | A bounded function f: [a,b]\to \mathbb{R} is Riemann integrable | A, parameter.3, parameter.2, B, parameter.1, parameter.0 |
| b2 | conclusion | if and only if its set of discountinuities has Lebesgue measure zero. | B |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | a : ℝ | parameter.0 |
| parameter.1 | — | b : ℝ | parameter.1 |
| parameter.2 | — | f : ℝ → ℝ | parameter.2 |
| parameter.3 | — | bounded : ∃ C, ∀ x ∈ Icc a b, \|f x\| ≤ C | parameter.3 |
| A | — | RiemannIntegrableOn f a b | goal.0 |
| B | — | MeasureTheory.volume {x \| x ∈ Icc a b ∧ ¬ContinuousWithinAt f (Icc a b) x} = 0 | goal.1 |

## 仍未引用的形式位置

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
