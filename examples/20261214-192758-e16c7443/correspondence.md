# 原文逻辑块与形式位置总表

[逐块审阅](review.html)　[批次汇总](report.md)　[机器表](correspondence.json)

每行保留一个原始判定组。多个原文块可能合用一行。^ 只取头部，普通字母取完整子树，外层对象及假设单列。位置编号只在本题所列视图内有效。

## [A / p01　Frobenius 定理及局部积分叶的唯一性](A/p01/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let \mathcal{D} be a c-dimensional, involutive, C^\infty distribution on M^d. | parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次引入底流形 M、维数参数 c 与分布 𝒟，并称 𝒟 是 c 维、对合的分布；parameter.0 声明 M，parameter.1 声明 c，parameter.2 给出 D : Distribution M c，parameter.3 给出 hD : Involutive M D。 |  |
| b2 | Let m \in M. | parameter.4 | 已定位 | 模型 | 原文“m ∈ M”引入点 m，parameter.4 正声明 m : M.carrier；M 已在 b1 引入，这里只是引用。 |  |
| b3 | there exists an integral manifold of \mathcal{D} passing through m. | A | 已定位 | 模型 | 原文断言存在经过 m 的 𝒟 的积分流形；A 是完整存在子树，包含绑定 N、ι，B 的 IntegralManifold M D N ι，以及 C 的 m ∈ range ι。 |  |
| b4 | Indeed, there exists a cubic coordinate system (U,\varphi) which is centered at m, with coordinate functions x1 , ••• , xd | ^D + E + F + G | 已定位 | 模型 | 原文存在以 m 为中心的立方坐标图；^D 绑定 chart : SmoothChart M，E 给出 m ∈ chart.source，F 给出 chart m = 0，G 连同其 H、I 给出半径 r&gt;0 及盒状目标域，承载立方坐标图；坐标函数由 chart 及 I 中的 Fin M.dim 坐标索引承载。J、O 留给后续块。 |  |
| b5 | such that the slices x_i = constant for all i \in {c + 1, ... , d} are integral manifolds of \mathcal{D}; | J | 已定位 | 模型 | 原文称这些坐标切片都是 𝒟 的积分流形；J 是对目标域内所有参数 a，存在积分流形且其像等于 Slice M c chart a 的完整全称分支，K 给出 a 位于目标域的条件。 |  |
| b6 | and if (N,\varphi) is a connected integral manifold of \mathcal{D} such that \varphi(N) \subset U, | ^O + P + Q + R | 已定位 | 模型 | 原文“若 (N,φ) 是连通积分流形且 φ(N) ⊂ U”对应 O 的量词头与前提：^O 绑定 N、ι，P 给出 ConnectedSpace N.carrier，Q 给出 IntegralManifold M D N ι，R 给出 range ι ⊆ chart.source。结论 S 留给 b7。 |  |
| b7 | then \varphi(N) lies in one of these slices. | S | 已定位 | 模型 | 原文“则 φ(N) 位于某个切片中”对应 O 的结论分支 S：存在 a，且 T 给出 a 位于目标域，U 给出 range ι ⊆ Slice M c chart a。 |  |

## [A / p02　相关向量场的 Lie 括号仍然相关](A/p02/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let \varphi: M\toN be C^\infty. | parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次明写 φ: M→N 且为 C^∞：M、N 对应流形声明，φ 对应映射声明，C^∞ 对应光滑映射条件。 |  |
| b2 | Let X and X1 be smooth vector fields on M, | parameter.4 + parameter.5 + parameter.8 + parameter.9 | 已定位 | 模型 | X、X1 对应 M 上的向量场声明，smooth vector fields 分别对应其光滑向量场条件；M 已在 b1 首次出现，此处不重复取。 |  |
| b3 | and let Y and Y1 be smooth vector fields on N. | parameter.6 + parameter.7 + parameter.10 + parameter.11 | 已定位 | 模型 | Y、Y1 对应 N 上的向量场声明，smooth vector fields 分别对应其光滑向量场条件；N 已在 b1 首次出现，此处不重复取。 |  |
| b4 | If X is \varphi-related to Y, | parameter.12 | 已定位 | 程序 | 完整关系词 related 与有序参数 φ, X, Y 一致，前置参数限于类型背景 |  |
| b5 | and if X1 is \varphi-related to Y1, | parameter.13 | 已定位 | 程序 | 完整关系词 related 与有序参数 φ, X1, Y1 一致，前置参数限于类型背景 |  |
| b6 | then [X,X1] is \varphi-related to [Y,Y1]. | A | 已定位 | 模型 | 结论中的 [X,X1] 与 [Y,Y1] 是两次李括号，整体恰为 Related M N φ [X,X1] [Y,Y1]，对应结论子树 A。 |  |

## [A / p03　光滑向量场的三种刻画](A/p03/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let X be a vector field on M. | parameter.1 | 已定位 | 模型 | 原文“Let X be a vector field on M”中的 X 对应参数声明 X : Field M，Field M 即 M 上向量场的类型。 |  |
| b2 | the following are equivalent: (a) X is C^\infty | B | 已定位 | 模型 | 分支“(a) X is C^∞”对应 B 的 SmoothField M X；“the following are equivalent”是列举引导语，等价关系由 A 中的关系结构聚合。 |  |
| b3 + b4 + b5 | (b) If (U, x1, ..., X_d) is a coordinate system on M, and if {a_i} is the collection of functions on U defined by X\|U=\sum_{i=1}^{d} a_i \partial/\partial x_i, then a_i\in C^\infty(U) | ^A | 已定位 | 模型 | ^A 的定义值为 ∀ (c : SmoothChart M) (i : Fin M.dim), SmoothScalarOn M (fun x =&gt; (chartVector M c x (X x)).ofLp i) c.chart.source；其中坐标卡 c 对应 (U, x_i)，指标 i 对应系数 a_i，chartVector 的坐标分量对应由 X\|U = Σ a_i ∂/∂x_i 定义的函数 a_i，SmoothScalarOn … c.chart.source 对应 a_i ∈ C^∞(U)。三块合起来正是该 coefficientsSmooth 定义。 |  |
| b6 + b7 + b8 | (c) Whenever V is open in M and f\in C^\infty(V), then X(f)\in C^\infty(V). | D | 部分定位 | 模型 | 三块合起来给出 (c) 的“V 为 M 中开集、f ∈ C^∞(V)，则 X(f) ∈ C^∞(V)”，整体聚合对应 D 的 ActsSmoothlyOnFunctions M X。 | 目录中的 D 未展开其内部定义，因而 V 为开集、f 的光滑性以及 X(f) 光滑这三个子条件不能逐项定位。 |

