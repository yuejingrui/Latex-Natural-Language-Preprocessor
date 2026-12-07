# 高级数学命题与 Lean 形式化：15 条参考数据

版本：2026-12-07。全部陈述通过 Lean 4.36.0 / Mathlib v4.36.0 类型检查；证明仍为显式 `sorry`。

每条代码依赖对应 Lean 文件中已展开的数学定义。请使用项目总入口或完整源文件，不能仅凭一个定理片段在空环境编译。

约定和校正见 [审校约定](审校约定.md)，可复现步骤见 [README](README.md)。

## p01 — Frobenius 定理及局部积分叶的唯一性

Let \mathcal{D} be a c-dimensional, involutive, C^\infty distribution on M^d. Let m \in M. Then there exists an integral manifold of \mathcal{D} passing through m. Indeed, there exists a cubic coordinate system (U,\varphi) which is centered at m, with coordinate functions x1 , ••• , xd such that the slices x_i = constant for all i \in {c + 1, ... , d} are integral manifolds of \mathcal{D}; and if (N,\varphi) is a connected integral manifold of \mathcal{D} such that \varphi(N) \subset U, then \varphi(N) lies in one of these slices.

源文件：[ReferenceDataset15/Geometry.lean](ReferenceDataset15/Geometry.lean)；声明：`ReferenceDataset15.p01_frobenius`。

```lean
theorem p01_frobenius (M : SmoothManifold) (c : ℕ) (D : Distribution M c)
    (hD : Involutive M D) (m : M) :
    (∃ (N : SmoothManifold) (ι : N → M), IntegralManifold M D N ι ∧ m ∈ Set.range ι) ∧
    ∃ chart : SmoothChart M, m ∈ chart.chart.source ∧ chart.chart m = 0 ∧
      (∃ r : ℝ, 0 < r ∧ chart.chart.target = {y | ∀ i, |y i| < r}) ∧
      (∀ a ∈ chart.chart.target, ∃ (N : SmoothManifold) (ι : N → M),
        IntegralManifold M D N ι ∧ Set.range ι = Slice M c chart a) ∧
      (∀ (N : SmoothManifold) (ι : N → M), ConnectedSpace N →
        IntegralManifold M D N ι → Set.range ι ⊆ chart.chart.source →
        ∃ a ∈ chart.chart.target, Set.range ι ⊆ Slice M c chart a) := by
  sorry
```

语义核对：

- Distribution 用逐点切子空间、常秩与局部光滑标架定义；Involutive 对任意开集上的局部光滑向量场量化。
- 完整保留：经过指定点的积分流形；以该点为中心的立方坐标；每个非空切片为积分流形；任意连通积分流形的像落在单个切片。
- 原文两处 φ 分别是坐标图和积分流形的浸入，Lean 分开命名。指标 Fin d 从 0 起，i.val ≥ c 对应原文 c+1,…,d。
- 积分流形按浸入子流形约定编码为单射浸入，未要求其拓扑为环境的子空间拓扑。

## p02 — 相关向量场的 Lie 括号仍然相关

Let \varphi: M\toN be C^\infty. Let X and X1 be smooth vector fields on M, and let Y and Y1 be smooth vector fields on N. If X is \varphi-related to Y, and if X1 is \varphi-related to Y1, then [X,X1] is \varphi-related to [Y,Y1].

源文件：[ReferenceDataset15/Geometry.lean](ReferenceDataset15/Geometry.lean)；声明：`ReferenceDataset15.p02_lie_bracket_related`。

```lean
theorem p02_lie_bracket_related (M N : SmoothManifold) (φ : M → N)
    (hφ : SmoothMap M N φ) (X X₁ : Field M) (Y Y₁ : Field N)
    (hX : SmoothField M X) (hX₁ : SmoothField M X₁)
    (hY : SmoothField N Y) (hY₁ : SmoothField N Y₁)
    (hXY : Related M N φ X Y) (hXY₁ : Related M N φ X₁ Y₁) :
    Related M N φ (VectorField.mlieBracket (model M.dim) X X₁)
      (VectorField.mlieBracket (model N.dim) Y Y₁) := by
  sorry
```

语义核对：

