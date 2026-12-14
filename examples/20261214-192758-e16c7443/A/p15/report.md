# p15 · Hilbert 空间紧算子的序列刻画 · A 轮

自然语言 v0.8.5-r3　形式视图 expanded　模型 replay

目标 `iff(A, B)`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `VYYM-H43`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.1 + parameter.3 + parameter.4 + parameter.5 | 已定位 | 模型 | 原文首次声明 H 为 Hilbert 空间；parameter.1 给出 H : Type u_2，parameter.3、parameter.4、parameter.5 分别给出 H 的赋范加法交换群、内积空间和完备性实例，共同承载 Hilbert 空间结构。 |
| b2 | parameter.6 | 已定位 | 模型 | 原文 T∈B(H) 首次引入 T；parameter.6 给出 T : H →L[𝕜] H，直接对应 H 上的有界线性算子。H 为再次引用，不另取。 |
| b3 | A | 已定位 | 模型 | 原文“T is compact”对应双条件左支 A，其内容为 IsCompactOperator ⇑T。 |
| b4 | B | 已定位 | 模型 | 原文双条件右支“对每个弱收敛序列 x_n→x，有 Tx_n→Tx”由整树 B 承载：B 含量词头 ^B、弱收敛条件分支 C（展开为对所有有界线性泛函 ℓ 的标量收敛）以及强收敛结论分支 E；B 是包含这些必要绑定的最小完整子树。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let H be a Hilbert space | parameter.4, parameter.5, parameter.1, parameter.3, parameter.6, A |
| b2 | declaration | and T\in B(H). | parameter.6, A, E, B, parameter.1, parameter.3 |
| b3 | conclusion | T is compact | A, E, parameter.6, B |
| b4 | conclusion | if and only if for every weakly convergent sequence x_n\to x, one has the strong convergence Tx_n\to Tx. | B, C, ^B, E, parameter.6, ^C |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | 𝕜 : Type u_1 | parameter.0 |
| parameter.1 | — | H : Type u_2 | parameter.1 |
| parameter.2 | — | 实例 2 : RCLike 𝕜 | parameter.2 |
| parameter.3 | — | 实例 3 : NormedAddCommGroup H | parameter.3 |
| parameter.4 | — | 实例 4 : InnerProductSpace 𝕜 H | parameter.4 |
| parameter.5 | — | 实例 5 : CompleteSpace H | parameter.5 |
| parameter.6 | — | T : H →L[𝕜] H | parameter.6 |
| A | — | IsCompactOperator ⇑T | goal.0 |
| D | C | Tendsto (fun n =&gt; ℓ (s n)) atTop (𝓝 (ℓ x)) | goal.1.body.body.premise.expanded.body |
| ^C | B | ∀ ℓ : H →L[𝕜] 𝕜 | goal.1.body.body.premise.expanded |
| C | B | ∀ ℓ : H →L[𝕜] 𝕜 · D | goal.1.body.body.premise.expanded |
| E | B | Tendsto (fun n =&gt; T (s n)) atTop (𝓝 (T x)) | goal.1.body.body.body |
| ^B | — | ∀ s : ℕ → H, x : H | goal.1, goal.1.body |
| B | — | ∀ s : ℕ → H, x : H · implies(C, E) | goal.1 |

## 仍未引用的形式位置

parameter.0、parameter.2

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