## [A / p04　正则水平集的唯一流形结构](A/p04/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Assume that \psi: M^c \to N^d is C^\infty, | parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次明写映射源 M^c、目标 N^d 与 ψ: M^c→N^d 且为 C^∞；分别对应 M、N 的声明、ψ 的类型及 SmoothMap 条件。 |  |
| b2 | that n is a point of N, | parameter.4 | 已定位 | 模型 | 原文“n is a point of N”对应参数 n : N.carrier。 |  |
| b3 | that P = \psi^-1(n) is non-empty, | ^A + parameter.5 | 已定位 | 模型 | 原文首次定义 P = ψ⁻¹(n) 并称其非空；let 头 ^A 承载 P 的定义，parameter.5 承载 Nonempty 条件。 |  |
| b4 | and that d\psi: M_m\to N_{\psi(m)} is surjective for all m\in P. | parameter.6 | 已定位 | 模型 | 原文对 m∈P（即 ψ m = n）要求 dψ 满射；parameter.6 正是对所有 m 在 ψ m = n 条件下 mfderiv 满射的量词化条件。 |  |
| b5 | P has a unique manifold structure | ^B + F | 已定位 | 模型 | “P has a unique manifold structure”中的存在由存在量词头 ^B 承载，唯一性由对所有 T 满足相应浸入条件时 SameStructure S T 的 F 承载；具体性质留给后续块。 |  |
| b6 | such that (P,i) is a submanifold of M, where i is the inclusion map. | C | 已定位 | 模型 | 原文“such that (P,i) is a submanifold of M, where i is the inclusion map”对应 C 中 S.manifold 到 M 的 Immersion，映射为包含映射 subsetInclusion。 |  |
| b7 | Moreover, i: P\to M is actually an imbedding, | D | 已定位 | 模型 | 原文“i: P→M is actually an imbedding”对应 D 的 Topology.IsEmbedding，作用对象是包含映射 subsetInclusion。 |  |
| b8 | and the dimension of P is c-d. | E | 已定位 | 模型 | 原文“dimension of P is c-d”对应 E 中 S.manifold.dim = M.dim - N.dim。 |  |

## [A / p05　外微分的存在唯一性](A/p05/report.md)　expanded

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | There exists a unique anti-derivation d: E*(M)\to E*(M) of degree +1 | ^A + B | 已定位 | 模型 | 原文“存在唯一……次数 +1”对应 ^A 的 ∃! D 及类型 D : (k : ℕ) → Form M k →ₗ[ℝ] Form M (k + 1)；“anti-derivation”的乘积求导律由 B 所辖的 C 承载，即对任意 p、q、α、β 的楔积求导等式。 |  |
| b2 | such that (1) d^2 = 0 | D | 已定位 | 模型 | 原文“d^2 = 0”对应 D 所辖的 E：对任意 k : ℕ、w : Form M k，有 (D (k + 1)) ((D k) w) = 0；D 含所需的 k、w 绑定，是该条件的完整子树。 |  |
| b3 | (2) Whenever f\in C^\infty(M) = E^0(M), df is the differential of f. | F | 已定位 | 模型 | 原文“f∈C∞(M) = E^0(M)，df 是 f 的微分”对应 F 所辖的 G：对 w : Form M 0 及 x、v，((D 0) w) 在 x 处对 v 的取值等于 evalZeroForm M w 的 mfderiv 在 x 处对 v 的取值。 |  |

## [A / p06　浸入 Lie 子群结构的唯一性](A/p06/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | If an abstract subgroup A of a Lie group G has a manifold structure (that is, a second countable locally Euclidean topology together with a differentiable structure) which makes (A,i) into a submanifold of G, where i is the inclusion map, | parameter.0 + parameter.1 + parameter.2 + parameter.3 + parameter.4 + parameter.5 | 部分定位 | 模型 | 原文首次写明 Lie 群 G 与抽象子群 A，并把某个流形结构及包含映射 i 的子流形/浸入条件作为前提；这对应 G 的光滑流形类型、Group 与 LieGroup 实例、A : Subgroup G.carrier、S : ManifoldOn ↥A，以及 hS 中的 Immersion 与 subsetInclusion。 | 目录只显示 ManifoldOn ↥A 这一聚合类型，无法逐项看到括号内“第二可数、局部欧氏拓扑和可微结构”的展开；原文“submanifold”与形式中 Immersion 的完整子流形关系也未单独显示。 |
| b2 | then it has a unique such manifold structure, | A | 已定位 | 模型 | “唯一这样的流形结构”对应整棵 A 树：对任意 T : ManifoldOn ↥A，若满足 B 中的 Immersion 前提，则 C 给出 SameStructure S T，故须保留量词头以及前提和结论。 |  |
| b3 | and in this manifold structure, A is a Lie group, | D | 已定位 | 模型 | “在这个流形结构下 A 是 Lie 群”直接对应 D 的 IsLieGroupStructure S，其中 S 即前文确定的流形结构。 |  |
| b4 | and hence (A,i) is a Lie subgroup of G. | D + parameter.5 | 部分定位 | 模型 | “Lie subgroup of G”可分别联系到 D 的 Lie 群结构以及 parameter.5 中含 subsetInclusion 并浸入 G 的条件。 | 目录没有独立的 Lie 子群谓词，也没有把 A、S 与 G 组合成 Lie subgroup 结论的形式分支，因而该复合结论的整体位置无法判定。 |

## [A / p07　可定向性的三种刻画](A/p07/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let M be a differentiable manifold of dimension n. | parameter.0 | 部分定位 | 模型 | 原文“Let M be a differentiable manifold”对应对象声明 parameter.0（M : SmoothManifold）；但“of dimension n”中的维数 n 在目录中没有独立声明或参数位置。 | 缺少维数 n 或相应维数约束的形式位置；目录仅在 C 中通过 M.dim 间接出现维数。 |
| b2 | the following are equivalent: (a) M is orientable. | A | 已定位 | 模型 | 原文“(a) M is orientable”直接对应目录中的结论位置 A（Orientable M）；“the following are equivalent”是命题连接引导语，无独立目录键。 |  |
| b3 | (b) There is a collection \phi = {(V,\psi)} of coordinate systems on M | B | 部分定位 | 模型 | 原文引入 M 上的坐标系统集合 φ，属于 B（PositiveAtlas M）所概括的图册条件；但目录中的 B 未展开，无法确认集合、坐标系统及其存在性在 B 内部的逐项位置。 | B 内部“存在坐标系统集合 φ = {(V,ψ)}”的具体形式结构未在目录展开。 |
| b4 | such that M= \bigcup_{(V,psi)\in \phi} | B | 部分定位 | 模型 | 原文“M= ⋃_{(V,psi)∈ φ}”是 φ 中坐标卡覆盖 M 的条件，属于 B（PositiveAtlas M）的图册约束；B 在目录中为不透明聚合位置，未显示覆盖等式分支。 | B 内部关于集合 φ 覆盖 M 的等式“M = ⋃…”无法逐项定位。 |
| b5 | and det(\partial x_i/\partial y_j)&gt;0 on U \cap V whenever (U,x_1,...,x_n) and (V,y_1,...,y_n) belong to \phi. | B | 部分定位 | 模型 | 原文要求 φ 中坐标卡之间的 det(∂x_i/∂y_j)&gt;0，属于 B（PositiveAtlas M）的正向图册约束；目录未展开 B 的内部定义，也没有 U、V、x_i、y_j 的独立位置。 | B 内部坐标变换雅可比行列式正性的条件无法逐项定位。 |
| b6 | (c) There is a nowhere-vanishing n-form on M. | C | 已定位 | 模型 | 原文“(c) There is a nowhere-vanishing n-form on M”对应完整子树 C：存在 w : Form M M.dim，且对所有 x : M.carrier，w x ≠ 0。 |  |

