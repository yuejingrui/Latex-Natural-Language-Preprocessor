# p10 · 交换局部环上的有限生成平坦模 · A 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(A, B)`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `LHYQ-FWB`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次引入对象 R，并明确说它是 commutative local ring；parameter.0 给出 R 的类型，parameter.2 是 CommRing R，parameter.3 是 IsLocalRing R。 |
| b2 | parameter.1 + parameter.5 + parameter.6 + parameter.7 | 已定位 | 模型 | 原文首次引入 M，并说它是 over R 的 finite flat module；parameter.1 给出 M 的类型，parameter.5 是 Module R M，parameter.6 是 Module.Finite R M，parameter.7 是 Module.Flat R M。 |
| b3 | A | 已定位 | 程序 | 简单主谓短句，M 的同名绑定唯一且为末参数，free 在谓词名中完整出现 |
| b4 | ^B + C | 已定位 | 模型 | 原文的 x_1,...,x_n∈M 对应 ^B 中 n : ℕ、x : Fin n → M 的绑定；其剩余类构成 M/mM over R/m 的基对应条件子树 C，其中存在剩余域上的基 b，且 D/E 给出 b i = 1⊗ₜ[R] x i。 |
| b5 | F | 已定位 | 模型 | 原文的 x_1,...,x_n form a basis of M over R 对应结论子树 F：存在 Module.Basis (Fin n) R M，且 G/H 逐项给出该基元素等于 x i。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let R be a commutative local ring, | parameter.3, ^C, C, B, parameter.2, parameter.0 |
| b2 | declaration | and let M be a finite flat module over R. | parameter.6, parameter.7, parameter.5, A, ^C, ^F |
| b3 | conclusion | M free. | A, H, G, E, ^B, ^F |
| b4 | condition | In fact, if x_1,...,x_n\in M are elements of M whose residue classes are a basis of M/mM over R/m, | C, ^C, B, F, ^F, E |
| b5 | conclusion | then x_1,...,x_n form a basis of M over R. | F, B, C, ^F, ^C, H |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | R : Type u_1 | parameter.0 |
| parameter.1 | — | M : Type u_2 | parameter.1 |
| parameter.2 | — | 实例 2 : CommRing R | parameter.2 |
| parameter.3 | — | 实例 3 : IsLocalRing R | parameter.3 |
| parameter.4 | — | 实例 4 : AddCommGroup M | parameter.4 |
| parameter.5 | — | 实例 5 : Module R M | parameter.5 |
| parameter.6 | — | 实例 6 : Module.Finite R M | parameter.6 |
| parameter.7 | — | 实例 7 : Module.Flat R M | parameter.7 |
| A | — | Module.Free R M | goal.0 |
| E | D | b i = 1 ⊗ₜ[R] x i | goal.1.body.body.premise.body.body |
| ^D | C | ∀ i : Fin n | goal.1.body.body.premise.body |
| D | C | ∀ i : Fin n · E | goal.1.body.body.premise.body |
| ^C | B | ∃ b : Module.Basis (Fin n) (IsLocalRing.ResidueField R) (IsLocalRing.ResidueField R ⊗[R] M) | goal.1.body.body.premise |
| C | B | ∃ b : Module.Basis (Fin n) (IsLocalRing.ResidueField R) (IsLocalRing.ResidueField R ⊗[R] M) · D | goal.1.body.body.premise |
| H | G | b i = x i | goal.1.body.body.body.body.body |
| ^G | F | ∀ i : Fin n | goal.1.body.body.body.body |
| G | F | ∀ i : Fin n · H | goal.1.body.body.body.body |
| ^F | B | ∃ b : Module.Basis (Fin n) R M | goal.1.body.body.body |
| F | B | ∃ b : Module.Basis (Fin n) R M · G | goal.1.body.body.body |
| ^B | — | ∀ n : ℕ, x : Fin n → M | goal.1, goal.1.body |
| B | — | ∀ n : ℕ, x : Fin n → M · implies(C, F) | goal.1 |

## 仍未引用的形式位置

parameter.4

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
