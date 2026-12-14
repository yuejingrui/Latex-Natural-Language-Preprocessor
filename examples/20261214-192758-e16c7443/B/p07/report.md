# p07 · 可定向性的三种刻画 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(iff(A, B), iff(B, C))`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `YYC7-GF5`

**运行提示**　r2 within=b3 引用 r1 within=None

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 | 部分定位 | 模型 | 原文首次声明 M 为微分流形，对应参数声明 M : SmoothManifold；维度 n 在目录中没有独立表达。　未判定部分 尚缺 M 的维数 n 的定位 |
| b2 | A | 已定位 | 模型 | 原文 (a) M is orientable 直接对应 A 的 Orientable M；等价引导语无独立数学位置。 |
| b3 + b4 + b5 + b6 | B | 部分定位 | 模型 | b3 的坐标系统集合 φ、b4 的 M 等于并集、b5 的正 Jacobian 行列式条件与 b6 的 (U,x)、(V,y) 成员限定共同描述正图册，只能对应聚合位置 B 的 PositiveAtlas M。　未判定部分 PositiveAtlas 内部未展开，φ 的成员结构、覆盖等式、行列式正性条件及 U、V 的成员关系无法逐项定位 |
| b7 | C | 已定位 | 模型 | 原文存在无处消失的 n-形式，对应 C 的存在量词 w : Form M M.dim 及其后代 D 的全称 x : M.carrier 和 E 的 w x ≠ 0；C 是包含必要绑定的最小完整子树。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let M be a differentiable manifold of dimension n. | parameter.0, A, B, E, ^C, ^D |
| b2 | conclusion | the following are equivalent: (a) M is orientable. | A, B, E, D, ^C, ^D |
| b3 | conclusion | (b) There is a collection \phi = {(V,\psi)} of coordinate systems on M | ^C, ^D, C, A, B, E |
| b4 | condition | such that M= \bigcup_{(V,psi)\in \phi} | A, B, E, parameter.0, D, ^C |
| b5 | condition | and det(\partial x_i/\partial y_j)&gt;0 on U \cap V | E, D, ^D, C |
| b6 | condition | whenever (U,x_1,...,x_n) and (V,y_1,...,y_n) belong to \phi. | E, ^D, D, C |
| b7 | conclusion | (c) There is a nowhere-vanishing n-form on M. | C, ^C, D, A, B, E |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | M : SmoothManifold | parameter.0 |
| A | — | Orientable M | goal.0.0 |
| B | — | PositiveAtlas M | goal.0.1, goal.1.0 |
| E | D | ↑w x ≠ 0 | goal.1.1.body.body |
| ^D | C | ∀ x : M.carrier | goal.1.1.body |
| D | C | ∀ x : M.carrier · E | goal.1.1.body |
| ^C | — | ∃ w : Form M M.dim | goal.1.1 |
| C | — | ∃ w : Form M M.dim · D | goal.1.1 |

## 仍未引用的形式位置

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
