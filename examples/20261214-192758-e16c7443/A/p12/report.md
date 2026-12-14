# p12 · 半单模上的密度定理及双中心化子的满射性 · A 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(A, implies(E, F))`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `HT4K-JN7`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.1 + parameter.2 + parameter.3 + parameter.4 + parameter.5 | 已定位 | 模型 | parameter.0、parameter.1分别引入 R、E，parameter.2、parameter.3、parameter.4给出环 R、可加群 E 和 R-模结构，parameter.5即 IsSemisimpleModule R E，对应 E 在 R 上半单。 |
| b2 + b3 + b4 | ^A | 已定位 | 模型 | R'=End_R(E) 在形式中以 Module.End R E 内联，正位于 ^A 中 f 的类型 Module.End (Module.End R E) E 的内层；同一量词头还绑定 f : End_{R'}(E)、n : ℕ 以及 x : Fin n → E，对应 b3 的 f 和 b4 的 x_1,…,x_n。 |
| b5 | ^B | 已定位 | 模型 | ^B 的量词头‘∃ α : R’直接对应存在 α∈R；其后的等式由独立块 b6 承担，故只取量词头。 |
| b6 | C | 已定位 | 模型 | C 的‘∀ i : Fin n · D’承载 i=1,…,n，D 的 α • x i = f (x i) 承载等式 αx_i=f(x_i)，合起来是当前完整条件。 |
| b7 | E | 部分定位 | 模型 | ‘finitely generated over R'’的有限生成形式可由 E 的 Module.Finite (Module.End R E) E 承接，其中 Module.End R E 即 R'；但原文主体写为 F，形式条件主体是 E。　未判定部分 目录中没有对象 F 的声明，无法确认 F 与 E 的关系；仅凭疑似笔误不能作完全匹配。 |
| b8 | F | 已定位 | 模型 | F 表达 Function.Surjective ⇑(Module.toModuleEnd (Module.End R E) E)，即 R→End_{R'}(E) 的自然映射满射。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let E be a semisimple over R, | parameter.5, parameter.4, D, E, F, ^A |
| b2 | declaration | and let R'=End_R(E). | A, E, F, ^A, D, C |
| b3 | declaration | Let f\in End_{R'}(E). | ^A, A, E, F, D, C |
| b4 | declaration | Let x_1,...,x_n\in E. | parameter.1, parameter.3, parameter.4, D, ^A, C |
| b5 | conclusion | there exists an element \alpha\in R | ^B, B, D, C, ^A, A |
| b6 | condition | such that \alpha x_i=f(x_i) for i=1,...,n. | C, B, A, D, ^A, ^C |
| b7 | condition | If F is finitelly generated over R', | — |
| b8 | conclusion | then the natural map R\to End_{R'}(E) is surjective. | F, ^A, A, E, D, C |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | R : Type u_1 | parameter.0 |
| parameter.1 | — | E : Type u_2 | parameter.1 |
| parameter.2 | — | 实例 2 : Ring R | parameter.2 |
| parameter.3 | — | 实例 3 : AddCommGroup E | parameter.3 |
| parameter.4 | — | 实例 4 : Module R E | parameter.4 |
| parameter.5 | — | 实例 5 : IsSemisimpleModule R E | parameter.5 |
| D | C | α • x i = f (x i) | goal.0.body.body.body.body.body |
| ^C | B | ∀ i : Fin n | goal.0.body.body.body.body |
| C | B | ∀ i : Fin n · D | goal.0.body.body.body.body |
| ^B | A | ∃ α : R | goal.0.body.body.body |
| B | A | ∃ α : R · C | goal.0.body.body.body |
| ^A | — | ∀ f : Module.End (Module.End R E) E, n : ℕ, x : Fin n → E | goal.0, goal.0.body, goal.0.body.body |
| A | — | ∀ f : Module.End (Module.End R E) E, n : ℕ, x : Fin n → E · B | goal.0 |
| E | — | Module.Finite (Module.End R E) E | goal.1.premise |
| F | — | Function.Surjective ⇑(Module.toModuleEnd (Module.End R E) E) | goal.1.body |

## 仍未引用的形式位置

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
