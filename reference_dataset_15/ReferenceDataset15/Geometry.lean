import Mathlib

noncomputable section
open Set Filter
open scoped Manifold ContDiff Topology BigOperators
namespace ReferenceDataset15

abbrev Euclidean (n : ℕ) := EuclideanSpace ℝ (Fin n)
abbrev model (n : ℕ) := 𝓘(ℝ, Euclidean n)

/-- A finite-dimensional, Hausdorff, second countable smooth real manifold,
without boundary. A bundled carrier permits quantification over manifolds. -/
structure SmoothManifold where
  dim : ℕ
  carrier : Type
  topology : TopologicalSpace carrier
  charted : @ChartedSpace (Euclidean dim) inferInstance carrier topology
  smooth : letI := topology; letI := charted; IsManifold (model dim) ∞ carrier
  hausdorff : @T2Space carrier topology
  secondCountable : @SecondCountableTopology carrier topology

instance : CoeSort SmoothManifold Type := ⟨SmoothManifold.carrier⟩
attribute [instance] SmoothManifold.topology SmoothManifold.charted
attribute [instance] SmoothManifold.smooth SmoothManifold.hausdorff
attribute [instance] SmoothManifold.secondCountable

abbrev Tangent (M : SmoothManifold) (x : M) := TangentSpace (model M.dim) x
abbrev Field (M : SmoothManifold) := ∀ x : M, Tangent M x
def SmoothMap (M N : SmoothManifold) (f : M → N) : Prop :=
  ContMDiff (model M.dim) (model N.dim) ∞ f
def SmoothFieldOn (M : SmoothManifold) (X : Field M) (U : Set M) : Prop :=
  ContMDiffOn (model M.dim) (model M.dim).tangent ∞
    (fun x => (X x : TangentBundle (model M.dim) M)) U
def SmoothField (M : SmoothManifold) (X : Field M) : Prop :=
  ContMDiff (model M.dim) (model M.dim).tangent ∞
    (fun x => (X x : TangentBundle (model M.dim) M))
def SmoothScalarOn (M : SmoothManifold) (f : M → ℝ) (U : Set M) : Prop :=
  ContMDiffOn (model M.dim) 𝓘(ℝ, ℝ) ∞ f U

/-- All compatible smooth charts, not merely the chosen generating atlas. -/
structure SmoothChart (M : SmoothManifold) where
  chart : OpenPartialHomeomorph M (Euclidean M.dim)
  smooth_to : ContMDiffOn (model M.dim) (model M.dim) ∞ chart chart.source
  smooth_inv : ContMDiffOn (model M.dim) (model M.dim) ∞ chart.symm chart.target

/-- Tangent coordinates in a chart. -/
def chartVector (M : SmoothManifold) (c : SmoothChart M) (x : M)
    (v : Tangent M x) : Euclidean M.dim :=
  tangentSpaceCastModel (model M.dim) (c.chart x)
    (mfderiv (model M.dim) (model M.dim) c.chart x v)

def coordVector (M : SmoothManifold) (c : SmoothChart M) (x : M)
    (v : Euclidean M.dim) : Tangent M x :=
  (mfderiv (model M.dim) (model M.dim) c.chart x).inverse
    ((tangentSpaceCastModel (model M.dim) (c.chart x)).symm v)

def Immersion (M N : SmoothManifold) (f : M → N) : Prop :=
  SmoothMap M N f ∧ ∀ x, Function.Injective (mfderiv (model M.dim) (model N.dim) f x)

def Diffeomorphism (M N : SmoothManifold) (e : M ≃ N) : Prop :=
  SmoothMap M N e ∧ SmoothMap N M e.symm

def Related (M N : SmoothManifold) (f : M → N) (X : Field M) (Y : Field N) : Prop :=
  ∀ x, mfderiv (model M.dim) (model N.dim) f x (X x) = Y (f x)

/-- p02: naturality of the bracket under related vector fields. -/
theorem p02_lie_bracket_related (M N : SmoothManifold) (φ : M → N)
    (hφ : SmoothMap M N φ) (X X₁ : Field M) (Y Y₁ : Field N)
    (hX : SmoothField M X) (hX₁ : SmoothField M X₁)
    (hY : SmoothField N Y) (hY₁ : SmoothField N Y₁)
    (hXY : Related M N φ X Y) (hXY₁ : Related M N φ X₁ Y₁) :
    Related M N φ (VectorField.mlieBracket (model M.dim) X X₁)
      (VectorField.mlieBracket (model N.dim) Y Y₁) := by
  sorry

/-- Scalar functions on an open set are represented by arbitrary total extensions;
all smoothness and derivative assertions are restricted to that open set. -/
def ActsSmoothlyOnFunctions (M : SmoothManifold) (X : Field M) : Prop :=
  ∀ U : Set M, IsOpen U → ∀ f : M → ℝ, SmoothScalarOn M f U →
    SmoothScalarOn M
      (fun x => tangentSpaceCastModel 𝓘(ℝ, ℝ) (f x)
        (mfderivWithin (model M.dim) 𝓘(ℝ, ℝ) f U x (X x))) U

