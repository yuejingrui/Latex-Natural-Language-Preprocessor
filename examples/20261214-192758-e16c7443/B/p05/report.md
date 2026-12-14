# p05 · 外微分的存在唯一性 · B 轮

自然语言 v0.8.5-r3　形式视图 expanded　模型 replay

目标 `A`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `NF66-MA9`

**运行提示**　r2 within=b1 引用 r1 within=None

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | ^A + B | 已定位 | 模型 | “存在唯一”及从 E*(M) 到 E*(M) 的次数 +1 映射对应 ^A 的 ∃! D 和类型 (k : ℕ) → Form M k →ₗ[ℝ] Form M (k+1)；“anti-derivation”对应 B 对 p、q、α、β 的量词及 C 中带 (-1)^p 的 Leibniz 方程。 |
| b2 | D | 已定位 | 模型 | d² = 0 对应 D 在 ∀ k : ℕ, w : Form M k 下要求 E，即 (D (k + 1)) ((D k) w) = 0。 |
| b3 + b4 | F | 已定位 | 模型 | “Whenever f∈C^∞(M)=E^0(M)”引入零次形式 w，“df is the differential of f”是该全称语句的结论；F 同时包含 w : Form M 0 与点 x、切向量 v 的绑定，以及 G 中 (D 0) w 在 v 上的值与 evalZeroForm M w 的 mfderiv 沿 v 的值相等。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | conclusion | There exists a unique anti-derivation d: E*(M)\to E*(M) of degree +1 | ^A, A, ^B, ^D, ^F, C |
| b2 | condition | such that (1) d^2 = 0 | C, B, A, E, G, D |
| b3 | condition | (2) Whenever f\in C^\infty(M) = E^0(M), | C, B, A, E, G, D |
| b4 | conclusion | df is the differential of f. | — |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | M : SmoothManifold | parameter.0 |
| C | B | (D (p + q)) (wedge M α β) = castForm M ⋯ (wedge M ((D p) α) β) + (-1) ^ p • castForm M ⋯ (wedge M α ((D q) β)) | goal.body.expanded.0.body.body.body.body |
| ^B | A | ∀ p : ℕ, q : ℕ, α : Form M p, β : Form M q | goal.body.expanded.0, goal.body.expanded.0.body, goal.body.expanded.0.body.body, goal.body.expanded.0.body.body.body |
| B | A | ∀ p : ℕ, q : ℕ, α : Form M p, β : Form M q · C | goal.body.expanded.0 |
| E | D | (D (k + 1)) ((D k) w) = 0 | goal.body.expanded.1.0.body.body |
| ^D | A | ∀ k : ℕ, w : Form M k | goal.body.expanded.1.0, goal.body.expanded.1.0.body |
| D | A | ∀ k : ℕ, w : Form M k · E | goal.body.expanded.1.0 |
| G | F | ((↑((D 0) w) x) fun x =&gt; v) = (tangentSpaceCastModel 𝓘(ℝ, ℝ) (evalZeroForm M w x)) ((mfderiv% (evalZeroForm M w) x) v) | goal.body.expanded.1.1.body.body.body |
| ^F | A | ∀ w : Form M 0, x : M.carrier, v : Tangent M x | goal.body.expanded.1.1, goal.body.expanded.1.1.body, goal.body.expanded.1.1.body.body |
| F | A | ∀ w : Form M 0, x : M.carrier, v : Tangent M x · G | goal.body.expanded.1.1 |
| ^A | — | ∃! D : (k : ℕ) → Form M k →ₗ[ℝ] Form M (k + 1) | goal |
| A | — | ∃! D : (k : ℕ) → Form M k →ₗ[ℝ] Form M (k + 1) · and(B, D, F) | goal |

## 仍未引用的形式位置

parameter.0

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
