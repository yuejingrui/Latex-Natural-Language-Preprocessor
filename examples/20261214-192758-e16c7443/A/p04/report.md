# p04 · 正则水平集的唯一流形结构 · A 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `A`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `U93A-YZ4`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次明写映射源 M^c、目标 N^d 与 ψ: M^c→N^d 且为 C^∞；分别对应 M、N 的声明、ψ 的类型及 SmoothMap 条件。 |
| b2 | parameter.4 | 已定位 | 模型 | 原文“n is a point of N”对应参数 n : N.carrier。 |
| b3 | ^A + parameter.5 | 已定位 | 模型 | 原文首次定义 P = ψ⁻¹(n) 并称其非空；let 头 ^A 承载 P 的定义，parameter.5 承载 Nonempty 条件。 |
| b4 | parameter.6 | 已定位 | 模型 | 原文对 m∈P（即 ψ m = n）要求 dψ 满射；parameter.6 正是对所有 m 在 ψ m = n 条件下 mfderiv 满射的量词化条件。 |
| b5 | ^B + F | 已定位 | 模型 | “P has a unique manifold structure”中的存在由存在量词头 ^B 承载，唯一性由对所有 T 满足相应浸入条件时 SameStructure S T 的 F 承载；具体性质留给后续块。 |
| b6 | C | 已定位 | 模型 | 原文“such that (P,i) is a submanifold of M, where i is the inclusion map”对应 C 中 S.manifold 到 M 的 Immersion，映射为包含映射 subsetInclusion。 |
| b7 | D | 已定位 | 模型 | 原文“i: P→M is actually an imbedding”对应 D 的 Topology.IsEmbedding，作用对象是包含映射 subsetInclusion。 |
| b8 | E | 已定位 | 模型 | 原文“dimension of P is c-d”对应 E 中 S.manifold.dim = M.dim - N.dim。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Assume that \psi: M^c \to N^d is C^\infty, | parameter.2, parameter.6, parameter.3, parameter.5, E, B |
| b2 | declaration | that n is a point of N, | parameter.4, parameter.5, parameter.6, E, parameter.1, parameter.2 |
| b3 | declaration | that P = \psi^-1(n) is non-empty, | C, D, E, G, H, ^A |
| b4 | declaration | and that d\psi: M_m\to N_{\psi(m)} is surjective for all m\in P. | parameter.6, parameter.2, F, B, E, A |
| b5 | conclusion | P has a unique manifold structure | F, B, A, H, ^B, ^F |
| b6 | condition | such that (P,i) is a submanifold of M, where i is the inclusion map. | parameter.3, G, C, D, F, B |
| b7 | conclusion | Moreover, i: P\to M is actually an imbedding, | parameter.2, parameter.6, C, D, E, H |
| b8 | conclusion | and the dimension of P is c-d. | C, D, E, H, G, ^A |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | M : SmoothManifold | parameter.0 |
| parameter.1 | — | N : SmoothManifold | parameter.1 |
| parameter.2 | — | ψ : M.carrier → N.carrier | parameter.2 |
| parameter.3 | — | hψ : SmoothMap M N ψ | parameter.3 |
| parameter.4 | — | n : N.carrier | parameter.4 |
| parameter.5 | — | hne : (ψ ⁻¹' {n}).Nonempty | parameter.5 |
| parameter.6 | — | hregular : ∀ (m : M.carrier), ψ m = n → Function.Surjective ⇑(mfderiv% ψ m) | parameter.6 |
| C | B | Immersion S.manifold M (subsetInclusion M P S) | goal.body.body.0 |
| D | B | Topology.IsEmbedding (subsetInclusion M P S) | goal.body.body.1.0 |
| E | B | S.manifold.dim = M.dim - N.dim | goal.body.body.1.1.0 |
| G | F | Immersion T.manifold M (subsetInclusion M P T) | goal.body.body.1.1.1.body.premise |
| H | F | SameStructure S T | goal.body.body.1.1.1.body.body |
| ^F | B | ∀ T : ManifoldOn ↑P | goal.body.body.1.1.1 |
| F | B | ∀ T : ManifoldOn ↑P · implies(G, H) | goal.body.body.1.1.1 |
| ^B | A | ∃ S : ManifoldOn ↑P | goal.body |
| B | A | ∃ S : ManifoldOn ↑P · and(C, D, E, F) | goal.body |
| ^A | — | let P : Set M.carrier := ψ ⁻¹' {n} | goal |
| A | — | let P : Set M.carrier := ψ ⁻¹' {n} · B | goal |

## 仍未引用的形式位置

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
