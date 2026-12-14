# p13 · 半单环的同型分量分解 · A 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `A`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `NEPM-BNQ`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.2 | 已定位 | 模型 | R 首次声明对应 parameter.0 的 R : Type；semisimple 性质对应 parameter.2 的 IsSemisimpleRing R。 |
| b2 | ^A + B + D + G | 已定位 | 模型 | ^A 引入有限下标 s 及 L_i 的映射；B 表达各 L_i 为简单左理想，D 表达不同下标代表不同构，G 表达任一简单左理想同构于某个 L_i。 |
| b3 | ^K | 部分定位 | 模型 | ^K 的 let 定义 I : Fin s → Ideal R := fun i =&gt; isotypicComponent R R ↥(L i) 对应 R_i 的引入和定义值。　未判定部分 isotypicComponent 内部“与 L_i 同构的所有简单左理想之和”的展开未在目录中显示，内部结构未逐项判定。 |
| b4 | M | 部分定位 | 模型 | M 的 ∀ i, (I i).IsTwoSided 对应 R_i 是双边理想；“由 R 诱导运算的环”依赖 Ideal R 的子类型环结构。　未判定部分 R_i 作为环的诱导运算及环实例未在目录中作为单独位置展开。 |
| b5 | AC | 已定位 | 模型 | AC 给出 Φ : R ≃+ ((i : Fin s) → ↥(I i))，其 AD 保证逐分量乘法保持、AF 给出 Φ 1 i = e i，合起来表达 R 环同构于直积 ∏ R_i。 |
| b6 | O | 已定位 | 模型 | O 的 ∀ i : Fin s, SimpleComponent (I i) 对应每个 R_i 是简单环。 |
| b7 | ^L + Q + S | 已定位 | 模型 | ^L 首次引入 e : Fin s → R；Q 给出 e i ∈ I i；S 的 e i * x = x 与 x * e i = x（对 x ∈ I i）表达 e_i 是 R_i 的单位元。 |
| b8 | W | 已定位 | 模型 | W 的 ∑ i, e i = 1 对应 1 = e_1 + ... + e_s。 |
| b9 | X | 已定位 | 模型 | X 的 ∀ i : Fin s, ↑(I i) = Set.range (fun r =&gt; r * e i) 对应 R_i = R e_i。 |
| b10 + b11 | Z | 已定位 | 模型 | Z 的 ∀ i j : Fin s, (i ≠ j → e i * e j = 0) 完整对应该句“e_i e_j = 0 if i ≠ j”，其中 AA 为 i ≠ j、AB 为 e i * e j = 0。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let R be semisimple. | parameter.2, parameter.0, parameter.1, AB, AE, AG |
| b2 | conclusion | there is only a finite number of non-isomorphic simple left ideals, say L_1,...,L_s. | L, A, B, O, G, C |
| b3 | condition | If R_i=\sum_{L\sim L_i}L is the sum of all simple left ideals isomorphic to L_i, | L, K, A, P, O, C |
| b4 | conclusion | then R_i is a two-sided ideal, which is also a ring (the operations being those induced by R), | N, M, L, K, A, parameter.1 |
| b5 | conclusion | and R is ring isomorphic to the direct product R=\prod_{i=1}^s R_i. | parameter.1, parameter.2, AE, AG, N, P |
| b6 | conclusion | Each R_i is a simple ring. | parameter.1, parameter.2, B, O, G, C |
| b7 | condition | If e_i is its unit element, | AB, AG, R, U, V, W |
| b8 | conclusion | then 1=e_1+...+e_s, | AC, L, K, A, AB, AG |
| b9 | conclusion | and R_i=Re_i. | AB, AE, AG, N, P, R |
| b10 | conclusion | We have e_i e_j=0 | AB, AG, R, U, V, W |
| b11 | condition | if i\neq j. | AA, Z, L, K, A, E |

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

parameter.1

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
