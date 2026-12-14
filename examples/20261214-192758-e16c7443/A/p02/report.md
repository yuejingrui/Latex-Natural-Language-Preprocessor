# p02 · 相关向量场的 Lie 括号仍然相关 · A 轮

自然语言 v0.8.5-r3　形式视图 original　模型 replay

目标 `A`。^ 只取量词或 let 头，字母包含完整子树，外层参数单列。同一行的多个位置共同支持一组原文。

ModelBridge 验证码 `QC4E-NAN`

## 对应关系

| 原文块 | 形式位置 | 状态 | 来源 | 定位依据与剩余疑点 |
|---|---|---|---|---|
| b1 | parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次明写 φ: M→N 且为 C^∞：M、N 对应流形声明，φ 对应映射声明，C^∞ 对应光滑映射条件。 |
| b2 | parameter.4 + parameter.5 + parameter.8 + parameter.9 | 已定位 | 模型 | X、X1 对应 M 上的向量场声明，smooth vector fields 分别对应其光滑向量场条件；M 已在 b1 首次出现，此处不重复取。 |
| b3 | parameter.6 + parameter.7 + parameter.10 + parameter.11 | 已定位 | 模型 | Y、Y1 对应 N 上的向量场声明，smooth vector fields 分别对应其光滑向量场条件；N 已在 b1 首次出现，此处不重复取。 |
| b4 | parameter.12 | 已定位 | 程序 | 完整关系词 related 与有序参数 φ, X, Y 一致，前置参数限于类型背景 |
| b5 | parameter.13 | 已定位 | 程序 | 完整关系词 related 与有序参数 φ, X1, Y1 一致，前置参数限于类型背景 |
| b6 | A | 已定位 | 模型 | 结论中的 [X,X1] 与 [Y,Y1] 是两次李括号，整体恰为 Related M N φ [X,X1] [Y,Y1]，对应结论子树 A。 |

## 原文与候选

| 块 | 角色 | 原文 | 排名前六且有共用线索的位置 |
|---|---|---|---|
| b1 | declaration | Let \varphi: M\toN be C^\infty. | parameter.2, parameter.12, parameter.13, parameter.3, A, parameter.0 |
| b2 | declaration | Let X and X1 be smooth vector fields on M, | A, parameter.8, parameter.9, parameter.0, parameter.3, parameter.4 |
| b3 | declaration | and let Y and Y1 be smooth vector fields on N. | A, parameter.10, parameter.11, parameter.1, parameter.3, parameter.6 |
| b4 | condition | If X is \varphi-related to Y, | parameter.12, A, parameter.13, parameter.10, parameter.8, parameter.3 |
| b5 | condition | and if X1 is \varphi-related to Y1, | parameter.13, A, parameter.12, parameter.11, parameter.9, parameter.3 |
| b6 | conclusion | then [X,X1] is \varphi-related to [Y,Y1]. | A, parameter.12, parameter.13, parameter.10, parameter.11, parameter.4 |

## 形式位置

| 位置 | 所属 | 表达式 | 节点路径 |
|---|---|---|---|
| parameter.0 | — | M : SmoothManifold | parameter.0 |
| parameter.1 | — | N : SmoothManifold | parameter.1 |
| parameter.2 | — | φ : M.carrier → N.carrier | parameter.2 |
| parameter.3 | — | hφ : SmoothMap M N φ | parameter.3 |
| parameter.4 | — | X : Field M | parameter.4 |
| parameter.5 | — | X₁ : Field M | parameter.5 |
| parameter.6 | — | Y : Field N | parameter.6 |
| parameter.7 | — | Y₁ : Field N | parameter.7 |
| parameter.8 | — | hX : SmoothField M X | parameter.8 |
| parameter.9 | — | hX₁ : SmoothField M X₁ | parameter.9 |
| parameter.10 | — | hY : SmoothField N Y | parameter.10 |
| parameter.11 | — | hY₁ : SmoothField N Y₁ | parameter.11 |
| parameter.12 | — | hXY : Related M N φ X Y | parameter.12 |
| parameter.13 | — | hXY₁ : Related M N φ X₁ Y₁ | parameter.13 |
| A | — | Related M N φ (VectorField.mlieBracket (model M.dim) X X₁) (VectorField.mlieBracket (model N.dim) Y Y₁) | goal |

## 仍未引用的形式位置

无

此项只统计头部、原子和外层组件的引用范围，含隐式类型背景。相同位置可复用。

[机器记录](result.json)