## [A / p08　单位球上微分形式的链同伦](A/p08/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let U be the open unit ball in Euclidean space \mathbb{R}^n | parameter.0 | 部分定位 | 模型 | 原文首次明写维数 n，目录 parameter.0 正是 n : ℕ；但 U、开单位球及欧氏空间的定义未在目录出现。 | 缺少 U、开单位球及 ℝ^n 的形式定义位置。 |
| b2 | and let E^k(U), as usual, be the space of differential k-forms on U. | 空 | 未判定 | 模型 | 目录没有 E^k(U) 或微分 k-形式空间的独立声明；BallForm n k 只出现在映射类型和 ballD 等表达中，不能据此确认其就是该空间声明。 | 缺少可独立对应 E^k(U) 定义的位置，也缺少 E^k(U) 与 BallForm n k 关系的明示。 |
| b3 | for each k \geq 1 there is a linear transformation h_k: E^k(U) -&gt; E^(k-1)(U) | ^A + ^B | 部分定位 | 模型 | ^A 的存在绑定及类型 BallForm n (k + 1) →ₗ[ℝ] BallForm n k 承载存在线性变换族 h 及其源、目标类型，^B 的 ∀ k 对应“for each k”的量词；但目录使用 k : ℕ，未体现 k ≥ 1 的起始限制。 | k ≥ 1 的限制在目录中无对应；E^k(U) 与 BallForm n k 的逐项对应亦未在材料中明示。 |
| b4 | such that h_(k+1)\circ d+d\circ h_k=id. | C | 已定位 | 模型 | C 的复合、加法与恒等映射等式 h (k + 1) ∘ₗ ballD n (k + 1) + ballD n k ∘ₗ h k = LinearMap.id 直接承载原文的 h_(k+1)∘d + d∘h_k = id。 |  |

## [A / p09　Clifford 电路的强模拟](A/p09/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Any Clifford operations, applied to the input state \|0⟩^⊗n followed by the Z measurements, can be simulated efficiently in the strong sense. | A | 已定位 | 模型 | 原文“Any Clifford operations, applied to the input state \|0⟩^⊗n followed by the Z measurements”对应全称电路与测量结果，而“can be simulated efficiently in the strong sense”需要存在模拟机器、多项式时间界及输出概率条件共同承载；这些由整棵结论子树 A 及其中 B、C、D、E、F、G 表达，A 是包含必要外层存在量词的最小完整子树。 |  |

## [A / p10　交换局部环上的有限生成平坦模](A/p10/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let R be a commutative local ring, | parameter.0 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次引入对象 R，并明确说它是 commutative local ring；parameter.0 给出 R 的类型，parameter.2 是 CommRing R，parameter.3 是 IsLocalRing R。 |  |
| b2 | and let M be a finite flat module over R. | parameter.1 + parameter.5 + parameter.6 + parameter.7 | 已定位 | 模型 | 原文首次引入 M，并说它是 over R 的 finite flat module；parameter.1 给出 M 的类型，parameter.5 是 Module R M，parameter.6 是 Module.Finite R M，parameter.7 是 Module.Flat R M。 |  |
| b3 | M free. | A | 已定位 | 程序 | 简单主谓短句，M 的同名绑定唯一且为末参数，free 在谓词名中完整出现 |  |
| b4 | In fact, if x_1,...,x_n\in M are elements of M whose residue classes are a basis of M/mM over R/m, | ^B + C | 已定位 | 模型 | 原文的 x_1,...,x_n∈M 对应 ^B 中 n : ℕ、x : Fin n → M 的绑定；其剩余类构成 M/mM over R/m 的基对应条件子树 C，其中存在剩余域上的基 b，且 D/E 给出 b i = 1⊗ₜ[R] x i。 |  |
| b5 | then x_1,...,x_n form a basis of M over R. | F | 已定位 | 模型 | 原文的 x_1,...,x_n form a basis of M over R 对应结论子树 F：存在 Module.Basis (Fin n) R M，且 G/H 逐项给出该基元素等于 x i。 |  |

## [A / p11　一般环上平坦性的 Tor 刻画](A/p11/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | The following three conditions are equivalent concerning a module M. (i) M is flat. | A + parameter.1 + parameter.3 + parameter.4 | 已定位 | 模型 | 原文“a module M”首次引入对象 M，对应 parameter.1；其作为模的类型结构对应 parameter.3 的 AddCommGroup M 与 parameter.4 的 Module R M；条件“(i) M is flat”对应 A 的 Flat R M。 |  |
| b2 | (ii) Tor_1(M,N) = 0 for all N. | B | 已定位 | 模型 | 原文“(ii) Tor_1(M,N) = 0 for all N”与 B 的 TorOneVanishes R M 整体对应，其中对 N 的全称条件由 B 子树承载；M 在此仅为再次引用。 |  |
| b3 | (iii) Tor_i(M,N) = 0 for all i\geq1 and all N, in other words, M has Tor-dimension 0. | C | 已定位 | 模型 | 原文“(iii) Tor_i(M,N) = 0 for all i≥1 and all N”及“Tor-dimension 0”均对应 C 的 AllPositiveTorVanish R M，其整树承载正次数 Tor 与全称条件。 |  |

