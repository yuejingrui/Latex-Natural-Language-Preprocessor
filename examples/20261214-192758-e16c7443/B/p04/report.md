# p04 · 正则水平集的唯一流形结构 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `A`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `LDDB-84M`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次明写 ψ: M^c→N^d 且为 C∞；parameter.0、parameter.1 分别声明流形 M、N，parameter.2 给出 ψ : M.carrier→N.carrier，parameter.3 给出 SmoothMap M N ψ。 |
| b2 | parameter.4 | 已定位 | 模型 | 原文“n is a point of N”对应 parameter.4 的 n : N.carrier。 |
| b3 | ^A + parameter.5 | 已定位 | 模型 | 原文定义 P = ψ^-1(n)，对应 ^A 的 let P : Set M.carrier := ψ ⁻¹' {n}；非空条件对应 parameter.5 的 (ψ ⁻¹' {n}).Nonempty。 |
| b4 | parameter.6 | 已定位 | 模型 | 原文对 m∈P 要求 dψ: M_m→N_ψ(m) 满射；parameter.6 为 ∀m, ψ m = n → Function.Surjective (mfderiv ψ m)，其中 ψ m = n 即 m∈ψ^-1(n)。 |
| b5 | ^B + F | 已定位 | 模型 | “has a ...”由 ^B 的 ∃ S : ManifoldOn ↑P 承载；“unique manifold structure”的唯一性由 F 的 ∀T, 在 T 的包含映射为浸入时推出 SameStructure S T 承载。 |
| b6 | C | 已定位 | 模型 | “such that (P,i) is a submanifold of M”中使包含映射成为子流形结构的要求对应 C 的 Immersion S.manifold M (subsetInclusion M P S)；后文 b8 再单独给出 imbedding。 |
| b7 | C + D | 部分定位 | 模型 | C、D 中的 subsetInclusion M P S 是原文 i 的实际出现；G 中同类表达式处于不同局部绑定 T 下，不能当作原文的 i。　未判定部分 目录没有 i 的独立声明或映射类型绑定，只能定位到 C、D 中内联的 subsetInclusion M P S，无法将“i 为包含映射”从整棵浸入或嵌入谓词中单独取出。 |
| b8 | D | 已定位 | 模型 | “i: P→M is actually an imbedding”对应 D 的 Topology.IsEmbedding (subsetInclusion M P S)。 |
| b9 | E | 已定位 | 模型 | “the dimension of P is c-d”对应 E 的 S.manifold.dim = M.dim - N.dim。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Assume that \psi: M^c \to N^d is C^\infty, | parameter.2, parameter.6, parameter.3, parameter.5, E, B |
| b2 | declaration | that n is a point of N, | parameter.4, parameter.5, parameter.6, E, parameter.1, parameter.2 |
| b3 | declaration | that P = \psi^-1(n) is non-empty, | C, D, E, G, H, ^A |
| b4 | condition | and that d\psi: M_m\to N_{\psi(m)} is surjective for all m\in P. | parameter.6, parameter.2, F, B, E, A |
| b5 | conclusion | P has a unique manifold structure | F, B, A, H, ^B, ^F |
| b6 | condition | such that (P,i) is a submanifold of M, | G, C, D, E, H, ^A |
| b7 | declaration | where i is the inclusion map. | parameter.3, C, D, G, F, B |
| b8 | conclusion | Moreover, i: P\to M is actually an imbedding, | parameter.2, parameter.6, C, D, E, H |
| b9 | conclusion | and the dimension of P is c-d. | C, D, E, H, G, ^A |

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