- Related 明确展开为 dφ_x(X_x)=Y_(φ(x))，两个向量场对均为假设。
- 使用 Mathlib 的真实流形微分 mfderiv 与 VectorField.mlieBracket，不把相关性或 Lie 括号当作未知符号。

## p03 — 光滑向量场的三种刻画

Let X be a vector field on M. Then the following are equivalent: (a) X is C^\infty (b) If (U, x1, ..., X_d) is a coordinate system on M, and if {a_i} is the collection of functions on U defined by X|U=\sum_{i=1}^{d} a_i \partial/\partial x_i, then a_i\in C^\infty(U) (c) Whenever V is open in M and f\in C^\infty(V), then X(f)\in C^\infty(V).

源文件：[ReferenceDataset15/Geometry.lean](ReferenceDataset15/Geometry.lean)；声明：`ReferenceDataset15.p03_smooth_vector_field_criteria`。

```lean
theorem p03_smooth_vector_field_criteria (M : SmoothManifold) (X : Field M) :
    let coefficientsSmooth := ∀ c : SmoothChart M, ∀ i : Fin M.dim,
      SmoothScalarOn M (fun x => chartVector M c x (X x) i) c.chart.source
    (SmoothField M X ↔ coefficientsSmooth) ∧
      (coefficientsSmooth ↔ ActsSmoothlyOnFunctions M X) := by
  sorry
```

语义核对：

- 用 (a↔b)∧(b↔c) 编码三者等价。
- 坐标条件量化所有兼容的光滑坐标图，而非只量化指定图册中的图。
- chartVector 是坐标图微分的像，其分量正是坐标标架中的系数。
- 开集 V 上的函数用任意全域延拓表示，所有光滑性和导数条件只在 V 上判断；mfderivWithin 在开集上给出通常微分。

## p04 — 正则水平集的唯一流形结构

Assume that \psi: M^c \to N^d is C^\infty, that n is a point of N, that P = \psi^-1(n) is non-empty, and that d\psi: M_m\to N_{\psi(m)} is surjective for all m\in P. Then P has a unique manifold structure such that (P,i) is a submanifold of M, where i is the inclusion map. Moreover, i: P\to M is actually an imbedding, and the dimension of P is c-d.

源文件：[ReferenceDataset15/Geometry.lean](ReferenceDataset15/Geometry.lean)；声明：`ReferenceDataset15.p04_regular_fiber`。

```lean
theorem p04_regular_fiber (M N : SmoothManifold) (ψ : M → N)
    (hψ : SmoothMap M N ψ) (n : N)
    (hne : (ψ ⁻¹' {n}).Nonempty)
    (hregular : ∀ m, ψ m = n →
      Function.Surjective (mfderiv (model M.dim) (model N.dim) ψ m)) :
    let P := ψ ⁻¹' {n}
    ∃ S : ManifoldOn P,
      Immersion S.manifold M (subsetInclusion M P S) ∧
      Topology.IsEmbedding (subsetInclusion M P S) ∧
      S.manifold.dim = M.dim - N.dim ∧
      ∀ T : ManifoldOn P,
        Immersion T.manifold M (subsetInclusion M P T) → SameStructure S T := by
  sorry
```

语义核对：

- 纤维 P 精确取 ψ⁻¹{n}，保留非空及纤维上逐点微分满射。
- ManifoldOn P 用流形与 P 的双射表示 P 上的结构；SameStructure 要求由 P 上恒等映射诱导的双射为微分同胚。
- 唯一性量化所有维数与所有使包含映射成为浸入的候选结构，而不是仅在预选的拓扑或维数中唯一。
- 嵌入及维数 c-d 均为结论；自然数减法因非空和微分满射而不产生截断歧义。

## p05 — 外微分的存在唯一性

There exists a unique anti-derivation d: E*(M)\to E*(M) of degree +1 such that (1) d^2 = 0 (2) Whenever f\in C^\infty(M) = E^0(M), df is the differential of f.

源文件：[ReferenceDataset15/Forms.lean](ReferenceDataset15/Forms.lean)；声明：`ReferenceDataset15.p05_unique_exterior_differential`。

```lean
theorem p05_unique_exterior_differential (M : SmoothManifold) :
    ∃! D : ∀ k : ℕ, Form M k →ₗ[ℝ] Form M (k + 1), ExteriorDifferential M D := by
  sorry
```

