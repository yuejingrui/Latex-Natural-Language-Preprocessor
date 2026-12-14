# p11 · 一般环上平坦性的 Tor 刻画 · A 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(iff(A, B), iff(B, C))`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `G2HA-2JW`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | A + parameter.1 + parameter.3 + parameter.4 | 已定位 | 模型 | 原文“a module M”首次引入对象 M，对应 parameter.1；其作为模的类型结构对应 parameter.3 的 AddCommGroup M 与 parameter.4 的 Module R M；条件“(i) M is flat”对应 A 的 Flat R M。 |
| b2 | B | 已定位 | 模型 | 原文“(ii) Tor_1(M,N) = 0 for all N”与 B 的 TorOneVanishes R M 整体对应，其中对 N 的全称条件由 B 子树承载；M 在此仅为再次引用。 |
| b3 | C | 已定位 | 模型 | 原文“(iii) Tor_i(M,N) = 0 for all i≥1 and all N”及“Tor-dimension 0”均对应 C 的 AllPositiveTorVanish R M，其整树承载正次数 Tor 与全称条件。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | conclusion | The following three conditions are equivalent concerning a module M. (i) M is flat. | A, parameter.4, B, C, parameter.1, parameter.3 |
| b2 | conclusion | (ii) Tor_1(M,N) = 0 for all N. | B, C, A, parameter.1, parameter.3, parameter.4 |
| b3 | conclusion | (iii) Tor_i(M,N) = 0 for all i\geq1 and all N, in other words, M has Tor-dimension 0. | B, C, A, parameter.1, parameter.3, parameter.4 |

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
