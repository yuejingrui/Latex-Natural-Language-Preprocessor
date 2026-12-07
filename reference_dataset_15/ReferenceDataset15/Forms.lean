import ReferenceDataset15.Geometry

noncomputable section
open Set
open scoped Manifold ContDiff Topology TensorProduct
namespace ReferenceDataset15

abbrev RawForm (M : SmoothManifold) (k : ℕ) :=
  ∀ x : M, Tangent M x [⋀^Fin k]→ₗ[ℝ] ℝ

/-- A differential form is smooth when evaluating it on any tuple of local
smooth vector fields gives a smooth scalar function. All ingredients are
concrete Mathlib vector fields, derivatives, and alternating multilinear maps. -/
def SmoothFormOn (M : SmoothManifold) {k : ℕ} (w : RawForm M k) (U : Set M) : Prop :=
  ∀ V : Set M, IsOpen V → V ⊆ U → ∀ X : Fin k → Field M,
    (∀ i, SmoothFieldOn M (X i) V) →
    SmoothScalarOn M (fun x => w x (fun i => X i x)) V

def formSubmodule (M : SmoothManifold) (k : ℕ) : Submodule ℝ (RawForm M k) where
  carrier := {w | SmoothFormOn M w univ}
  zero_mem' := by sorry
  add_mem' := by sorry
  smul_mem' := by sorry

abbrev Form (M : SmoothManifold) (k : ℕ) := ↥(formSubmodule M k)

/-- Standard shuffle-normalized exterior product. -/
def rawWedge (M : SmoothManifold) {p q : ℕ} (α : RawForm M p) (β : RawForm M q) :
    RawForm M (p + q) := fun x =>
  AlternatingMap.domDomCongr finSumFinEquiv
    ((LinearMap.mul' ℝ ℝ).compAlternatingMap ((α x).domCoprod (β x)))

def wedge (M : SmoothManifold) {p q : ℕ} (α : Form M p) (β : Form M q) :
    Form M (p + q) := ⟨rawWedge M α.val β.val, by sorry⟩

def castForm (M : SmoothManifold) {p q : ℕ} (h : p = q) (w : Form M p) : Form M q :=
  h ▸ w

def evalZeroForm (M : SmoothManifold) (w : Form M 0) (x : M) : ℝ :=
  w.val x (fun i => Fin.elim0 i)

/-- This is a fully specified property of a degree-one linear operator on
the graded algebra, not an unspecified predicate standing for the theorem. -/
def ExteriorDifferential (M : SmoothManifold)
    (D : ∀ k : ℕ, Form M k →ₗ[ℝ] Form M (k + 1)) : Prop :=
  (∀ (p q : ℕ) (α : Form M p) (β : Form M q),
    D (p + q) (wedge M α β) =
      castForm M (by omega : (p + 1) + q = (p + q) + 1) (wedge M (D p α) β) +
      (-1 : ℝ) ^ p •
        castForm M (by omega : p + (q + 1) = (p + q) + 1) (wedge M α (D q β))) ∧
  (∀ (k : ℕ) (w : Form M k), D (k + 1) (D k w) = 0) ∧
  (∀ (w : Form M 0) (x : M) (v : Tangent M x),
    (D 0 w).val x (fun _ : Fin 1 => v) =
      tangentSpaceCastModel 𝓘(ℝ, ℝ) (evalZeroForm M w x)
        (mfderiv (model M.dim) 𝓘(ℝ, ℝ) (evalZeroForm M w) x v))

/-- p05: existence AND uniqueness of the entire degree-one family. Form M 0
is precisely C∞(M), via evaluation on the unique empty tuple. -/
theorem p05_unique_exterior_differential (M : SmoothManifold) :
    ∃! D : ∀ k : ℕ, Form M k →ₗ[ℝ] Form M (k + 1), ExteriorDifferential M D := by
  sorry

/-- Orientability as a consistent choice of positive rays in top exterior
covectors, locally represented by smooth nonzero sections. The chosen raw
representatives o themselves need not be continuous or smooth. -/
def Orientable (M : SmoothManifold) : Prop :=
  ∃ o : RawForm M M.dim, (∀ x, o x ≠ 0) ∧
    ∀ x : M, ∃ U : Set M, IsOpen U ∧ x ∈ U ∧
      ∃ w : RawForm M M.dim, SmoothFormOn M w U ∧
        ∀ y ∈ U, ∃ r : ℝ, 0 < r ∧ w y = r • o y

def PositiveAtlas (M : SmoothManifold) : Prop :=
  ∃ A : Set (SmoothChart M),
    (∀ x : M, ∃ c ∈ A, x ∈ c.chart.source) ∧
    ∀ c ∈ A, ∀ d ∈ A, ∀ x ∈ c.chart.source ∩ d.chart.source,
      0 < (fderiv ℝ (c.chart ∘ d.chart.symm) (d.chart x)).toLinearMap.det

/-- p07: the omitted union domains in the source are explicitly chart.source. -/
theorem p07_orientability_criteria (M : SmoothManifold) :
    (Orientable M ↔ PositiveAtlas M) ∧
      (PositiveAtlas M ↔ ∃ w : Form M M.dim, ∀ x : M, w.val x ≠ 0) := by
  sorry

/-- Forms on the actual open Euclidean unit ball, with pointwise operations. -/
abbrev UnitBall (n : ℕ) := ↥(Metric.ball (0 : Euclidean n) 1)
abbrev RawBallForm (n k : ℕ) := UnitBall n →
  Euclidean n [⋀^Fin k]→L[ℝ] ℝ

def extendBallForm {n k : ℕ} (w : RawBallForm n k) :
    Euclidean n → Euclidean n [⋀^Fin k]→L[ℝ] ℝ := by
  classical
  exact fun x => if h : x ∈ Metric.ball (0 : Euclidean n) 1 then w ⟨x, h⟩ else 0

def ballFormSubmodule (n k : ℕ) : Submodule ℝ (RawBallForm n k) where
  carrier := {w | ContDiffOn ℝ ∞ (extendBallForm w) (Metric.ball (0 : Euclidean n) 1)}
  zero_mem' := by sorry
  add_mem' := by sorry
  smul_mem' := by sorry

abbrev BallForm (n k : ℕ) := ↥(ballFormSubmodule n k)

/-- Exterior derivative is computed by Mathlib's concrete alternating
Fréchet derivative within the ball. No exterior value affects it. -/
def ballD (n k : ℕ) : BallForm n k →ₗ[ℝ] BallForm n (k + 1) where
  toFun w := ⟨fun x => extDerivWithin (extendBallForm w.val)
    (Metric.ball (0 : Euclidean n) 1) x.val, by sorry⟩
  map_add' := by sorry
  map_smul' := by sorry

/-- p08: one coherent family h; h k here denotes the original h_(k+1),
so the homotopy identity is asserted exactly in all positive degrees. -/
theorem p08_poincare_homotopy (n : ℕ) :
    ∃ h : ∀ k : ℕ, BallForm n (k + 1) →ₗ[ℝ] BallForm n k,
      ∀ k : ℕ,
        (h (k + 1)).comp (ballD n (k + 1)) + (ballD n k).comp (h k) =
          (LinearMap.id : BallForm n (k + 1) →ₗ[ℝ] BallForm n (k + 1)) := by
  sorry

end ReferenceDataset15

