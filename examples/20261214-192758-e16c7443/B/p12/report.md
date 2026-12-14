# p12 · 半单模上的密度定理及双中心化子的满射性 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(A, implies(E, F))`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `CP8C-HXD`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.1 + parameter.4 + parameter.5 | 已定位 | 模型 | 原文首次明写 R 与 E，并称 E 在 R 上半单：parameter.0、parameter.1 分别是 R、E 的类型声明，parameter.4 承载 over R 的模结构，parameter.5 是 IsSemisimpleModule R E 性质。 |
| b2 + b3 + b4 | ^A | 已定位 | 模型 | R'=End_R(E) 在展开后的 f 绑定类型中表现为内层 Module.End R E；f∈End_{R'}(E) 给出外层 Module.End (Module.End R E) E；x_1,...,x_n∈E 给出 n:ℕ 与 x:Fin n→E。三者合计正好覆盖 ^A 的绑定头及类型。 |
| b5 | ^B | 已定位 | 模型 | there exists an element α∈R 只引入存在量词绑定 α:R，对应量词头 ^B；存在体的索引等式由 b6 继续定位。 |
| b6 | C | 已定位 | 模型 | such that α x_i=f(x_i) for i=1,...,n 同时给出索引量词 ∀i:Fin n 与方程 α•x i=f(x i)，其最小完整子树是 C（包含 D）。 |
| b7 | — | 未判定 | 模型 | 原文称对象 F 在 R' 上有限生成，但 F 未在材料中声明；目录中的 F 是满射陈述，而有限生成条件 E 明确只针对 E。只有猜作 F 为 E 的笔误才能对应，不能据此判定。　未判定部分 缺少对象 F 的声明或原文对 E 的明确指称，无法把该有限生成条件可靠定位到目录中的条件 E。 |
| b8 | F | 已定位 | 模型 | then the natural map R→End_{R'}(E) is surjective 对应自然映射 Module.toModuleEnd (Module.End R E) E 的满射性，正是目录中的 F。 |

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

E、parameter.2、parameter.3

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