## [A / p12　半单模上的密度定理及双中心化子的满射性](A/p12/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let E be a semisimple over R, | parameter.0 + parameter.1 + parameter.2 + parameter.3 + parameter.4 + parameter.5 | 已定位 | 模型 | parameter.0、parameter.1分别引入 R、E，parameter.2、parameter.3、parameter.4给出环 R、可加群 E 和 R-模结构，parameter.5即 IsSemisimpleModule R E，对应 E 在 R 上半单。 |  |
| b2 + b3 + b4 | and let R'=End_R(E). Let f\in End_{R'}(E). Let x_1,...,x_n\in E. | ^A | 已定位 | 模型 | R'=End_R(E) 在形式中以 Module.End R E 内联，正位于 ^A 中 f 的类型 Module.End (Module.End R E) E 的内层；同一量词头还绑定 f : End_{R'}(E)、n : ℕ 以及 x : Fin n → E，对应 b3 的 f 和 b4 的 x_1,…,x_n。 |  |
| b5 | there exists an element \alpha\in R | ^B | 已定位 | 模型 | ^B 的量词头‘∃ α : R’直接对应存在 α∈R；其后的等式由独立块 b6 承担，故只取量词头。 |  |
| b6 | such that \alpha x_i=f(x_i) for i=1,...,n. | C | 已定位 | 模型 | C 的‘∀ i : Fin n · D’承载 i=1,…,n，D 的 α • x i = f (x i) 承载等式 αx_i=f(x_i)，合起来是当前完整条件。 |  |
| b7 | If F is finitelly generated over R', | E | 部分定位 | 模型 | ‘finitely generated over R'’的有限生成形式可由 E 的 Module.Finite (Module.End R E) E 承接，其中 Module.End R E 即 R'；但原文主体写为 F，形式条件主体是 E。 | 目录中没有对象 F 的声明，无法确认 F 与 E 的关系；仅凭疑似笔误不能作完全匹配。 |
| b8 | then the natural map R\to End_{R'}(E) is surjective. | F | 已定位 | 模型 | F 表达 Function.Surjective ⇑(Module.toModuleEnd (Module.End R E) E)，即 R→End_{R'}(E) 的自然映射满射。 |  |

## [A / p13　半单环的同型分量分解](A/p13/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let R be semisimple. | parameter.0 + parameter.2 | 已定位 | 模型 | R 首次声明对应 parameter.0 的 R : Type；semisimple 性质对应 parameter.2 的 IsSemisimpleRing R。 |  |
| b2 | there is only a finite number of non-isomorphic simple left ideals, say L_1,...,L_s. | ^A + B + D + G | 已定位 | 模型 | ^A 引入有限下标 s 及 L_i 的映射；B 表达各 L_i 为简单左理想，D 表达不同下标代表不同构，G 表达任一简单左理想同构于某个 L_i。 |  |
| b3 | If R_i=\sum_{L\sim L_i}L is the sum of all simple left ideals isomorphic to L_i, | ^K | 部分定位 | 模型 | ^K 的 let 定义 I : Fin s → Ideal R := fun i =&gt; isotypicComponent R R ↥(L i) 对应 R_i 的引入和定义值。 | isotypicComponent 内部“与 L_i 同构的所有简单左理想之和”的展开未在目录中显示，内部结构未逐项判定。 |
| b4 | then R_i is a two-sided ideal, which is also a ring (the operations being those induced by R), | M | 部分定位 | 模型 | M 的 ∀ i, (I i).IsTwoSided 对应 R_i 是双边理想；“由 R 诱导运算的环”依赖 Ideal R 的子类型环结构。 | R_i 作为环的诱导运算及环实例未在目录中作为单独位置展开。 |
| b5 | and R is ring isomorphic to the direct product R=\prod_{i=1}^s R_i. | AC | 已定位 | 模型 | AC 给出 Φ : R ≃+ ((i : Fin s) → ↥(I i))，其 AD 保证逐分量乘法保持、AF 给出 Φ 1 i = e i，合起来表达 R 环同构于直积 ∏ R_i。 |  |
| b6 | Each R_i is a simple ring. | O | 已定位 | 模型 | O 的 ∀ i : Fin s, SimpleComponent (I i) 对应每个 R_i 是简单环。 |  |
| b7 | If e_i is its unit element, | ^L + Q + S | 已定位 | 模型 | ^L 首次引入 e : Fin s → R；Q 给出 e i ∈ I i；S 的 e i * x = x 与 x * e i = x（对 x ∈ I i）表达 e_i 是 R_i 的单位元。 |  |
| b8 | then 1=e_1+...+e_s, | W | 已定位 | 模型 | W 的 ∑ i, e i = 1 对应 1 = e_1 + ... + e_s。 |  |
| b9 | and R_i=Re_i. | X | 已定位 | 模型 | X 的 ∀ i : Fin s, ↑(I i) = Set.range (fun r =&gt; r * e i) 对应 R_i = R e_i。 |  |
| b10 + b11 | We have e_i e_j=0 if i\neq j. | Z | 已定位 | 模型 | Z 的 ∀ i j : Fin s, (i ≠ j → e i * e j = 0) 完整对应该句“e_i e_j = 0 if i ≠ j”，其中 AA 为 i ≠ j、AB 为 e i * e j = 0。 |  |

## [A / p14　Riemann 可积的 Lebesgue 判别准则](A/p14/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | A bounded function f: [a,b]\to \mathbb{R} is Riemann integrable | A + parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | b1 首次给出函数 f:[a,b]→ℝ，对应参数 a、b、f；有界条件对应 bounded；结论“Riemann integrable”对应 A。 |  |
| b2 | if and only if its set of discountinuities has Lebesgue measure zero. | B | 已定位 | 模型 | b2 的不连续点集 Lebesgue 测度为零，对应 B 中的 volume {x \| x ∈ Icc a b ∧ ¬ContinuousWithinAt f (Icc a b) x} = 0；iff 仅为关系词。 |  |

## [A / p15　Hilbert 空间紧算子的序列刻画](A/p15/report.md)　expanded

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let H be a Hilbert space | parameter.1 + parameter.3 + parameter.4 + parameter.5 | 已定位 | 模型 | 原文首次声明 H 为 Hilbert 空间；parameter.1 给出 H : Type u_2，parameter.3、parameter.4、parameter.5 分别给出 H 的赋范加法交换群、内积空间和完备性实例，共同承载 Hilbert 空间结构。 |  |
| b2 | and T\in B(H). | parameter.6 | 已定位 | 模型 | 原文 T∈B(H) 首次引入 T；parameter.6 给出 T : H →L[𝕜] H，直接对应 H 上的有界线性算子。H 为再次引用，不另取。 |  |
| b3 | T is compact | A | 已定位 | 模型 | 原文“T is compact”对应双条件左支 A，其内容为 IsCompactOperator ⇑T。 |  |
| b4 | if and only if for every weakly convergent sequence x_n\to x, one has the strong convergence Tx_n\to Tx. | B | 已定位 | 模型 | 原文双条件右支“对每个弱收敛序列 x_n→x，有 Tx_n→Tx”由整树 B 承载：B 含量词头 ^B、弱收敛条件分支 C（展开为对所有有界线性泛函 ℓ 的标量收敛）以及强收敛结论分支 E；B 是包含这些必要绑定的最小完整子树。 |  |

