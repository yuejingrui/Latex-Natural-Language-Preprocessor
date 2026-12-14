# p10 · 交换局部环上的有限生成平坦模 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(A, B)`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `F3LC-QPQ`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文声明 R 为交换局部环：parameter.0 给出 R 的类型，实例 parameter.2 为 CommRing R，parameter.3 为 IsLocalRing R。 |
| b2 | parameter.1 + parameter.4 + parameter.5 + parameter.6 + parameter.7 | 已定位 | 模型 | 原文首次声明 M 为 R 上的有限平坦模：parameter.1 给出 M 的类型，parameter.4 和 parameter.5 给出其加法交换群与 R-模结构，parameter.6 与 parameter.7 分别对应 finite 和 flat；R 已在 b1 首次声明，不重复列入。 |
| b3 | A | 已定位 | 程序 | 简单主谓短句，M 的同名绑定唯一且为末参数，free 在谓词名中完整出现 |
| b4 | ^B + C | 已定位 | 模型 | 原文引入 x_1,...,x_n∈M，对应 ^B 中 n : ℕ 与 x : Fin n → M；其剩余类构成 M/mM 在 R/m 上的基，对应 C 中存在基 b 且由 D、E 表达 b i = 1 ⊗ₜ[R] x i，即 x i 的剩余类给出该基。 |
| b5 | F | 已定位 | 模型 | 原文结论 x_1,...,x_n 构成 M 在 R 上的基，对应 F 中存在 Module.Basis (Fin n) R M 的基 b，并由子项 G、H 表达每个 b i = x i；n 与 x 的绑定由前文同一局部量词的 ^B 提供。 |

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

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
