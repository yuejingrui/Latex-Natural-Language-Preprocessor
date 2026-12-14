# p06 · 浸入 Lie 子群结构的唯一性 · B 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(A, D)`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `HEGJ-62Y`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.1 + parameter.2 + parameter.3 + parameter.4 + parameter.5 | 已定位 | 模型 | 原文首次给出 G 为李群、A 为其抽象子群，并给出 A 上的流形结构及使包含映射成为子流形的条件；对应 G 的流形声明与群、李群实例 parameter.0–parameter.2，A 的子群声明 parameter.3，流形结构 S 的声明 parameter.4，以及浸入条件 parameter.5。 |
| b2 | parameter.5 | 已定位 | 模型 | b2 将 i 说明为包含映射；parameter.5 的浸入条件中出现 subsetInclusion G (↑A) S，直接承载 b1 所提固定结构下的包含映射。 |
| b3 | A | 已定位 | 模型 | “unique such manifold structure”表示任意另一流形结构 T 若满足浸入条件便与已有结构 S 同结构；目录整树键 A 正是 ∀T : ManifoldOn ↥A，Immersion … → SameStructure S T，包含量词、条件和结论。 |
| b4 | D | 已定位 | 模型 | D 为 IsLieGroupStructure S，直接表示在固定的流形结构 S 下 A 成为李群结构，对应原文“in this manifold structure, A is a Lie group”。 |
| b5 | parameter.3 + parameter.5 + D | 部分定位 | 模型 | A 是 G 的子群由 parameter.3 承载，包含映射的浸入条件由 parameter.5 承载，A 的李群结构由 D 承载；但目录中没有单独表达 (A,i) 是 G 的李子群的谓词或聚合结论。　未判定部分 缺少“ (A,i) 是 G 的 Lie subgroup ”的显式聚合断言或对应谓词位置。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | condition | If an abstract subgroup A of a Lie group G has a manifold structure (that is, a second countable locally Euclidean topology together with a differentiable structure) which makes (A,i) into a submanifold of G, | D, parameter.2, A, parameter.3, C, B |
| b2 | declaration | where i is the inclusion map, | parameter.5, B, A |
| b3 | conclusion | then it has a unique such manifold structure, | A, C, D, B, ^A, parameter.0 |
| b4 | conclusion | and in this manifold structure, A is a Lie group, | D, parameter.2, A, C, parameter.1, B |
| b5 | conclusion | and hence (A,i) is a Lie subgroup of G. | parameter.3, D, parameter.2, C, B, parameter.4 |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | G : SmoothManifold | parameter.0 |
| parameter.1 | — | 实例 1 : Group G.carrier | parameter.1 |
| parameter.2 | — | 实例 2 : LieGroup (model G.dim) ∞ G.carrier | parameter.2 |
| parameter.3 | — | A : Subgroup G.carrier | parameter.3 |
| parameter.4 | — | S : ManifoldOn ↥A | parameter.4 |
| parameter.5 | — | hS : Immersion S.manifold G (subsetInclusion G (↑A) S) | parameter.5 |
| B | A | Immersion T.manifold G (subsetInclusion G (↑A) T) | goal.0.body.premise |
| C | A | SameStructure S T | goal.0.body.body |
| ^A | — | ∀ T : ManifoldOn ↥A | goal.0 |
| A | — | ∀ T : ManifoldOn ↥A · implies(B, C) | goal.0 |
| D | — | IsLieGroupStructure S | goal.1 |

## 仍未引用的形式位置

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