## [B / p01　Frobenius 定理及局部积分叶的唯一性](B/p01/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let \mathcal{D} be a c-dimensional, involutive, C^\infty distribution on M^d. | parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | “on M^d”引入 M，“c-dimensional”给出 c，“distribution”引入 D，且 D : Distribution M c 承载 C∞ 分布类型，“involutive”对应条件 hD : Involutive M D。 |  |
| b2 | Let m \in M. | parameter.4 | 已定位 | 模型 | “m ∈ M”首次引入点 m，对应 parameter.4 的 m : M.carrier。 |  |
| b3 | there exists an integral manifold of \mathcal{D} passing through m. | A | 已定位 | 模型 | “there exists an integral manifold of D passing through m”同时包含存在量词、IntegralManifold M D N ι 以及 m ∈ range ι，对应完整的 ∃ 子树 A。 |  |
| b4 | Indeed, there exists a cubic coordinate system (U,\varphi) which is centered at m, with coordinate functions x1 , ••• , xd | ^D + E + F + G | 已定位 | 模型 | “there exists ... coordinate system (U,φ)”对应 chart 的存在绑定 ^D；“centered at m”对应来源包含 m 的 E 与 φ(m)=0 的 F；“cubic”对应给出坐标立方体目标的 G，坐标函数由 SmoothChart 绑定承载。 |  |
| b5 | such that the slices x_i = constant for all i \in {c + 1, ... , d} are integral manifolds of \mathcal{D}; | J | 已定位 | 模型 | 各余坐标恒定的切片为 D 的积分流形，对应 J 中遍历 chart 目标内参数 a，并断言存在 IntegralManifold 且其像等于 Slice M c chart a。 |  |
| b6 | and if (N,\varphi) is a connected integral manifold of \mathcal{D} | ^O + P + Q | 已定位 | 模型 | 条件句引入任意流形及映射，对应 ^O 中的 N 与 ι 绑定；“connected”对应 P 的 ConnectedSpace N.carrier，“integral manifold of D”对应 Q 的 IntegralManifold M D N ι。 |  |
| b7 | such that \varphi(N) \subset U, | R | 已定位 | 模型 | “(N,φ) 的像包含于 U”对应 R 中的 range ι ⊆ chart.chart.source。 |  |
| b8 | then \varphi(N) lies in one of these slices. | S | 已定位 | 模型 | “lies in one of these slices”包含某个切片参数 a ∈ 坐标目标以及 range ι ⊆ Slice M c chart a，正是完整的 ∃ 子树 S。 |  |

## [B / p02　相关向量场的 Lie 括号仍然相关](B/p02/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let \varphi: M\toN be C^\infty. | parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次明写 M、N 以及映射 φ: M→N，并要求 φ 为 C∞；对应流形声明 parameter.0、parameter.1，函数声明 parameter.2，以及光滑性条件 parameter.3。 |  |
| b2 | Let X and X1 be smooth vector fields on M, | parameter.4 + parameter.5 + parameter.8 + parameter.9 | 已定位 | 模型 | 原文声明 X、X₁，并说明二者是 M 上的光滑向量场；对应两个向量场声明 parameter.4、parameter.5 及光滑性条件 parameter.8、parameter.9。 |  |
| b3 | and let Y and Y1 be smooth vector fields on N. | parameter.6 + parameter.7 + parameter.10 + parameter.11 | 已定位 | 模型 | 原文声明 Y、Y₁，并说明二者是 N 上的光滑向量场；对应两个向量场声明 parameter.6、parameter.7 及光滑性条件 parameter.10、parameter.11。 |  |
| b4 | If X is \varphi-related to Y, | parameter.12 | 已定位 | 程序 | 完整关系词 related 与有序参数 φ, X, Y 一致，前置参数限于类型背景 |  |
| b5 | and if X1 is \varphi-related to Y1, | parameter.13 | 已定位 | 程序 | 完整关系词 related 与有序参数 φ, X1, Y1 一致，前置参数限于类型背景 |  |
| b6 | then [X,X1] is \varphi-related to [Y,Y1]. | A | 已定位 | 模型 | 结论的完整形式断言 A：Related M N φ 作用于两个对应括号 [X,X₁] 与 [Y,Y₁]，目录中 A 正是该完整结论表达式。 |  |

## [B / p03　光滑向量场的三种刻画](B/p03/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let X be a vector field on M. | parameter.0 + parameter.1 | 已定位 | 模型 | 原文“Let X be a vector field on M”首次明写 M 与 X：parameter.0 声明 M : SmoothManifold，parameter.1 声明 X : Field M；向量场的类型由此对应，C∞ 性质不在本块。 |  |
| b2 | the following are equivalent: (a) X is C^\infty | B | 部分定位 | 模型 | “(a) X is C^∞”直接对应等价式的首项 B = SmoothField M X，取该项不占用后文独立展开的分支。 | “the following are equivalent”对应的外层 and(iff(B,C), iff(C,D)) 只出现在整棵 A 中；取 A 会覆盖后文独立分支，目录中没有仅表示该外层等价连接的最小键，故外层等价关系未定位。 |
| b3 + b4 + b5 | (b) If (U, x1, ..., X_d) is a coordinate system on M, and if {a_i} is the collection of functions on U defined by X\|U=\sum_{i=1}^{d} a_i \partial/\partial x_i, then a_i\in C^\infty(U) | ^A + C | 已定位 | 模型 | 三块合述分支 (b)：c : SmoothChart M 对应坐标系统；fun x =&gt; (chartVector M c x (X x)).ofLp i 对应 X 在坐标卡中的系数 a_i；SmoothScalarOn ... c.chart.source 对应所有 a_i ∈ C^∞(U)。C 是等价式中的命名命题 coefficientsSmooth，^A 的 let 定义值直接承载这些量词与光滑性条件。 |  |
| b6 + b7 + b8 | (c) Whenever V is open in M and f\in C^\infty(V), then X(f)\in C^\infty(V). | D | 部分定位 | 模型 | 三块合述分支 (c)：V 开于 M、f ∈ C∞(V) 时 X(f) ∈ C∞(V)，整体对应等价式中的命名命题 D = ActsSmoothlyOnFunctions M X。 | 目录中的 D 只有不透明名称，未展开 V 为开集、f 光滑及 X(f) 光滑等内部条件，无法逐项定位。 |

