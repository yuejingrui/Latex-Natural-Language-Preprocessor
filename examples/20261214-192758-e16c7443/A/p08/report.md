# p08 · 单位球上微分形式的链同伦 · A 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `A`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `ZH4W-HGC`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 | 部分定位 | 模型 | 原文首次明写维数 n，目录 parameter.0 正是 n : ℕ；但 U、开单位球及欧氏空间的定义未在目录出现。　未判定部分 缺少 U、开单位球及 ℝ^n 的形式定义位置。 |
| b2 | — | 未判定 | 模型 | 目录没有 E^k(U) 或微分 k-形式空间的独立声明；BallForm n k 只出现在映射类型和 ballD 等表达中，不能据此确认其就是该空间声明。　未判定部分 缺少可独立对应 E^k(U) 定义的位置，也缺少 E^k(U) 与 BallForm n k 关系的明示。 |
| b3 | ^A + ^B | 部分定位 | 模型 | ^A 的存在绑定及类型 BallForm n (k + 1) →ₗ[ℝ] BallForm n k 承载存在线性变换族 h 及其源、目标类型，^B 的 ∀ k 对应“for each k”的量词；但目录使用 k : ℕ，未体现 k ≥ 1 的起始限制。　未判定部分 k ≥ 1 的限制在目录中无对应；E^k(U) 与 BallForm n k 的逐项对应亦未在材料中明示。 |
| b4 | C | 已定位 | 模型 | C 的复合、加法与恒等映射等式 h (k + 1) ∘ₗ ballD n (k + 1) + ballD n k ∘ₗ h k = LinearMap.id 直接承载原文的 h_(k+1)∘d + d∘h_k = id。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let U be the open unit ball in Euclidean space \mathbb{R}^n | ^A, A, C, B, parameter.0 |
| b2 | declaration | and let E^k(U), as usual, be the space of differential k-forms on U. | C, ^A, ^B, B, A |
| b3 | conclusion | for each k \geq 1 there is a linear transformation h_k: E^k(U) -&gt; E^(k-1)(U) | A, ^A, B, C, ^B |
| b4 | condition | such that h_(k+1)\circ d+d\circ h_k=id. | C, B, A, ^A, ^B |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | n : ℕ | parameter.0 |
| C | B | h (k + 1) ∘ₗ ballD n (k + 1) + ballD n k ∘ₗ h k = LinearMap.id | goal.body.body |
| ^B | A | ∀ k : ℕ | goal.body |
| B | A | ∀ k : ℕ · C | goal.body |
| ^A | — | ∃ h : (k : ℕ) → BallForm n (k + 1) →ₗ[ℝ] BallForm n k | goal |
| A | — | ∃ h : (k : ℕ) → BallForm n (k + 1) →ₗ[ℝ] BallForm n k · B | goal |

## 仍未引用的形式位置

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