/-- p03: (a) ↔ (b), together with (b) ↔ (c); the chart quantifier is universal. -/
theorem p03_smooth_vector_field_criteria (M : SmoothManifold) (X : Field M) :
    let coefficientsSmooth := ∀ c : SmoothChart M, ∀ i : Fin M.dim,
      SmoothScalarOn M (fun x => chartVector M c x (X x) i) c.chart.source
    (SmoothField M X ↔ coefficientsSmooth) ∧
      (coefficientsSmooth ↔ ActsSmoothlyOnFunctions M X) := by
  sorry

/-- Constant-rank smooth distributions, defined by local smooth frames. -/
structure Distribution (M : SmoothManifold) (c : ℕ) where
  space : ∀ x : M, Submodule ℝ (Tangent M x)
  rank : ∀ x, Module.finrank ℝ (space x) = c
  localFrame : ∀ x : M, ∃ U : Set M, IsOpen U ∧ x ∈ U ∧
    ∃ V : Fin c → Field M,
      (∀ i, SmoothFieldOn M (V i) U) ∧
      ∀ y ∈ U, LinearIndependent ℝ (fun i => V i y) ∧
        Submodule.span ℝ (Set.range (fun i => V i y)) = space y

def Involutive (M : SmoothManifold) {c : ℕ} (D : Distribution M c) : Prop :=
  ∀ U : Set M, IsOpen U → ∀ X Y : Field M,
    SmoothFieldOn M X U → SmoothFieldOn M Y U →
    (∀ x ∈ U, X x ∈ D.space x) → (∀ x ∈ U, Y x ∈ D.space x) →
    ∀ x ∈ U, VectorField.mlieBracket (model M.dim) X Y x ∈ D.space x

def IntegralManifold (M : SmoothManifold) {c : ℕ} (D : Distribution M c)
    (N : SmoothManifold) (ι : N → M) : Prop :=
  N.dim = c ∧ Function.Injective ι ∧ Immersion N M ι ∧
    ∀ x, LinearMap.range (mfderiv (model N.dim) (model M.dim) ι x).toLinearMap =
      D.space (ι x)

def Slice (M : SmoothManifold) (c : ℕ) (chart : SmoothChart M)
    (a : Euclidean M.dim) : Set M :=
  {x | x ∈ chart.chart.source ∧ ∀ i : Fin M.dim, c ≤ i.val → chart.chart x i = a i}

/-- p01: existence through the chosen point, cubic coordinates, all nonempty
slices, and containment of every connected integral manifold in one slice. -/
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

/-- A manifold structure on a specified set, represented by a manifold together
with a bijection to that set. Equality of structures means diffeomorphism by
the identity on the specified set, not equality of generating atlases. -/
structure ManifoldOn (A : Type) where
  manifold : SmoothManifold
  identify : manifold ≃ A

def SameStructure {A : Type} (S T : ManifoldOn A) : Prop :=
  Diffeomorphism S.manifold T.manifold (S.identify.trans T.identify.symm)

def subsetInclusion (M : SmoothManifold) (P : Set M) (S : ManifoldOn P) : S.manifold → M :=
  fun x => (S.identify x).val

/-- p04: the underlying set is exactly the fiber. The uniqueness quantifier
ranges over every candidate dimension and every topology making inclusion
an immersion; embeddedness is a conclusion. -/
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

/-- Smoothness of group multiplication and inversion for a transported group
structure. These are precisely the Lie group axioms in this finite-dimensional setting. -/
def IsLieGroupStructure {A : Type} [Group A] (S : ManifoldOn A) : Prop :=
  ContMDiff ((model S.manifold.dim).prod (model S.manifold.dim))
      (model S.manifold.dim) ∞
      (fun p : S.manifold × S.manifold =>
        S.identify.symm (S.identify p.1 * S.identify p.2)) ∧
    ContMDiff (model S.manifold.dim) (model S.manifold.dim) ∞
      (fun x : S.manifold => S.identify.symm ((S.identify x)⁻¹))

/-- p06: the subgroup topology is NOT required to be the subspace topology.
The inclusion is an injective immersion because `identify` is a bijection. -/
theorem p06_unique_lie_subgroup (G : SmoothManifold) [Group G]
    [LieGroup (model G.dim) ∞ G] (A : Subgroup G) (S : ManifoldOn A)
    (hS : Immersion S.manifold G (subsetInclusion G (A : Set G) S)) :
    (∀ T : ManifoldOn A,
      Immersion T.manifold G (subsetInclusion G (A : Set G) T) → SameStructure S T) ∧
    IsLieGroupStructure S := by
  sorry

end ReferenceDataset15