## [B / p04　正则水平集的唯一流形结构](B/p04/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Assume that \psi: M^c \to N^d is C^\infty, | parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次明写 ψ: M^c→N^d 且为 C∞；parameter.0、parameter.1 分别声明流形 M、N，parameter.2 给出 ψ : M.carrier→N.carrier，parameter.3 给出 SmoothMap M N ψ。 |  |
| b2 | that n is a point of N, | parameter.4 | 已定位 | 模型 | 原文“n is a point of N”对应 parameter.4 的 n : N.carrier。 |  |
| b3 | that P = \psi^-1(n) is non-empty, | ^A + parameter.5 | 已定位 | 模型 | 原文定义 P = ψ^-1(n)，对应 ^A 的 let P : Set M.carrier := ψ ⁻¹' {n}；非空条件对应 parameter.5 的 (ψ ⁻¹' {n}).Nonempty。 |  |
| b4 | and that d\psi: M_m\to N_{\psi(m)} is surjective for all m\in P. | parameter.6 | 已定位 | 模型 | 原文对 m∈P 要求 dψ: M_m→N_ψ(m) 满射；parameter.6 为 ∀m, ψ m = n → Function.Surjective (mfderiv ψ m)，其中 ψ m = n 即 m∈ψ^-1(n)。 |  |
| b5 | P has a unique manifold structure | ^B + F | 已定位 | 模型 | “has a ...”由 ^B 的 ∃ S : ManifoldOn ↑P 承载；“unique manifold structure”的唯一性由 F 的 ∀T, 在 T 的包含映射为浸入时推出 SameStructure S T 承载。 |  |
| b6 | such that (P,i) is a submanifold of M, | C | 已定位 | 模型 | “such that (P,i) is a submanifold of M”中使包含映射成为子流形结构的要求对应 C 的 Immersion S.manifold M (subsetInclusion M P S)；后文 b8 再单独给出 imbedding。 |  |
| b7 | where i is the inclusion map. | C + D | 部分定位 | 模型 | C、D 中的 subsetInclusion M P S 是原文 i 的实际出现；G 中同类表达式处于不同局部绑定 T 下，不能当作原文的 i。 | 目录没有 i 的独立声明或映射类型绑定，只能定位到 C、D 中内联的 subsetInclusion M P S，无法将“i 为包含映射”从整棵浸入或嵌入谓词中单独取出。 |
| b8 | Moreover, i: P\to M is actually an imbedding, | D | 已定位 | 模型 | “i: P→M is actually an imbedding”对应 D 的 Topology.IsEmbedding (subsetInclusion M P S)。 |  |
| b9 | and the dimension of P is c-d. | E | 已定位 | 模型 | “the dimension of P is c-d”对应 E 的 S.manifold.dim = M.dim - N.dim。 |  |

## [B / p05　外微分的存在唯一性](B/p05/report.md)　expanded

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | There exists a unique anti-derivation d: E*(M)\to E*(M) of degree +1 | ^A + B | 已定位 | 模型 | “存在唯一”及从 E*(M) 到 E*(M) 的次数 +1 映射对应 ^A 的 ∃! D 和类型 (k : ℕ) → Form M k →ₗ[ℝ] Form M (k+1)；“anti-derivation”对应 B 对 p、q、α、β 的量词及 C 中带 (-1)^p 的 Leibniz 方程。 |  |
| b2 | such that (1) d^2 = 0 | D | 已定位 | 模型 | d² = 0 对应 D 在 ∀ k : ℕ, w : Form M k 下要求 E，即 (D (k + 1)) ((D k) w) = 0。 |  |
| b3 + b4 | (2) Whenever f\in C^\infty(M) = E^0(M), df is the differential of f. | F | 已定位 | 模型 | “Whenever f∈C^∞(M)=E^0(M)”引入零次形式 w，“df is the differential of f”是该全称语句的结论；F 同时包含 w : Form M 0 与点 x、切向量 v 的绑定，以及 G 中 (D 0) w 在 v 上的值与 evalZeroForm M w 的 mfderiv 沿 v 的值相等。 |  |

## [B / p06　浸入 Lie 子群结构的唯一性](B/p06/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | If an abstract subgroup A of a Lie group G has a manifold structure (that is, a second countable locally Euclidean topology together with a differentiable structure) which makes (A,i) into a submanifold of G, | parameter.0 + parameter.1 + parameter.2 + parameter.3 + parameter.4 + parameter.5 | 已定位 | 模型 | 原文首次给出 G 为李群、A 为其抽象子群，并给出 A 上的流形结构及使包含映射成为子流形的条件；对应 G 的流形声明与群、李群实例 parameter.0–parameter.2，A 的子群声明 parameter.3，流形结构 S 的声明 parameter.4，以及浸入条件 parameter.5。 |  |
| b2 | where i is the inclusion map, | parameter.5 | 已定位 | 模型 | b2 将 i 说明为包含映射；parameter.5 的浸入条件中出现 subsetInclusion G (↑A) S，直接承载 b1 所提固定结构下的包含映射。 |  |
| b3 | then it has a unique such manifold structure, | A | 已定位 | 模型 | “unique such manifold structure”表示任意另一流形结构 T 若满足浸入条件便与已有结构 S 同结构；目录整树键 A 正是 ∀T : ManifoldOn ↥A，Immersion … → SameStructure S T，包含量词、条件和结论。 |  |
| b4 | and in this manifold structure, A is a Lie group, | D | 已定位 | 模型 | D 为 IsLieGroupStructure S，直接表示在固定的流形结构 S 下 A 成为李群结构，对应原文“in this manifold structure, A is a Lie group”。 |  |
| b5 | and hence (A,i) is a Lie subgroup of G. | parameter.3 + parameter.5 + D | 部分定位 | 模型 | A 是 G 的子群由 parameter.3 承载，包含映射的浸入条件由 parameter.5 承载，A 的李群结构由 D 承载；但目录中没有单独表达 (A,i) 是 G 的李子群的谓词或聚合结论。 | 缺少“ (A,i) 是 G 的 Lie subgroup ”的显式聚合断言或对应谓词位置。 |

## [B / p07　可定向性的三种刻画](B/p07/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let M be a differentiable manifold of dimension n. | parameter.0 | 部分定位 | 模型 | 原文首次声明 M 为微分流形，对应参数声明 M : SmoothManifold；维度 n 在目录中没有独立表达。 | 尚缺 M 的维数 n 的定位 |
| b2 | the following are equivalent: (a) M is orientable. | A | 已定位 | 模型 | 原文 (a) M is orientable 直接对应 A 的 Orientable M；等价引导语无独立数学位置。 |  |
| b3 + b4 + b5 + b6 | (b) There is a collection \phi = {(V,\psi)} of coordinate systems on M such that M= \bigcup_{(V,psi)\in \phi} and det(\partial x_i/\partial y_j)&gt;0 on U \cap V whenever (U,x_1,...,x_n) and (V,y_1,...,y_n) belong to \phi. | B | 部分定位 | 模型 | b3 的坐标系统集合 φ、b4 的 M 等于并集、b5 的正 Jacobian 行列式条件与 b6 的 (U,x)、(V,y) 成员限定共同描述正图册，只能对应聚合位置 B 的 PositiveAtlas M。 | PositiveAtlas 内部未展开，φ 的成员结构、覆盖等式、行列式正性条件及 U、V 的成员关系无法逐项定位 |
| b7 | (c) There is a nowhere-vanishing n-form on M. | C | 已定位 | 模型 | 原文存在无处消失的 n-形式，对应 C 的存在量词 w : Form M M.dim 及其后代 D 的全称 x : M.carrier 和 E 的 w x ≠ 0；C 是包含必要绑定的最小完整子树。 |  |