语义核对：

- Form 是切空间上交替多重线性映射的光滑截面；光滑性用局部光滑向量场上的求值明确定义。
- wedge 使用 Mathlib 的 shuffle 归一化外积 domCoprod，随后张量值经实数乘法映到实数。
- D 是所有次数上的一族实线性映射，次数均增加 1；明确写出带 (-1)^p 的分次 Leibniz 法则、D²=0、在 0-形式上等于函数微分。
- ∃! 量化整族 D，未把唯一性弱化为只存在。0-形式通过唯一空元组求值与光滑函数对应。

## p06 — 浸入 Lie 子群结构的唯一性

If an abstract subgroup A of a Lie group G has a manifold structure (that is, a second countable locally Euclidean topology together with a differentiable structure) which makes (A,i) into a submanifold of G, where i is the inclusion map, then it has a unique such manifold structure, and in this manifold structure, A is a Lie group, and hence (A,i) is a Lie subgroup of G.

源文件：[ReferenceDataset15/Geometry.lean](ReferenceDataset15/Geometry.lean)；声明：`ReferenceDataset15.p06_unique_lie_subgroup`。

```lean
theorem p06_unique_lie_subgroup (G : SmoothManifold) [Group G]
    [LieGroup (model G.dim) ∞ G] (A : Subgroup G) (S : ManifoldOn A)
    (hS : Immersion S.manifold G (subsetInclusion G (A : Set G) S)) :
    (∀ T : ManifoldOn A,
      Immersion T.manifold G (subsetInclusion G (A : Set G) T) → SameStructure S T) ∧
    IsLieGroupStructure S := by
  sorry
```

语义核对：

- A 是 G 的抽象子群；候选结构不强制使用 G 的子空间拓扑，因此保留非嵌入 Lie 子群。
- 唯一性采用底集恒等映射为微分同胚的标准数学含义，未要求 Lean 中图册字段逐字相等。
- IsLieGroupStructure 明确写出 A 的既有群运算经 identify 搬运后的乘法、逆映射均光滑；群公理由 A 的子群结构提供。
- 包含映射是群同态是 Subgroup 包含的内建事实，单射由 identify 和子类型包含给出，浸入已在假设中。

## p07 — 可定向性的三种刻画

Let M be a differentiable manifold of dimension n. Then the following are equivalent: (a) M is orientable. (b) There is a collection \phi = {(V,\psi)} of coordinate systems on M such that M= \bigcup_{(V,psi)\in \phi} and det(\partial x_i/\partial y_j)>0 on U \cap V whenever (U,x_1,...,x_n) and (V,y_1,...,y_n) belong to \phi. (c) There is a nowhere-vanishing n-form on M.

源文件：[ReferenceDataset15/Forms.lean](ReferenceDataset15/Forms.lean)；声明：`ReferenceDataset15.p07_orientability_criteria`。

```lean
theorem p07_orientability_criteria (M : SmoothManifold) :
    (Orientable M ↔ PositiveAtlas M) ∧
      (PositiveAtlas M ↔ ∃ w : Form M M.dim, ∀ x : M, w.val x ≠ 0) := by
  sorry
```

语义核对：

- 原文覆盖公式漏写并集中的 V，按坐标图源域的并覆盖 M 补全并明确记录。
- Orientable 用最高次外余切空间中的正射线的相容选择定义，要求局部光滑非零代表；不是直接把结论中的全局形式作为定义。
- 转移映射取 x∘y⁻¹，其真实 Fréchet 微分的行列式在交叠处严格大于 0。
- 最高次形式逐点非零，不只是作为全局截面不等于零。

## p08 — 单位球上微分形式的链同伦

Let U be the open unit ball in Euclidean space \mathbb{R}^n and let E^k(U), as usual, be the space of differential k-forms on U. Then for each k \geq 1 there is a linear transformation h_k: E^k(U) -> E^(k-1)(U) such that h_(k+1)\circ d+d\circ h_k=id.

源文件：[ReferenceDataset15/Forms.lean](ReferenceDataset15/Forms.lean)；声明：`ReferenceDataset15.p08_poincare_homotopy`。

