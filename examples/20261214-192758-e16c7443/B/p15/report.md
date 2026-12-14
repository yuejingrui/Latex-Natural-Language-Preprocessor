# p15 · Hilbert 空间紧算子的序列刻画 · B 轮

自然语言 v0.8.5-r3　形式视图 expanded　模型 replay

目标 `iff(A, B)`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `CH9A-FGM`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.1 + parameter.3 + parameter.4 + parameter.5 | 已定位 | 模型 | 原文“Let H be a Hilbert space”首次引入 H；parameter.1 给出 H 的类型，parameter.3、parameter.4、parameter.5 分别给出范数加法群、内积空间和完备性，对应 Hilbert 空间的结构。 |
| b2 | parameter.6 | 已定位 | 模型 | 原文“T∈B(H)”首次引入算子 T；parameter.6 的 T : H →L[𝕜] H 正对应 H 上有界线性算子。 |
| b3 | A | 已定位 | 模型 | 原文“T is compact”对应目录 A 的 IsCompactOperator ⇑T。 |
| b4 | B | 已定位 | 模型 | 原文从“for every weakly convergent sequence x_n→x”到“Tx_n→Tx”同时给出序列与极限的量词、弱收敛条件及强收敛结论，完整对应 B 的整棵子树；B 内 C、D 承载由线性泛函刻画的弱收敛，E 承载强收敛。 |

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
