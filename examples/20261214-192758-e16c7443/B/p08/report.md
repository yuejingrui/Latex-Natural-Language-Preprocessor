# p08 · 单位球上微分形式的链同伦 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `A`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `45GW-Z6T`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 | 部分定位 | 模型 | 原文 ℝⁿ 的维数 n 对应目录中的参数声明 n : ℕ；目录没有把 U 作为独立对象声明，BallForm n k 只隐含球上的形式空间背景。　未判定部分 U 本身及其“开单位球”条件没有独立的形式位置可定位。 |
| b2 + b3 | ^A + ^B | 部分定位 | 模型 | b2 的 E^k(U) 只能对应 ^A 绑定类型中出现的 BallForm n k 与 BallForm n (k+1)；b3 的线性变换 h_k : E^k(U) → E^(k-1)(U) 对应 ^A 中 h 的类型 (k : ℕ) → BallForm n (k+1) →ₗ[ℝ] BallForm n k，整体索引平移一位；原文“每个 k ≥ 1”对应 ^B 的 ∀ k : ℕ，其中形式 k 对应原文 k+1。　未判定部分 目录未给出 E^k(U)（或 BallForm）与 U 的独立声明或定义展开，故 b2 的名称定义内部不能单独定位；映射 h 及其全称量词部分已定位。 |
| b4 | C | 已定位 | 模型 | C 中 h (k + 1) ∘ₗ ballD n (k + 1) + ballD n k ∘ₗ h k = LinearMap.id 对应原文 h_(k+1)∘d+d∘h_k=id，ballD 承载微分 d，k 由 ^A/^B 的索引约定绑定且同样平移一位。 |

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