```lean
theorem p08_poincare_homotopy (n : ℕ) :
    ∃ h : ∀ k : ℕ, BallForm n (k + 1) →ₗ[ℝ] BallForm n k,
      ∀ k : ℕ,
        (h (k + 1)).comp (ballD n (k + 1)) + (ballD n k).comp (h k) =
          (LinearMap.id : BallForm n (k + 1) →ₗ[ℝ] BallForm n (k + 1)) := by
  sorry
```

语义核对：

- UnitBall 使用欧氏范数的开单位球。BallForm 的底层函数实际定义在该开球上，域外零延拓仅用于表达域内光滑性与导数。
- ballD 使用 Mathlib 的 extDerivWithin，而非另设未知算子 d。
- 存在量词在次数量词之前，给出一族相容的 h。代码中 h k 代表原文 h_(k+1)，因此只断言正次数上的 h d+d h=id，未错误扩展到 0 次。

## p09 — Clifford 电路的强模拟

Any Clifford operations, applied to the input state |0⟩^⊗n followed by the Z measurements, can be simulated efficiently in the strong sense.

源文件：[ReferenceDataset15/Quantum.lean](ReferenceDataset15/Quantum.lean)；声明：`ReferenceDataset15.p09_clifford_strong_simulation`。

```lean
theorem p09_clifford_strong_simulation :
    ∃ (T : Clifford.Machine) (C k : ℕ),
      ∀ (n : ℕ) (circuit : List (Clifford.Gate n)) (b : Clifford.Bits n),
        ∃ (time : ℕ) (isZero : Bool) (exponent : ℕ),
          time ≤ C * (n + circuit.length + 1) ^ k ∧
          (T.run (Clifford.inputCode circuit b) time).state = none ∧
          Clifford.readsOutput (T.run (Clifford.inputCode circuit b) time)
            (Clifford.outputCode isZero exponent) ∧
          Clifford.probability circuit b =
            if isZero then 0 else ((2 : ℝ) ^ exponent)⁻¹ := by
  sorry
```

语义核对：

- 采用用户确认的 H/S/CNOT 显式电路、全零初态和末端全输出 Z 测量。
- Gate.apply 用精确复振幅给出各门作用；CNOT 显式要求控制与目标线不同；概率为最终振幅的 normSq。
- 一个统一的有限状态二进制图灵机对所有电路工作，统一常数 C,k 给出 C(n+门数+1)^k 的步数界。
- 输入编码长度关于 n 和门数为多项式。输出用 0 或 2^(-e) 的精确表示；对 Clifford 输出概率，这与二进制有理数精确输出在多项式时间内互换。
- 转移函数仅查看有限状态和一个带符号，没有概率计算 oracle 或任意整条纸带函数。

## p10 — 交换局部环上的有限生成平坦模

Let R be a commutative local ring, and let M be a finite flat module over R. Then M free. In fact, if x_1,...,x_n\in M are elements of M whose residue classes are a basis of M/mM over R/m, then x_1,...,x_n form a basis of M over R.

源文件：[ReferenceDataset15/Algebra.lean](ReferenceDataset15/Algebra.lean)；声明：`ReferenceDataset15.p10_finite_flat_local`。

```lean
theorem p10_finite_flat_local (R M : Type*) [CommRing R] [IsLocalRing R]
    [AddCommGroup M] [Module R M] [Module.Finite R M] [Module.Flat R M] :
    Module.Free R M ∧
      ∀ (n : ℕ) (x : Fin n → M),
        (∃ b : Module.Basis (Fin n) (IsLocalRing.ResidueField R)
            ((IsLocalRing.ResidueField R) ⊗[R] M),
          ∀ i, b i = (1 : IsLocalRing.ResidueField R) ⊗ₜ[R] x i) →
        ∃ b : Module.Basis (Fin n) R M, ∀ i, b i = x i := by
  sorry
```

语义核对：

- 保留 finite=有限生成，不加强为有限表示。
- 保留自由性与指定 x_i 的基提升两项结论。
- 使用典范同构 k⊗_R M≅M/mM 表示剩余空间，k=R/m；1⊗x_i 就是剩余类。
- 不存在把线性无关误当作基的情况：前提和结论均使用 Module.Basis。