## [B / p08　单位球上微分形式的链同伦](B/p08/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let U be the open unit ball in Euclidean space \mathbb{R}^n | parameter.0 | 部分定位 | 模型 | 原文 ℝⁿ 的维数 n 对应目录中的参数声明 n : ℕ；目录没有把 U 作为独立对象声明，BallForm n k 只隐含球上的形式空间背景。 | U 本身及其“开单位球”条件没有独立的形式位置可定位。 |
| b2 + b3 | and let E^k(U), as usual, be the space of differential k-forms on U. for each k \geq 1 there is a linear transformation h_k: E^k(U) -&gt; E^(k-1)(U) | ^A + ^B | 部分定位 | 模型 | b2 的 E^k(U) 只能对应 ^A 绑定类型中出现的 BallForm n k 与 BallForm n (k+1)；b3 的线性变换 h_k : E^k(U) → E^(k-1)(U) 对应 ^A 中 h 的类型 (k : ℕ) → BallForm n (k+1) →ₗ[ℝ] BallForm n k，整体索引平移一位；原文“每个 k ≥ 1”对应 ^B 的 ∀ k : ℕ，其中形式 k 对应原文 k+1。 | 目录未给出 E^k(U)（或 BallForm）与 U 的独立声明或定义展开，故 b2 的名称定义内部不能单独定位；映射 h 及其全称量词部分已定位。 |
| b4 | such that h_(k+1)\circ d+d\circ h_k=id. | C | 已定位 | 模型 | C 中 h (k + 1) ∘ₗ ballD n (k + 1) + ballD n k ∘ₗ h k = LinearMap.id 对应原文 h_(k+1)∘d+d∘h_k=id，ballD 承载微分 d，k 由 ^A/^B 的索引约定绑定且同样平移一位。 |  |

## [B / p09　Clifford 电路的强模拟](B/p09/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Any Clifford operations, applied to the input state \|0⟩^⊗n followed by the Z measurements, can be simulated efficiently in the strong sense. | A | 已定位 | 模型 | 原文“Any Clifford operations… can be simulated efficiently in the strong sense”是整条命题的总述：A 包含表示模拟器及复杂度常数的存在量词，并通过 B 的全称量词覆盖任意 Clifford 线路，再由 C 及 D、E、F、G 表达强模拟、运行时间界与测量输出概率。 |  |

## [B / p10　交换局部环上的有限生成平坦模](B/p10/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let R be a commutative local ring, | parameter.0 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文声明 R 为交换局部环：parameter.0 给出 R 的类型，实例 parameter.2 为 CommRing R，parameter.3 为 IsLocalRing R。 |  |
| b2 | and let M be a finite flat module over R. | parameter.1 + parameter.4 + parameter.5 + parameter.6 + parameter.7 | 已定位 | 模型 | 原文首次声明 M 为 R 上的有限平坦模：parameter.1 给出 M 的类型，parameter.4 和 parameter.5 给出其加法交换群与 R-模结构，parameter.6 与 parameter.7 分别对应 finite 和 flat；R 已在 b1 首次声明，不重复列入。 |  |
| b3 | M free. | A | 已定位 | 程序 | 简单主谓短句，M 的同名绑定唯一且为末参数，free 在谓词名中完整出现 |  |
| b4 | In fact, if x_1,...,x_n\in M are elements of M whose residue classes are a basis of M/mM over R/m, | ^B + C | 已定位 | 模型 | 原文引入 x_1,...,x_n∈M，对应 ^B 中 n : ℕ 与 x : Fin n → M；其剩余类构成 M/mM 在 R/m 上的基，对应 C 中存在基 b 且由 D、E 表达 b i = 1 ⊗ₜ[R] x i，即 x i 的剩余类给出该基。 |  |
| b5 | then x_1,...,x_n form a basis of M over R. | F | 已定位 | 模型 | 原文结论 x_1,...,x_n 构成 M 在 R 上的基，对应 F 中存在 Module.Basis (Fin n) R M 的基 b，并由子项 G、H 表达每个 b i = x i；n 与 x 的绑定由前文同一局部量词的 ^B 提供。 |  |

## [B / p11　一般环上平坦性的 Tor 刻画](B/p11/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | The following three conditions are equivalent concerning a module M. | parameter.1 + parameter.3 + parameter.4 | 已定位 | 模型 | 原文“concerning a module M”首次引入对象 M 及其模结构；parameter.1 声明 M 的类型，parameter.3 和 parameter.4 分别给出加法交换群与模结构。三种条件的等价关系由后续各块分别陈述，此处不提前占用其位置。 |  |
| b2 | (i) M is flat. | A | 已定位 | 模型 | 原文“M is flat”直接对应 GeneralRing.Flat R M。 |  |
| b3 | (ii) Tor_1(M,N) = 0 for all N. | B | 已定位 | 模型 | 原文“Tor_1(M,N) = 0 for all N”对应封装该条件的 GeneralRing.TorOneVanishes R M。 |  |
| b4 | (iii) Tor_i(M,N) = 0 for all i\geq1 and all N, in other words, M has Tor-dimension 0. | C | 已定位 | 模型 | 原文“Tor_i(M,N) = 0 for all i≥1 and all N”及其同义说明“Tor-dimension 0”对应 GeneralRing.AllPositiveTorVanish R M。 |  |

