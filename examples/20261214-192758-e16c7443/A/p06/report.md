# p06 · 浸入 Lie 子群结构的唯一性 · A 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `and(A, D)`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `N8RU-2X4`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.1 + parameter.2 + parameter.3 + parameter.4 + parameter.5 | 部分定位 | 模型 | 原文首次写明 Lie 群 G 与抽象子群 A，并把某个流形结构及包含映射 i 的子流形/浸入条件作为前提；这对应 G 的光滑流形类型、Group 与 LieGroup 实例、A : Subgroup G.carrier、S : ManifoldOn ↥A，以及 hS 中的 Immersion 与 subsetInclusion。　未判定部分 目录只显示 ManifoldOn ↥A 这一聚合类型，无法逐项看到括号内“第二可数、局部欧氏拓扑和可微结构”的展开；原文“submanifold”与形式中 Immersion 的完整子流形关系也未单独显示。 |
| b2 | A | 已定位 | 模型 | “唯一这样的流形结构”对应整棵 A 树：对任意 T : ManifoldOn ↥A，若满足 B 中的 Immersion 前提，则 C 给出 SameStructure S T，故须保留量词头以及前提和结论。 |
| b3 | D | 已定位 | 模型 | “在这个流形结构下 A 是 Lie 群”直接对应 D 的 IsLieGroupStructure S，其中 S 即前文确定的流形结构。 |
| b4 | D + parameter.5 | 部分定位 | 模型 | “Lie subgroup of G”可分别联系到 D 的 Lie 群结构以及 parameter.5 中含 subsetInclusion 并浸入 G 的条件。　未判定部分 目录没有独立的 Lie 子群谓词，也没有把 A、S 与 G 组合成 Lie subgroup 结论的形式分支，因而该复合结论的整体位置无法判定。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | condition | If an abstract subgroup A of a Lie group G has a manifold structure (that is, a second countable locally Euclidean topology together with a differentiable structure) which makes (A,i) into a submanifold of G, where i is the inclusion map, | D, A, parameter.2, B, parameter.5, parameter.3 |
| b2 | conclusion | then it has a unique such manifold structure, | A, C, D, B, ^A, parameter.0 |
| b3 | conclusion | and in this manifold structure, A is a Lie group, | D, parameter.2, A, C, parameter.1, B |
| b4 | conclusion | and hence (A,i) is a Lie subgroup of G. | parameter.3, D, parameter.2, C, B, parameter.4 |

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