## p11 — 一般环上平坦性的 Tor 刻画

The following three conditions are equivalent concerning a module M. (i) M is flat. (ii) Tor_1(M,N) = 0 for all N. (iii) Tor_i(M,N) = 0 for all i\geq1 and all N, in other words, M has Tor-dimension 0.

源文件：[ReferenceDataset15/Tor.lean](ReferenceDataset15/Tor.lean)；声明：`ReferenceDataset15.p11_flat_iff_Tor_vanishes`。

```lean
theorem p11_flat_iff_Tor_vanishes (R M : Type u) [Ring R]
    [AddCommGroup M] [Module R M] :
    (GeneralRing.Flat R M ↔ GeneralRing.TorOneVanishes R M) ∧
      (GeneralRing.TorOneVanishes R M ↔ GeneralRing.AllPositiveTorVanish R M) := by
  sorry
```

语义核对：

- 按用户确认保留非交换有单位环；M 为左模，N 通过 R 的反环成为右模。
- 自定义 Tensor 由自由阿贝尔群按双可加性及 (nr,m)=(n,rm) 关系取商，未调用仅限交换标量的 Mathlib TensorProduct。
- Flat 定义为与 M 张量保持所有右模单射。Tor 由 M 的自由消解张量后取同调：核模去像。
- PositiveTor i 是 Tor_(i+1)，Subsingleton 表示零同调群；所有 N 和所有正次数均显式量化。
- freeResolution_exists 和 tensorMap 的良定义证明尚未完成；选择的消解数据有自由性、增广满射及逐项正合的完整约束。

## p12 — 半单模上的密度定理及双中心化子的满射性

Let E be a semisimple over R, and let R'=End_R(E). Let f\in End_{R'}(E). Let x_1,...,x_n\in E. Then there exists an element \alpha\in R such that \alpha x_i=f(x_i) for i=1,...,n. If F is finitelly generated over R', then the natural map R\to End_{R'}(E) is surjective.

源文件：[ReferenceDataset15/Algebra.lean](ReferenceDataset15/Algebra.lean)；声明：`ReferenceDataset15.p12_semisimple_density`。

```lean
theorem p12_semisimple_density (R E : Type*) [Ring R]
    [AddCommGroup E] [Module R E] [IsSemisimpleModule R E] :
    (∀ (f : Module.End (Module.End R E) E) (n : ℕ) (x : Fin n → E),
      ∃ α : R, ∀ i, α • x i = f (x i)) ∧
    (Module.Finite (Module.End R E) E →
      Function.Surjective (Module.toModuleEnd (Module.End R E) (S := R) E)) := by
  sorry
```

语义核对：

- 原文 E be a semisimple over R 按确认解释为半单左 R 模，末句 F 按确认校正为 E。
- End_R(E) 在 E 上通过求值作用，第二重 End 正是相对于此作用的模自同态。
- 任意有限元组中所有 x_i 共用同一个 α；有限生成条件位于第二条结论的蕴含前件中，不错误限制第一条。
- 自然映射使用 Mathlib 的 Module.toModuleEnd，保留其满射结论。

## p13 — 半单环的同型分量分解

Let R be semisimple. Then there is only a finite number of non-isomorphic simple left ideals, say L_1,...,L_s. If R_i=\sum_{L\sim L_i}L is the sum of all simple left ideals isomorphic to L_i, then R_i is a two-sided ideal, which is also a ring (the operations being those induced by R), and R is ring isomorphic to the direct product R=\prod_{i=1}^s R_i. Each R_i is a simple ring. If e_i is its unit element, then 1=e_1+...+e_s, and R_i=Re_i. We have e_i e_j=0 if i\neq j.

源文件：[ReferenceDataset15/Algebra.lean](ReferenceDataset15/Algebra.lean)；声明：`ReferenceDataset15.p13_semisimple_ring_decomposition`。

