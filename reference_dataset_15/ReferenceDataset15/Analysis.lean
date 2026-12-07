import Mathlib

/-! Explicit analytic definitions and statements p14–p15. Proofs marked `sorry`
are deliberately open; the definitions themselves contain no proof placeholders. -/
noncomputable section
open Set Filter
open scoped Topology BigOperators
namespace ReferenceDataset15

structure TaggedPartition (a b : ℝ) where
  size : ℕ
  point : Fin (size + 1) → ℝ
  first : point 0 = a
  last : point (Fin.last size) = b
  monotone : Monotone point
  tag : Fin size → ℝ
  tag_mem : ∀ i, tag i ∈ Icc (point i.castSucc) (point i.succ)

def TaggedPartition.sum {a b : ℝ} (P : TaggedPartition a b) (f : ℝ → ℝ) : ℝ :=
  ∑ i, f (P.tag i) * (P.point i.succ - P.point i.castSucc)

/-- Tagged Riemann sums, with the mesh condition written interval by interval.
For reversed endpoints the interval is empty and integrability is vacuous. -/
def RiemannIntegrableOn (f : ℝ → ℝ) (a b : ℝ) : Prop :=
  ∃ integral : ℝ, ∀ ε > 0, ∃ δ > 0, ∀ P : TaggedPartition a b,
    (∀ i : Fin P.size, P.point i.succ - P.point i.castSucc < δ) →
    |P.sum f - integral| < ε

/-- p14: continuity is relative to [a,b], including its endpoints. -/
theorem p14_lebesgue_criterion (a b : ℝ) (f : ℝ → ℝ)
    (bounded : ∃ C : ℝ, ∀ x ∈ Icc a b, |f x| ≤ C) :
    RiemannIntegrableOn f a b ↔
      MeasureTheory.volume {x | x ∈ Icc a b ∧ ¬ ContinuousWithinAt f (Icc a b) x} = 0 := by
  sorry

/-- Weak convergence is tested against every continuous linear functional. -/
def WeaklyConverges {𝕜 H : Type*} [RCLike 𝕜]
    [NormedAddCommGroup H] [NormedSpace 𝕜 H] (s : ℕ → H) (x : H) : Prop :=
  ∀ ℓ : H →L[𝕜] 𝕜, Tendsto (fun n => ℓ (s n)) atTop (𝓝 (ℓ x))

/-- p15: valid for both real and complex Hilbert spaces; no separability assumed. -/
theorem p15_compact_iff_weak_to_strong {𝕜 H : Type*} [RCLike 𝕜]
    [NormedAddCommGroup H] [InnerProductSpace 𝕜 H] [CompleteSpace H]
    (T : H →L[𝕜] H) :
    IsCompactOperator T ↔
      ∀ (s : ℕ → H) (x : H), WeaklyConverges (𝕜 := 𝕜) s x →
        Tendsto (fun n => T (s n)) atTop (𝓝 (T x)) := by
  sorry

end ReferenceDataset15
