# p07 · 可定向性的三种刻画 · A 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(iff(A, B), iff(B, C))`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `22ZS-UJA`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 | 部分定位 | 模型 | 原文“Let M be a differentiable manifold”对应对象声明 parameter.0（M : SmoothManifold）；但“of dimension n”中的维数 n 在目录中没有独立声明或参数位置。　未判定部分 缺少维数 n 或相应维数约束的形式位置；目录仅在 C 中通过 M.dim 间接出现维数。 |
| b2 | A | 已定位 | 模型 | 原文“(a) M is orientable”直接对应目录中的结论位置 A（Orientable M）；“the following are equivalent”是命题连接引导语，无独立目录键。 |
| b3 | B | 部分定位 | 模型 | 原文引入 M 上的坐标系统集合 φ，属于 B（PositiveAtlas M）所概括的图册条件；但目录中的 B 未展开，无法确认集合、坐标系统及其存在性在 B 内部的逐项位置。　未判定部分 B 内部“存在坐标系统集合 φ = {(V,ψ)}”的具体形式结构未在目录展开。 |
| b4 | B | 部分定位 | 模型 | 原文“M= ⋃_{(V,psi)∈ φ}”是 φ 中坐标卡覆盖 M 的条件，属于 B（PositiveAtlas M）的图册约束；B 在目录中为不透明聚合位置，未显示覆盖等式分支。　未判定部分 B 内部关于集合 φ 覆盖 M 的等式“M = ⋃…”无法逐项定位。 |
| b5 | B | 部分定位 | 模型 | 原文要求 φ 中坐标卡之间的 det(∂x_i/∂y_j)&gt;0，属于 B（PositiveAtlas M）的正向图册约束；目录未展开 B 的内部定义，也没有 U、V、x_i、y_j 的独立位置。　未判定部分 B 内部坐标变换雅可比行列式正性的条件无法逐项定位。 |
| b6 | C | 已定位 | 模型 | 原文“(c) There is a nowhere-vanishing n-form on M”对应完整子树 C：存在 w : Form M M.dim，且对所有 x : M.carrier，w x ≠ 0。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let M be a differentiable manifold of dimension n. | parameter.0, A, B, E, ^C, ^D |
| b2 | conclusion | the following are equivalent: (a) M is orientable. | A, B, E, D, ^C, ^D |
| b3 | conclusion | (b) There is a collection \phi = {(V,\psi)} of coordinate systems on M | ^C, ^D, C, A, B, E |
| b4 | condition | such that M= \bigcup_{(V,psi)\in \phi} | A, B, E, parameter.0, D, ^C |
| b5 | condition | and det(\partial x_i/\partial y_j)&gt;0 on U \cap V whenever (U,x_1,...,x_n) and (V,y_1,...,y_n) belong to \phi. | E, ^D, D, C |
| b6 | conclusion | (c) There is a nowhere-vanishing n-form on M. | C, ^C, D, A, B, E |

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