```lean
theorem p13_semisimple_ring_decomposition (R : Type*) [Ring R] [IsSemisimpleRing R] :
    ∃ (s : ℕ) (L : Fin s → Ideal R),
      (∀ i, IsSimpleModule R (L i)) ∧
      (∀ i j, Nonempty (L i ≃ₗ[R] L j) → i = j) ∧
      (∀ J : Ideal R, IsSimpleModule R J → ∃ i, Nonempty (J ≃ₗ[R] L i)) ∧
      (let I : Fin s → Ideal R := fun i => isotypicComponent R R (L i)
       ∃ e : Fin s → R,
         (∀ i, (I i).IsTwoSided) ∧
         (∀ i, SimpleComponent (I i)) ∧
         (∀ i, e i ∈ I i) ∧
         (∀ i, ∀ x ∈ I i, e i * x = x ∧ x * e i = x) ∧
         (∑ i, e i) = 1 ∧
         (∀ i, (I i : Set R) = Set.range (fun r : R => r * e i)) ∧
         (∀ i j, i ≠ j → e i * e j = 0) ∧
         ∃ Φ : R ≃+ (∀ i, I i),
           (∀ a b i, ((Φ (a * b) i : I i) : R) =
             ((Φ a i : I i) : R) * ((Φ b i : I i) : R)) ∧
           (∀ i, ((Φ 1 i : I i) : R) = e i)) := by
  sorry
```

语义核对：

- 给出有限个两两不同构的单左理想，并要求所有单左理想均与其中之一同构。
- 分量严格定义为 isotypicComponent；同构于单模的子模自动是单模，因此与原文的和相同。
- 保留双边性、每个分量非零且简单、各自单位、单位之和为 1、R_i=R e_i 和不同单位的乘积为 0。
- 环同构用加法等价加上逐坐标乘法、单位保持显式编码，避免错误要求分量的单位等于环境环的 1。
- SimpleComponent 检查分量内部的所有双边理想，而非只检查左理想。

## p14 — Riemann 可积的 Lebesgue 判别准则

A bounded function f: [a,b]\to \mathbb{R} is Riemann integrable if and only if its set of discountinuities has Lebesgue measure zero.

源文件：[ReferenceDataset15/Analysis.lean](ReferenceDataset15/Analysis.lean)；声明：`ReferenceDataset15.p14_lebesgue_criterion`。

```lean
theorem p14_lebesgue_criterion (a b : ℝ) (f : ℝ → ℝ)
    (bounded : ∃ C : ℝ, ∀ x ∈ Icc a b, |f x| ≤ C) :
    RiemannIntegrableOn f a b ↔
      MeasureTheory.volume {x | x ∈ Icc a b ∧ ¬ ContinuousWithinAt f (Icc a b) x} = 0 := by
  sorry
```

语义核对：

- RiemannIntegrableOn 由带标记分割的 ε-δ Riemann 和极限定义，没有把 Lebesgue 可积替代 Riemann 可积。
- 有界性仅要求在 [a,b] 上；不连续点使用相对 [a,b] 的连续性，包含端点处理。
- 未增添 a<b 假设；a=b 及空区间约定也被定义涵盖。
- 真实 Lebesgue 测度 volume 作用于不连续点集，零测度条件和可积性双向等价。

## p15 — Hilbert 空间紧算子的序列刻画

Let H be a Hilbert space and T\in B(H). Then T is compact if and only if for every weakly convergent sequence x_n\to x, one has the strong convergence Tx_n\to Tx.

源文件：[ReferenceDataset15/Analysis.lean](ReferenceDataset15/Analysis.lean)；声明：`ReferenceDataset15.p15_compact_iff_weak_to_strong`。

```lean
theorem p15_compact_iff_weak_to_strong {𝕜 H : Type*} [RCLike 𝕜]
    [NormedAddCommGroup H] [InnerProductSpace 𝕜 H] [CompleteSpace H]
    (T : H →L[𝕜] H) :
    IsCompactOperator T ↔
      ∀ (s : ℕ → H) (x : H), WeaklyConverges (𝕜 := 𝕜) s x →
        Tendsto (fun n => T (s n)) atTop (𝓝 (T x)) := by
  sorry
```

语义核对：

- 同时覆盖实或复 Hilbert 空间，要求完备，不额外要求有限维或可分。
- T 的类型是连续线性算子，紧性采用 Mathlib 的 IsCompactOperator。
- 弱收敛由所有连续线性泛函测试，强收敛使用 Hilbert 空间原范数拓扑。
- 保留当且仅当及对任意序列和弱极限的全称量化。
