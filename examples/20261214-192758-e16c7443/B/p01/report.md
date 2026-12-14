# p01 · Frobenius 定理及局部积分叶的唯一性 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(A, D)`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `WAPW-AZJ`

原分块提示　(N,\varphi) 中的 \varphi 与 b4 中坐标系的 \varphi 同名但指代不同，局部重新引入的绑定有歧义，未展开绑定分析。

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | “on M^d”引入 M，“c-dimensional”给出 c，“distribution”引入 D，且 D : Distribution M c 承载 C∞ 分布类型，“involutive”对应条件 hD : Involutive M D。 |
| b2 | parameter.4 | 已定位 | 模型 | “m ∈ M”首次引入点 m，对应 parameter.4 的 m : M.carrier。 |
| b3 | A | 已定位 | 模型 | “there exists an integral manifold of D passing through m”同时包含存在量词、IntegralManifold M D N ι 以及 m ∈ range ι，对应完整的 ∃ 子树 A。 |
| b4 | ^D + E + F + G | 已定位 | 模型 | “there exists ... coordinate system (U,φ)”对应 chart 的存在绑定 ^D；“centered at m”对应来源包含 m 的 E 与 φ(m)=0 的 F；“cubic”对应给出坐标立方体目标的 G，坐标函数由 SmoothChart 绑定承载。 |
| b5 | J | 已定位 | 模型 | 各余坐标恒定的切片为 D 的积分流形，对应 J 中遍历 chart 目标内参数 a，并断言存在 IntegralManifold 且其像等于 Slice M c chart a。 |
| b6 | ^O + P + Q | 已定位 | 模型 | 条件句引入任意流形及映射，对应 ^O 中的 N 与 ι 绑定；“connected”对应 P 的 ConnectedSpace N.carrier，“integral manifold of D”对应 Q 的 IntegralManifold M D N ι。 |
| b7 | R | 已定位 | 模型 | “(N,φ) 的像包含于 U”对应 R 中的 range ι ⊆ chart.chart.source。 |
| b8 | S | 已定位 | 模型 | “lies in one of these slices”包含某个切片参数 a ∈ 坐标目标以及 range ι ⊆ Slice M c chart a，正是完整的 ∃ 子树 S。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let \mathcal{D} be a c-dimensional, involutive, C^\infty distribution on M^d. | parameter.2, parameter.3, B, M, Q, A |
| b2 | declaration | Let m \in M. | C, E, A, parameter.4, D, F |
| b3 | conclusion | there exists an integral manifold of \mathcal{D} passing through m. | A, D, L, J, O, B |
| b4 | conclusion | Indeed, there exists a cubic coordinate system (U,\varphi) which is centered at m, with coordinate functions x1 , ••• , xd | A |
| b5 | condition | such that the slices x_i = constant for all i \in {c + 1, ... , d} are integral manifolds of \mathcal{D}; | D, J, O, L, A, Q |
| b6 | condition | and if (N,\varphi) is a connected integral manifold of \mathcal{D} | O, D, Q, B, M, A |
| b7 | condition | such that \varphi(N) \subset U, | P, Q, R, B, C, M |
| b8 | conclusion | then \varphi(N) lies in one of these slices. | B, C, M, N, U, P |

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
