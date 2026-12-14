# p13 · 半单环的同型分量分解 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `A`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `B5GX-S4H`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.1 + parameter.2 | 已定位 | 模型 | R 在此首次显式出现；“R be semisimple”对应类型声明 R、环实例 Ring R 以及半单条件 IsSemisimpleRing R。 |
| b2 | ^A + B + D + G | 已定位 | 模型 | ^A 引入有限索引 s 和 L_1,…,L_s；B 表示每个 L_i 是简单左理想；D 表示不同 i 的 L_i 互不同构；G 表示任一简单左理想都同构于某个 L_i，从而给出“只有有限个非同构类”。K 的 R_i 定义由 b3 单独处理。 |
| b3 | ^K | 已定位 | 模型 | R_i 被定义为所有与 L_i 同构的简单左理想之和，对应 let 定义值 isotypicComponent R R ↥(L i)；^K 只取其 let 头、绑定和定义值。 |
| b4 | M | 已定位 | 模型 | “R_i is a two-sided ideal”对应 M 中对每个 i 的 (I i).IsTwoSided；R_i 即 I i。 |
| b5 | — | 未判定 | 未决 | 模型的部分候选 P 与另一行明确定位的范围重叠，涉及 P。未采用该候选。　未判定部分 SimpleComponent 的定义未展开，无法逐项确认“运算是 R 所诱导的”这一内部环结构。 |
| b6 | AC | 已定位 | 模型 | “R is ring isomorphic to the direct product”对应 AC 中存在的映射 Φ : R ≃ ((i : Fin s) → ↥(I i))，并由 AD、AF 分别给出乘法保持和单位保持。 |
| b7 | O | 已定位 | 模型 | “Each R_i is a simple ring”对应 O 中对每个 i 的 SimpleComponent (I i)。 |
| b8 | ^L + Q + S | 已定位 | 模型 | e_i 首次在此出现，^L 引入 e : Fin s → R；Q 给出 e i ∈ I i；S 对 x ∈ I i 给出 e i * x = x 且 x * e i = x，正是 e_i 在 R_i 上作为单位元的条件。 |
| b9 | W | 已定位 | 模型 | “1=e_1+...+e_s”对应 W 中的 ∑ i, e i = 1。 |
| b10 | X | 已定位 | 模型 | “R_i=Re_i”对应 X 中对每个 i 的 ↑(I i) = Set.range (fun r =&gt; r * e i)，即 I_i 等于 R e_i。 |
| b11 + b12 | Z | 已定位 | 模型 | b11 给出方程 e_i e_j=0 作为后件，b12 给出条件 i≠j；合看正好对应 Z 的 ∀ i j, i ≠ j → e i * e j = 0。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let R be semisimple. | parameter.2, parameter.0, parameter.1, AB, AE, AG |
| b2 | conclusion | there is only a finite number of non-isomorphic simple left ideals, say L_1,...,L_s. | L, A, B, O, G, C |
| b3 | condition | If R_i=\sum_{L\sim L_i}L is the sum of all simple left ideals isomorphic to L_i, | L, K, A, P, O, C |
| b4 | conclusion | then R_i is a two-sided ideal, | N, M, L, K, A, AE |
| b5 | conclusion | which is also a ring (the operations being those induced by R), | parameter.1, parameter.2, AB, AE, AG, C |
| b6 | conclusion | and R is ring isomorphic to the direct product R=\prod_{i=1}^s R_i. | parameter.1, parameter.2, AE, AG, N, P |
| b7 | conclusion | Each R_i is a simple ring. | parameter.1, parameter.2, B, O, G, C |
| b8 | condition | If e_i is its unit element, | AB, AG, R, U, V, W |
| b9 | conclusion | then 1=e_1+...+e_s, | AC, L, K, A, AB, AG |
| b10 | conclusion | and R_i=Re_i. | AB, AE, AG, N, P, R |
| b11 | conclusion | We have e_i e_j=0 | AB, AG, R, U, V, W |
| b12 | condition | if i\neq j. | AA, Z, L, K, A, E |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | R : Type u_1 | parameter.0 |
| parameter.1 | — | 实例 1 : Ring R | parameter.1 |
| parameter.2 | — | 实例 2 : IsSemisimpleRing R | parameter.2 |
| C | B | IsSimpleModule R ↥(L i) | goal.body.body.0.body |
| ^B | A | ∀ i : Fin s | goal.body.body.0 |
| B | A | ∀ i : Fin s · C | goal.body.body.0 |
| E | D | Nonempty (↥(L i) ≃ₗ[R] ↥(L j)) | goal.body.body.1.0.body.body.premise |
| F | D | i = j | goal.body.body.1.0.body.body.body |
| ^D | A | ∀ i : Fin s, j : Fin s | goal.body.body.1.0, goal.body.body.1.0.body |
| D | A | ∀ i : Fin s, j : Fin s · implies(E, F) | goal.body.body.1.0 |
| H | G | IsSimpleModule R ↥J | goal.body.body.1.1.0.body.premise |
| J | I | Nonempty (↥J ≃ₗ[R] ↥(L i)) | goal.body.body.1.1.0.body.body.body |
| ^I | G | ∃ i : Fin s | goal.body.body.1.1.0.body.body |
| I | G | ∃ i : Fin s · J | goal.body.body.1.1.0.body.body |
| ^G | A | ∀ J : Ideal R | goal.body.body.1.1.0 |
| G | A | ∀ J : Ideal R · implies(H, I) | goal.body.body.1.1.0 |
| N | M | (I i).IsTwoSided | goal.body.body.1.1.1.body.body.0.body |
| ^M | L | ∀ i : Fin s | goal.body.body.1.1.1.body.body.0 |
| M | L | ∀ i : Fin s · N | goal.body.body.1.1.1.body.body.0 |
| P | O | SimpleComponent (I i) | goal.body.body.1.1.1.body.body.1.0.body |
| ^O | L | ∀ i : Fin s | goal.body.body.1.1.1.body.body.1.0 |
| O | L | ∀ i : Fin s · P | goal.body.body.1.1.1.body.body.1.0 |
| R | Q | e i ∈ I i | goal.body.body.1.1.1.body.body.1.1.0.body |
| ^Q | L | ∀ i : Fin s | goal.body.body.1.1.1.body.body.1.1.0 |
| Q | L | ∀ i : Fin s · R | goal.body.body.1.1.1.body.body.1.1.0 |
| T | S | x ∈ I i | goal.body.body.1.1.1.body.body.1.1.1.0.body.body.premise |
| U | S | e i * x = x | goal.body.body.1.1.1.body.body.1.1.1.0.body.body.body.0 |
| V | S | x * e i = x | goal.body.body.1.1.1.body.body.1.1.1.0.body.body.body.1 |
| ^S | L | ∀ i : Fin s, x : R | goal.body.body.1.1.1.body.body.1.1.1.0, goal.body.body.1.1.1.body.body.1.1.1.0.body |
| S | L | ∀ i : Fin s, x : R · implies(T, and(U, V)) | goal.body.body.1.1.1.body.body.1.1.1.0 |
| W | L | ∑ i, e i = 1 | goal.body.body.1.1.1.body.body.1.1.1.1.0 |
| Y | X | ↑(I i) = Set.range fun r =&gt; r * e i | goal.body.body.1.1.1.body.body.1.1.1.1.1.0.body |
| ^X | L | ∀ i : Fin s | goal.body.body.1.1.1.body.body.1.1.1.1.1.0 |
| X | L | ∀ i : Fin s · Y | goal.body.body.1.1.1.body.body.1.1.1.1.1.0 |
| AA | Z | i ≠ j | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.0.body.body.premise |
| AB | Z | e i * e j = 0 | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.0.body.body.body |
| ^Z | L | ∀ i : Fin s, j : Fin s | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.0, goal.body.body.1.1.1.body.body.1.1.1.1.1.1.0.body |
| Z | L | ∀ i : Fin s, j : Fin s · implies(AA, AB) | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.0 |
| AE | AD | ↑(Φ (a * b) i) = ↑(Φ a i) * ↑(Φ b i) | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.1.body.0.body.body.body |
| ^AD | AC | ∀ a : R, b : R, i : Fin s | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.1.body.0, goal.body.body.1.1.1.body.body.1.1.1.1.1.1.1.body.0.body, goal.body.body.1.1.1.body.body.1.1.1.1.1.1.1.body.0.body.body |
| AD | AC | ∀ a : R, b : R, i : Fin s · AE | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.1.body.0 |
| AG | AF | ↑(Φ 1 i) = e i | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.1.body.1.body |
| ^AF | AC | ∀ i : Fin s | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.1.body.1 |
| AF | AC | ∀ i : Fin s · AG | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.1.body.1 |
| ^AC | L | ∃ Φ : R ≃+ ((i : Fin s) → ↥(I i)) | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.1 |
| AC | L | ∃ Φ : R ≃+ ((i : Fin s) → ↥(I i)) · and(AD, AF) | goal.body.body.1.1.1.body.body.1.1.1.1.1.1.1 |
| ^L | K | ∃ e : Fin s → R | goal.body.body.1.1.1.body |
| L | K | ∃ e : Fin s → R · and(M, O, Q, S, W, X, Z, AC) | goal.body.body.1.1.1.body |
| ^K | A | let I : Fin s → Ideal R := fun i =&gt; isotypicComponent R R ↥(L i) | goal.body.body.1.1.1 |
| K | A | let I : Fin s → Ideal R := fun i =&gt; isotypicComponent R R ↥(L i) · L | goal.body.body.1.1.1 |
| ^A | — | ∃ s : ℕ, L : Fin s → Ideal R | goal, goal.body |
| A | — | ∃ s : ℕ, L : Fin s → Ideal R · and(B, D, G, K) | goal |

## 仍未引用的形式位置

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
