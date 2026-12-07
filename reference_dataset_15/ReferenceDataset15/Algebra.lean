import Mathlib

noncomputable section
open scoped TensorProduct BigOperators
namespace ReferenceDataset15

/-- p10: k ⊗[R] M is the canonical model of M / mM. Both freeness and
the assertion about the specified lifts are retained. -/
theorem p10_finite_flat_local (R M : Type*) [CommRing R] [IsLocalRing R]
    [AddCommGroup M] [Module R M] [Module.Finite R M] [Module.Flat R M] :
    Module.Free R M ∧
      ∀ (n : ℕ) (x : Fin n → M),
        (∃ b : Module.Basis (Fin n) (IsLocalRing.ResidueField R)
            ((IsLocalRing.ResidueField R) ⊗[R] M),
          ∀ i, b i = (1 : IsLocalRing.ResidueField R) ⊗ₜ[R] x i) →
        ∃ b : Module.Basis (Fin n) R M, ∀ i, b i = x i := by
  sorry

/-- p12: End_R(E) acts on E by evaluation, so the bicommutant is literal.
The user's correction F = E is applied only in the final clause. -/
theorem p12_semisimple_density (R E : Type*) [Ring R]
    [AddCommGroup E] [Module R E] [IsSemisimpleModule R E] :
    (∀ (f : Module.End (Module.End R E) E) (n : ℕ) (x : Fin n → E),
      ∃ α : R, ∀ i, α • x i = f (x i)) ∧
    (Module.Finite (Module.End R E) E →
      Function.Surjective (Module.toModuleEnd (Module.End R E) (S := R) E)) := by
  sorry

/-- Simplicity of a component, using its inherited multiplication. This also
requires the component to be nonzero; the zero ring is not called simple. -/
def SimpleComponent {R : Type*} [Ring R] (I : Ideal R) : Prop :=
  (∃ x : I, (x : R) ≠ 0) ∧
  ∀ J : AddSubgroup R, J ≤ I.toAddSubgroup →
    (∀ a ∈ I, ∀ b ∈ J, a * b ∈ J ∧ b * a ∈ J) →
    J = ⊥ ∨ J = I.toAddSubgroup

/-- p13: the additive equivalence below is explicitly multiplicative and
unital, hence is a ring isomorphism for the inherited component operations.
This avoids identifying a component's identity with the ambient ring's 1. -/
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

end ReferenceDataset15