## [B / p12　半单模上的密度定理及双中心化子的满射性](B/p12/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let E be a semisimple over R, | parameter.0 + parameter.1 + parameter.4 + parameter.5 | 已定位 | 模型 | 原文首次明写 R 与 E，并称 E 在 R 上半单：parameter.0、parameter.1 分别是 R、E 的类型声明，parameter.4 承载 over R 的模结构，parameter.5 是 IsSemisimpleModule R E 性质。 |  |
| b2 + b3 + b4 | and let R'=End_R(E). Let f\in End_{R'}(E). Let x_1,...,x_n\in E. | ^A | 已定位 | 模型 | R'=End_R(E) 在展开后的 f 绑定类型中表现为内层 Module.End R E；f∈End_{R'}(E) 给出外层 Module.End (Module.End R E) E；x_1,...,x_n∈E 给出 n:ℕ 与 x:Fin n→E。三者合计正好覆盖 ^A 的绑定头及类型。 |  |
| b5 | there exists an element \alpha\in R | ^B | 已定位 | 模型 | there exists an element α∈R 只引入存在量词绑定 α:R，对应量词头 ^B；存在体的索引等式由 b6 继续定位。 |  |
| b6 | such that \alpha x_i=f(x_i) for i=1,...,n. | C | 已定位 | 模型 | such that α x_i=f(x_i) for i=1,...,n 同时给出索引量词 ∀i:Fin n 与方程 α•x i=f(x i)，其最小完整子树是 C（包含 D）。 |  |
| b7 | If F is finitelly generated over R', | 空 | 未判定 | 模型 | 原文称对象 F 在 R' 上有限生成，但 F 未在材料中声明；目录中的 F 是满射陈述，而有限生成条件 E 明确只针对 E。只有猜作 F 为 E 的笔误才能对应，不能据此判定。 | 缺少对象 F 的声明或原文对 E 的明确指称，无法把该有限生成条件可靠定位到目录中的条件 E。 |
| b8 | then the natural map R\to End_{R'}(E) is surjective. | F | 已定位 | 模型 | then the natural map R→End_{R'}(E) is surjective 对应自然映射 Module.toModuleEnd (Module.End R E) E 的满射性，正是目录中的 F。 |  |

## [B / p13　半单环的同型分量分解](B/p13/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let R be semisimple. | parameter.0 + parameter.1 + parameter.2 | 已定位 | 模型 | R 在此首次显式出现；“R be semisimple”对应类型声明 R、环实例 Ring R 以及半单条件 IsSemisimpleRing R。 |  |
| b2 | there is only a finite number of non-isomorphic simple left ideals, say L_1,...,L_s. | ^A + B + D + G | 已定位 | 模型 | ^A 引入有限索引 s 和 L_1,…,L_s；B 表示每个 L_i 是简单左理想；D 表示不同 i 的 L_i 互不同构；G 表示任一简单左理想都同构于某个 L_i，从而给出“只有有限个非同构类”。K 的 R_i 定义由 b3 单独处理。 |  |
| b3 | If R_i=\sum_{L\sim L_i}L is the sum of all simple left ideals isomorphic to L_i, | ^K | 已定位 | 模型 | R_i 被定义为所有与 L_i 同构的简单左理想之和，对应 let 定义值 isotypicComponent R R ↥(L i)；^K 只取其 let 头、绑定和定义值。 |  |
| b4 | then R_i is a two-sided ideal, | M | 已定位 | 模型 | “R_i is a two-sided ideal”对应 M 中对每个 i 的 (I i).IsTwoSided；R_i 即 I i。 |  |
| b5 | which is also a ring (the operations being those induced by R), | 空 | 未判定 | 未决 | 模型的部分候选 P 与另一行明确定位的范围重叠，涉及 P。未采用该候选。 | SimpleComponent 的定义未展开，无法逐项确认“运算是 R 所诱导的”这一内部环结构。 |
| b6 | and R is ring isomorphic to the direct product R=\prod_{i=1}^s R_i. | AC | 已定位 | 模型 | “R is ring isomorphic to the direct product”对应 AC 中存在的映射 Φ : R ≃ ((i : Fin s) → ↥(I i))，并由 AD、AF 分别给出乘法保持和单位保持。 |  |
| b7 | Each R_i is a simple ring. | O | 已定位 | 模型 | “Each R_i is a simple ring”对应 O 中对每个 i 的 SimpleComponent (I i)。 |  |
| b8 | If e_i is its unit element, | ^L + Q + S | 已定位 | 模型 | e_i 首次在此出现，^L 引入 e : Fin s → R；Q 给出 e i ∈ I i；S 对 x ∈ I i 给出 e i * x = x 且 x * e i = x，正是 e_i 在 R_i 上作为单位元的条件。 |  |
| b9 | then 1=e_1+...+e_s, | W | 已定位 | 模型 | “1=e_1+...+e_s”对应 W 中的 ∑ i, e i = 1。 |  |
| b10 | and R_i=Re_i. | X | 已定位 | 模型 | “R_i=Re_i”对应 X 中对每个 i 的 ↑(I i) = Set.range (fun r =&gt; r * e i)，即 I_i 等于 R e_i。 |  |
| b11 + b12 | We have e_i e_j=0 if i\neq j. | Z | 已定位 | 模型 | b11 给出方程 e_i e_j=0 作为后件，b12 给出条件 i≠j；合看正好对应 Z 的 ∀ i j, i ≠ j → e i * e j = 0。 |  |

## [B / p14　Riemann 可积的 Lebesgue 判别准则](B/p14/report.md)　original

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | A bounded function f: [a,b]\to \mathbb{R} is Riemann integrable | A + parameter.0 + parameter.1 + parameter.2 + parameter.3 | 已定位 | 模型 | 原文首次给出函数 f: [a,b] → ℝ，对应 parameter.2、parameter.0、parameter.1；“bounded”对应 parameter.3 的界条件；“Riemann integrable”对应结论 A（RiemannIntegrableOn f a b）。 |  |
| b2 | if and only if its set of discountinuities has Lebesgue measure zero. | B | 已定位 | 模型 | “its set of discontinuities has Lebesgue measure zero”对应 B：在 Icc a b 上不连续的点集测度 volume 为 0；其中 f、a、b 是承接前块的引用。 |  |

## [B / p15　Hilbert 空间紧算子的序列刻画](B/p15/report.md)　expanded

| 块 | 原文 | 位置 | 判定 | 来源 | 依据 | 未判定部分 |
|---|---|---|---|---|---|---|
| b1 | Let H be a Hilbert space | parameter.1 + parameter.3 + parameter.4 + parameter.5 | 已定位 | 模型 | 原文“Let H be a Hilbert space”首次引入 H；parameter.1 给出 H 的类型，parameter.3、parameter.4、parameter.5 分别给出范数加法群、内积空间和完备性，对应 Hilbert 空间的结构。 |  |
| b2 | and T\in B(H). | parameter.6 | 已定位 | 模型 | 原文“T∈B(H)”首次引入算子 T；parameter.6 的 T : H →L[𝕜] H 正对应 H 上有界线性算子。 |  |
| b3 | T is compact | A | 已定位 | 模型 | 原文“T is compact”对应目录 A 的 IsCompactOperator ⇑T。 |  |
| b4 | if and only if for every weakly convergent sequence x_n\to x, one has the strong convergence Tx_n\to Tx. | B | 已定位 | 模型 | 原文从“for every weakly convergent sequence x_n→x”到“Tx_n→Tx”同时给出序列与极限的量词、弱收敛条件及强收敛结论，完整对应 B 的整棵子树；B 内 C、D 承载由线性泛函刻画的弱收敛，E 承载强收敛。 |  |
