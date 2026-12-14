# p11 · 一般环上平坦性的 Tor 刻画 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(iff(A, B), iff(B, C))`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `M6Y8-AJL`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.1 + parameter.3 + parameter.4 | 已定位 | 模型 | 原文“concerning a module M”首次引入对象 M 及其模结构；parameter.1 声明 M 的类型，parameter.3 和 parameter.4 分别给出加法交换群与模结构。三种条件的等价关系由后续各块分别陈述，此处不提前占用其位置。 |
| b2 | A | 已定位 | 模型 | 原文“M is flat”直接对应 GeneralRing.Flat R M。 |
| b3 | B | 已定位 | 模型 | 原文“Tor_1(M,N) = 0 for all N”对应封装该条件的 GeneralRing.TorOneVanishes R M。 |
| b4 | C | 已定位 | 模型 | 原文“Tor_i(M,N) = 0 for all i≥1 and all N”及其同义说明“Tor-dimension 0”对应 GeneralRing.AllPositiveTorVanish R M。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | conclusion | The following three conditions are equivalent concerning a module M. | parameter.4, A, B, C, parameter.1, parameter.3 |
| b2 | conclusion | (i) M is flat. | A, B, C, parameter.1, parameter.3, parameter.4 |
| b3 | conclusion | (ii) Tor_1(M,N) = 0 for all N. | B, C, A, parameter.1, parameter.3, parameter.4 |
| b4 | conclusion | (iii) Tor_i(M,N) = 0 for all i\geq1 and all N, in other words, M has Tor-dimension 0. | B, C, A, parameter.1, parameter.3, parameter.4 |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | R : Type u | parameter.0 |
| parameter.1 | — | M : Type u | parameter.1 |
| parameter.2 | — | 实例 2 : Ring R | parameter.2 |
| parameter.3 | — | 实例 3 : AddCommGroup M | parameter.3 |
| parameter.4 | — | 实例 4 : Module R M | parameter.4 |
| A | — | GeneralRing.Flat R M | goal.0.0 |
| B | — | GeneralRing.TorOneVanishes R M | goal.0.1, goal.1.0 |
| C | — | GeneralRing.AllPositiveTorVanish R M | goal.1.1 |

## 仍未引用的形式位置

parameter.0、parameter.2

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
