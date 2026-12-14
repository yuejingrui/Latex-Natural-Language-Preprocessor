# p01 · Frobenius 定理及局部积分叶的唯一性 · A 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(A, D)`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `P8L8-P96`

原分块提示　符号 \varphi 在 b4 的坐标卡 (U,\varphi) 与 b6 的映射 (N,\varphi) 中同名出现，是否为同一对象或局部重新引入存在歧义，未展开绑定分析。

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次引入底流形 M、维数参数 c 与分布 𝒟，并称 𝒟 是 c 维、对合的分布；parameter.0 声明 M，parameter.1 声明 c，parameter.2 给出 D : Distribution M c，parameter.3 给出 hD : Involutive M D。 |
| b2 | parameter.4 | 已定位 | 模型 | 原文“m ∈ M”引入点 m，parameter.4 正声明 m : M.carrier；M 已在 b1 引入，这里只是引用。 |
| b3 | A | 已定位 | 模型 | 原文断言存在经过 m 的 𝒟 的积分流形；A 是完整存在子树，包含绑定 N、ι，B 的 IntegralManifold M D N ι，以及 C 的 m ∈ range ι。 |
| b4 | ^D + E + F + G | 已定位 | 模型 | 原文存在以 m 为中心的立方坐标图；^D 绑定 chart : SmoothChart M，E 给出 m ∈ chart.source，F 给出 chart m = 0，G 连同其 H、I 给出半径 r&gt;0 及盒状目标域，承载立方坐标图；坐标函数由 chart 及 I 中的 Fin M.dim 坐标索引承载。J、O 留给后续块。 |
| b5 | J | 已定位 | 模型 | 原文称这些坐标切片都是 𝒟 的积分流形；J 是对目标域内所有参数 a，存在积分流形且其像等于 Slice M c chart a 的完整全称分支，K 给出 a 位于目标域的条件。 |
| b6 | ^O + P + Q + R | 已定位 | 模型 | 原文“若 (N,φ) 是连通积分流形且 φ(N) ⊂ U”对应 O 的量词头与前提：^O 绑定 N、ι，P 给出 ConnectedSpace N.carrier，Q 给出 IntegralManifold M D N ι，R 给出 range ι ⊆ chart.source。结论 S 留给 b7。 |
| b7 | S | 已定位 | 模型 | 原文“则 φ(N) 位于某个切片中”对应 O 的结论分支 S：存在 a，且 T 给出 a 位于目标域，U 给出 range ι ⊆ Slice M c chart a。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let \mathcal{D} be a c-dimensional, involutive, C^\infty distribution on M^d. | parameter.2, parameter.3, B, M, Q, A |
| b2 | declaration | Let m \in M. | C, E, A, parameter.4, D, F |
| b3 | conclusion | there exists an integral manifold of \mathcal{D} passing through m. | A, D, L, J, O, B |
| b4 | conclusion | Indeed, there exists a cubic coordinate system (U,\varphi) which is centered at m, with coordinate functions x1 , ••• , xd | A |
| b5 | condition | such that the slices x_i = constant for all i \in {c + 1, ... , d} are integral manifolds of \mathcal{D}; | D, J, O, L, A, Q |
| b6 | condition | and if (N,\varphi) is a connected integral manifold of \mathcal{D} such that \varphi(N) \subset U, | O, D, Q, B, M, A |
| b7 | conclusion | then \varphi(N) lies in one of these slices. | B, C, M, N, U, P |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | M : SmoothManifold | parameter.0 |
| parameter.1 | — | c : ℕ | parameter.1 |
| parameter.2 | — | D : Distribution M c | parameter.2 |
| parameter.3 | — | hD : Involutive M D | parameter.3 |
| parameter.4 | — | m : M.carrier | parameter.4 |
| B | A | IntegralManifold M D N ι | goal.0.body.body.0 |
| C | A | m ∈ range ι | goal.0.body.body.1 |
| ^A | — | ∃ N : SmoothManifold, ι : N.carrier → M.carrier | goal.0, goal.0.body |
| A | — | ∃ N : SmoothManifold, ι : N.carrier → M.carrier · and(B, C) | goal.0 |
| E | D | m ∈ chart.chart.source | goal.1.body.0 |
| F | D | ↑chart.chart m = 0 | goal.1.body.1.0 |
| H | G | 0 &lt; r | goal.1.body.1.1.0.body.0 |
| I | G | chart.chart.target = {y \| ∀ (i : Fin M.dim), \|y.ofLp i\| &lt; r} | goal.1.body.1.1.0.body.1 |
| ^G | D | ∃ r : ℝ | goal.1.body.1.1.0 |
| G | D | ∃ r : ℝ · and(H, I) | goal.1.body.1.1.0 |
| K | J | a ∈ chart.chart.target | goal.1.body.1.1.1.0.body.premise |
| M | L | IntegralManifold M D N ι | goal.1.body.1.1.1.0.body.body.body.body.0 |
| N | L | range ι = Slice M c chart a | goal.1.body.1.1.1.0.body.body.body.body.1 |
| ^L | J | ∃ N : SmoothManifold, ι : N.carrier → M.carrier | goal.1.body.1.1.1.0.body.body, goal.1.body.1.1.1.0.body.body.body |
| L | J | ∃ N : SmoothManifold, ι : N.carrier → M.carrier · and(M, N) | goal.1.body.1.1.1.0.body.body |
| ^J | D | ∀ a : Euclidean M.dim | goal.1.body.1.1.1.0 |
| J | D | ∀ a : Euclidean M.dim · implies(K, L) | goal.1.body.1.1.1.0 |
| P | O | ConnectedSpace N.carrier | goal.1.body.1.1.1.1.body.body.premise |
| Q | O | IntegralManifold M D N ι | goal.1.body.1.1.1.1.body.body.body.premise |
| R | O | range ι ⊆ chart.chart.source | goal.1.body.1.1.1.1.body.body.body.body.premise |
| T | S | a ∈ chart.chart.target | goal.1.body.1.1.1.1.body.body.body.body.body.body.0 |
| U | S | range ι ⊆ Slice M c chart a | goal.1.body.1.1.1.1.body.body.body.body.body.body.1 |
| ^S | O | ∃ a : Euclidean M.dim | goal.1.body.1.1.1.1.body.body.body.body.body |
| S | O | ∃ a : Euclidean M.dim · and(T, U) | goal.1.body.1.1.1.1.body.body.body.body.body |
| ^O | D | ∀ N : SmoothManifold, ι : N.carrier → M.carrier | goal.1.body.1.1.1.1, goal.1.body.1.1.1.1.body |
| O | D | ∀ N : SmoothManifold, ι : N.carrier → M.carrier · implies(and(P, Q, R), S) | goal.1.body.1.1.1.1 |
| ^D | — | ∃ chart : SmoothChart M | goal.1 |
| D | — | ∃ chart : SmoothChart M · and(E, F, G, J, O) | goal.1 |

## 仍未引用的形式位置

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
