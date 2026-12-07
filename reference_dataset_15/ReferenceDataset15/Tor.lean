import Mathlib

/-! The Mathlib Flat class uses commutative scalars. To retain the user's
confirmed general-ring scope, this file explicitly constructs the balanced
tensor product of a right and a left module as an abelian-group quotient,
and computes Tor by a free resolution. No unspecified Tor/Flat predicates. -/
noncomputable section
universe u
namespace ReferenceDataset15
namespace GeneralRing

variable (R : Type u) [Ring R]

def tensorRelations (N M : Type u) [AddCommGroup N] [Module Rᵐᵒᵖ N]
    [AddCommGroup M] [Module R M] : AddSubgroup (FreeAbelianGroup (N × M)) :=
  AddSubgroup.closure {z |
    (∃ n n' : N, ∃ m : M, z = FreeAbelianGroup.of (n + n', m) -
      FreeAbelianGroup.of (n, m) - FreeAbelianGroup.of (n', m)) ∨
    (∃ n : N, ∃ m m' : M, z = FreeAbelianGroup.of (n, m + m') -
      FreeAbelianGroup.of (n, m) - FreeAbelianGroup.of (n, m')) ∨
    (∃ r : R, ∃ n : N, ∃ m : M,
      z = FreeAbelianGroup.of ((MulOpposite.op r) • n, m) -
        FreeAbelianGroup.of (n, r • m))}

abbrev Tensor (N M : Type u) [AddCommGroup N] [Module Rᵐᵒᵖ N]
    [AddCommGroup M] [Module R M] :=
  FreeAbelianGroup (N × M) ⧸ tensorRelations R N M

def tensorMap {N N' M M' : Type u}
    [AddCommGroup N] [Module Rᵐᵒᵖ N] [AddCommGroup N'] [Module Rᵐᵒᵖ N']
    [AddCommGroup M] [Module R M] [AddCommGroup M'] [Module R M']
    (f : N →ₗ[Rᵐᵒᵖ] N') (g : M →ₗ[R] M') : Tensor R N M →+ Tensor R N' M' :=
  QuotientAddGroup.lift (tensorRelations R N M)
    (FreeAbelianGroup.lift (fun p : N × M =>
      (QuotientAddGroup.mk' (tensorRelations R N' M'))
        (FreeAbelianGroup.of (f p.1, g p.2)))) (by sorry)

/-- A left module is flat iff tensoring with it preserves injections of right
modules. Right exactness of the balanced tensor functor is automatic. -/
def Flat (M : Type u) [AddCommGroup M] [Module R M] : Prop :=
  ∀ (N N' : Type u) [AddCommGroup N] [Module Rᵐᵒᵖ N]
    [AddCommGroup N'] [Module Rᵐᵒᵖ N'],
    ∀ f : N →ₗ[Rᵐᵒᵖ] N', Function.Injective f →
      Function.Injective (tensorMap R f (LinearMap.id : M →ₗ[R] M))

/-- P₀ → M is an epimorphism; im d₀ = ker ε and im d_(i+1) = ker d_i. -/
structure FreeResolution (M : Type u) [AddCommGroup M] [Module R M] where
  P : ℕ → Type u
  additive : ∀ i, AddCommGroup (P i)
  scalar : ∀ i, @Module R (P i) _ (additive i).toAddCommMonoid
  free : ∀ i, letI := additive i; letI := scalar i; Module.Free R (P i)
  d : ∀ i, letI := additive i; letI := additive (i + 1)
           letI := scalar i; letI := scalar (i + 1); P (i + 1) →ₗ[R] P i
  augmentation : letI := additive 0; letI := scalar 0; P 0 →ₗ[R] M
  surjective : Function.Surjective augmentation
  exact_zero : letI := additive 0; letI := additive 1
              letI := scalar 0; letI := scalar 1
              LinearMap.range (d 0) = LinearMap.ker augmentation
  exact_succ : ∀ i, letI := additive i; letI := additive (i + 1)
              letI := additive (i + 1 + 1)
              letI := scalar i; letI := scalar (i + 1); letI := scalar (i + 1 + 1)
              LinearMap.range (d (i + 1)) = LinearMap.ker (d i)

attribute [instance] FreeResolution.additive FreeResolution.scalar FreeResolution.free

/-- Auxiliary existence obligation, explicitly marked unproved. It selects
resolution DATA from a standard mathematical existence statement. -/
theorem freeResolution_exists (M : Type u) [AddCommGroup M] [Module R M] :
    Nonempty (FreeResolution R M) := by
  sorry

def chosenResolution (M : Type u) [AddCommGroup M] [Module R M] : FreeResolution R M :=
  Classical.choice (freeResolution_exists R M)

/-- H_(i+1)(N ⊗ P•) = cycles / boundaries. The comap expresses boundaries
inside the cycle subgroup; exactness of P• implies d² = 0. -/
abbrev PositiveTor (N M : Type u) [AddCommGroup N] [Module Rᵐᵒᵖ N]
    [AddCommGroup M] [Module R M] (i : ℕ) :=
  let P := chosenResolution R M
  let down := tensorMap R (LinearMap.id : N →ₗ[Rᵐᵒᵖ] N) (P.d i)
  let up := tensorMap R (LinearMap.id : N →ₗ[Rᵐᵒᵖ] N) (P.d (i + 1))
  ↥down.ker ⧸ up.range.comap down.ker.subtype

def TorOneVanishes (M : Type u) [AddCommGroup M] [Module R M] : Prop :=
  ∀ (N : Type u) [AddCommGroup N] [Module Rᵐᵒᵖ N],
    Subsingleton (PositiveTor R N M 0)

def AllPositiveTorVanish (M : Type u) [AddCommGroup M] [Module R M] : Prop :=
  ∀ (i : ℕ) (N : Type u) [AddCommGroup N] [Module Rᵐᵒᵖ N],
    Subsingleton (PositiveTor R N M i)

end GeneralRing

/-- p11: i in PositiveTor indexes degree i+1, so degree zero is excluded.
Subsingleton of the homology group means that Tor is the zero group. -/
theorem p11_flat_iff_Tor_vanishes (R M : Type u) [Ring R]
    [AddCommGroup M] [Module R M] :
    (GeneralRing.Flat R M ↔ GeneralRing.TorOneVanishes R M) ∧
      (GeneralRing.TorOneVanishes R M ↔ GeneralRing.AllPositiveTorVanish R M) := by
  sorry

end ReferenceDataset15
