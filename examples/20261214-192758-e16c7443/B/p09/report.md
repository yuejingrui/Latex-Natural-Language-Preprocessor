# p09 · Clifford 电路的强模拟 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `A`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `QJYL-UDA`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | A | 已定位 | 模型 | 原文“Any Clifford operations… can be simulated efficiently in the strong sense”是整条命题的总述：A 包含表示模拟器及复杂度常数的存在量词，并通过 B 的全称量词覆盖任意 Clifford 线路，再由 C 及 D、E、F、G 表达强模拟、运行时间界与测量输出概率。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | conclusion | Any Clifford operations, applied to the input state \|0⟩^⊗n followed by the Z measurements, can be simulated efficiently in the strong sense. | B, C, A, E, F, ^B |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| D | C | time ≤ C * (n + circuit.length + 1) ^ k | goal.body.body.body.body.body.body.body.body.body.0 |
| E | C | (T.run (Clifford.inputCode circuit b) time).state = none | goal.body.body.body.body.body.body.body.body.body.1.0 |
| F | C | Clifford.readsOutput (T.run (Clifford.inputCode circuit b) time) (Clifford.outputCode isZero exponent) | goal.body.body.body.body.body.body.body.body.body.1.1.0 |
| G | C | Clifford.probability circuit b = if isZero = true then 0 else (2 ^ exponent)⁻¹ | goal.body.body.body.body.body.body.body.body.body.1.1.1 |
| ^C | B | ∃ time : ℕ, isZero : Bool, exponent : ℕ | goal.body.body.body.body.body.body, goal.body.body.body.body.body.body.body, goal.body.body.body.body.body.body.body.body |
| C | B | ∃ time : ℕ, isZero : Bool, exponent : ℕ · and(D, E, F, G) | goal.body.body.body.body.body.body |
| ^B | A | ∀ n : ℕ, circuit : List (Clifford.Gate n), b : Clifford.Bits n | goal.body.body.body, goal.body.body.body.body, goal.body.body.body.body.body |
| B | A | ∀ n : ℕ, circuit : List (Clifford.Gate n), b : Clifford.Bits n · C | goal.body.body.body |
| ^A | — | ∃ T : Clifford.Machine, C : ℕ, k : ℕ | goal, goal.body, goal.body.body |
| A | — | ∃ T : Clifford.Machine, C : ℕ, k : ℕ · B | goal |

## 仍未引用的形式位置

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
