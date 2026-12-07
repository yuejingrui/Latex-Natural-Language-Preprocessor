import Std

/-!
# Proposition-level logical trees: 25 propositions and Lean formalizations

Examples 01–15 are foundational propositions; Examples 16–25 are advanced propositions.
The original filename is retained for existing links.

Verified with Lean 4.33.0; only the Std library is required.

Each entry contains a complete English proposition, its theorem declaration, and proof.
Tree comparison uses the theorem type (between the colon and `:= by`);
the proof confirms kernel verification and is not an input to the natural-language tree.

Conventions:
* Nat is the natural numbers including 0; Int is the integers.
* An even natural number n has the form 2*k for some natural k; Example 05 expands this definition.
* Function.Injective f means that f x = f y implies x = y for all x and y.
* Function.Surjective f means that every codomain element y has a domain preimage x with f x = y.
* Example 10 expands “there exists a unique” into existence and uniqueness.
* All propositions are true; the file uses no sorry, admit, or added axioms.

Compile from this directory:
  lean "命题与Lean形式化_15例.lean"
-/

namespace PropositionExamples

/-!
## 01 Right identity of addition

Proposition: For every natural number n, n + 0 = n.

Structure: universal quantification and equality.
-/
theorem p01_add_zero :
    ∀ n : Nat, n + 0 = n := by
  intro n
  exact Nat.add_zero n

/-!
## 02 Commutativity of addition

Proposition: For every natural numbers m and n, m + n = n + m.

Structure: multiple universally quantified variables, a binary operation, and equality.
-/
theorem p02_add_comm :
    ∀ m n : Nat, m + n = n + m := by
  intro m n
  exact Nat.add_comm m n

/-!
## 03 Transitivity of less-than-or-equal

Proposition: For all natural numbers a, b, and c, if a ≤ b and b ≤ c, then a ≤ c.

Structure: a conjunctive antecedent and implication.
-/
theorem p03_le_trans :
    ∀ a b c : Nat, (a ≤ b ∧ b ≤ c) → a ≤ c := by
  intro a b c h
  exact Nat.le_trans h.1 h.2

/-!
## 04 A biconditional characterization of equality

Proposition: For all natural numbers m and n, m ≤ n and n ≤ m if and only if m = n.

Structure: biconditional; the left side is a conjunction of two relations.
-/
theorem p04_le_antisymm_iff :
    ∀ m n : Nat, (m ≤ n ∧ n ≤ m) ↔ m = n := by
  intro m n
  constructor
  · intro h
    exact Nat.le_antisymm h.1 h.2
  · intro h
    subst n
    exact ⟨Nat.le_refl m, Nat.le_refl m⟩

/-!
## 05 The sum of two even numbers is even

Proposition: For all natural numbers m and n, if m and n are even, then m + n is even.
Here, a natural number t is even when there exists a natural number k such that t = 2*k.

Structure: an expanded definition, conjunction, existential quantifiers in the antecedent, and an existential quantifier in the conclusion.
The k in each antecedent has its own existential binder; the two witnesses are independent.
-/
theorem p05_even_add :
    ∀ m n : Nat,
      ((∃ k : Nat, m = 2 * k) ∧ (∃ k : Nat, n = 2 * k)) →
      ∃ k : Nat, m + n = 2 * k := by
  intro m n h
  rcases h with ⟨⟨a, ha⟩, ⟨b, hb⟩⟩
  refine ⟨a + b, ?_⟩
  omega

/-!
## 06 Characterization of a zero product

Proposition: For all natural numbers m and n, m*n = 0 if and only if m = 0 or n = 0.
The disjunction is inclusive, so m and n may both be 0.

Structure: biconditional and disjunction.
-/
theorem p06_mul_eq_zero_iff :
    ∀ m n : Nat, m * n = 0 ↔ m = 0 ∨ n = 0 := by
  intro m n
  exact Nat.mul_eq_zero

/-!
## 07 Every natural number has a larger natural number

Proposition: For every natural number n, there exists a natural number m such that n < m.

Structure: ∀n∃m; the witness m may depend on n.
-/
theorem p07_exists_larger :
    ∀ n : Nat, ∃ m : Nat, n < m := by
  intro n
  refine ⟨n + 1, ?_⟩
  omega

/-!
## 08 No natural number is at least every natural number

Proposition: There is no natural number m such that every natural number n satisfies n ≤ m.

Structure: negation covers the entire ∃m∀n statement; it differs from Example 07 by quantifier order and polarity.
-/
theorem p08_no_greatest_nat :
    ¬ (∃ m : Nat, ∀ n : Nat, n ≤ m) := by
  intro h
  rcases h with ⟨m, hm⟩
  have hnext : m + 1 ≤ m := hm (m + 1)
  omega

/-!
## 09 Negation reverses the order

Proposition: For all integers x and y, x ≤ y if and only if -y ≤ -x.

Structure: integer types, unary negation, ordered relation arguments, and biconditional.
-/
theorem p09_neg_le_iff :
    ∀ x y : Int, x ≤ y ↔ -y ≤ -x := by
  intro x y
  omega

/-!
## 10 Existence and uniqueness of a successor

Proposition: For every natural number n, there exists a unique natural number m such that m = n + 1.

Structure: existence and uniqueness.
The binder m covers both conjuncts; uniqueness requires every k satisfying the same equation to equal m.
-/
theorem p10_unique_successor :
    ∀ n : Nat, ∃ m : Nat,
      m = n + 1 ∧ (∀ k : Nat, k = n + 1 → k = m) := by
  intro n
  refine ⟨n + 1, rfl, ?_⟩
  intro k hk
  exact hk

/-!
## 11 Additive characterization of the natural-number order

Proposition: For all natural numbers n and m, n ≤ m if and only if there exists a natural number k such that m = n + k.

Structure: biconditional and an existential quantifier with an explicitly typed natural-number witness.
-/
theorem p11_le_iff_exists_add :
    ∀ n m : Nat, n ≤ m ↔ ∃ k : Nat, m = n + k := by
  intro n m
  constructor
  · intro h
    refine ⟨m - n, ?_⟩
    omega
  · intro h
    rcases h with ⟨k, hk⟩
    omega

/-!
## 12 An injective function preserves and reflects equality

Proposition: Let f be an injective function from natural numbers to natural numbers.
For all natural numbers x and y, f(x) = f(y) if and only if x = y.

Structure: a function parameter, an injectivity assumption, cross-sentence object binding, and biconditional.
-/
theorem p12_injective_eq_iff :
    ∀ f : Nat → Nat, Function.Injective f →
      ∀ x y : Nat, f x = f y ↔ x = y := by
  intro f hf x y
  constructor
  · intro h
    exact hf h
  · intro h
    exact congrArg f h

/-!
## 13 The composition of two injective functions is injective

Proposition: Let f and g be functions from natural numbers to natural numbers.
If f and g are both injective, then the function x ↦ g(f(x)) is injective.

Structure: a conjunction of function properties, composition order, and a lambda expression.
-/
theorem p13_injective_composition :
    ∀ f g : Nat → Nat,
      (Function.Injective f ∧ Function.Injective g) →
      Function.Injective (fun x => g (f x)) := by
  intro f g h
  rcases h with ⟨hf, hg⟩
  intro x y hxy
  exact hf (hg hxy)

/-!
## 14 The composition of two surjective functions is surjective

Proposition: Let f and g be functions from natural numbers to natural numbers.
If f and g are both surjective, then the function x ↦ g(f(x)) is surjective.

Structure: the ∀∃ form of surjectivity, function composition, and two preimage choices.
-/
theorem p14_surjective_composition :
    ∀ f g : Nat → Nat,
      (Function.Surjective f ∧ Function.Surjective g) →
      Function.Surjective (fun x => g (f x)) := by
  intro f g h
  rcases h with ⟨hf, hg⟩
  intro y
  rcases hg y with ⟨z, hz⟩
  rcases hf z with ⟨x, hx⟩
  refine ⟨x, ?_⟩
  change g (f x) = y
  rw [hx]
  exact hz

/-!
## 15 A function with a left inverse is injective

Proposition: Let f and g be functions from natural numbers to natural numbers.
If g(f(x)) = x for every natural number x, then f is injective.

Structure: a universal premise, a left-inverse condition, and a function property as conclusion.
The premise states that g ∘ f is the identity, rather than f ∘ g.
-/
theorem p15_left_inverse_injective :
    ∀ f g : Nat → Nat,
      (∀ x : Nat, g (f x) = x) → Function.Injective f := by
  intro f g h
  intro x y hxy
  calc
    x = g (f x) := (h x).symm
    _ = g (f y) := congrArg g hxy
    _ = y := h y

/-!
## 16 Injectivity of a composition characterizes injectivity of the first function

Proposition: Let f and g be functions from natural numbers to natural numbers, and assume g is injective.
Then x ↦ g(f(x)) is injective if and only if f is injective.

Structure: the outer assumption governs the whole biconditional; composition order is fixed.
-/
theorem p16_composition_injective_iff :
    ∀ f g : Nat → Nat, Function.Injective g →
      (Function.Injective (fun x => g (f x)) ↔ Function.Injective f) := by
  intro f g hg
  constructor
  · intro h x y hxy
    exact h (congrArg g hxy)
  · intro hf x y hxy
    exact hf (hg hxy)

/-!
## 17 Bijection and unique preimages

Proposition: Let f be a function from natural numbers to natural numbers.
f is both injective and surjective if and only if every natural number y has a unique natural-number preimage x.
Here, “x is a preimage of y” means f(x) = y.

Structure: biconditional, conjunction, ∀y∃x, and universal implication for uniqueness.
The z used for uniqueness is a distinct binder from the preimage x.
-/
theorem p17_bijection_iff_unique_preimage :
    ∀ f : Nat → Nat,
      (Function.Injective f ∧ Function.Surjective f) ↔
      (∀ y : Nat, ∃ x : Nat, f x = y ∧
        (∀ z : Nat, f z = y → z = x)) := by
  intro f
  constructor
  · intro h y
    rcases h with ⟨hinj, hsurj⟩
    rcases hsurj y with ⟨x, hx⟩
    refine ⟨x, hx, ?_⟩
    intro z hz
    exact hinj (hz.trans hx.symm)
  · intro h
    constructor
    · intro a b hab
      rcases h (f a) with ⟨x, _, huniq⟩
      exact (huniq a rfl).trans (huniq b hab.symm).symm
    · intro y
      rcases h y with ⟨x, hx, _⟩
      exact ⟨x, hx⟩

/-!
## 18 A left inverse and a right inverse are equal

Proposition: Let f, g, and h be functions from natural numbers to natural numbers.
If g(f(x)) = x for every natural number x, and f(h(y)) = y for every natural number y,
then g = h as functions.

Structure: two separately quantified premises, distinct variable instantiations, and function extensionality.
The conclusion is equality of functions, not equality at one point.
-/
theorem p18_left_right_inverse_equal :
    ∀ f g h : Nat → Nat,
      ((∀ x : Nat, g (f x) = x) ∧ (∀ y : Nat, f (h y) = y)) →
      g = h := by
  intro f g h hinv
  rcases hinv with ⟨hleft, hright⟩
  funext y
  calc
    g y = g (f (h y)) := congrArg g (hright y).symm
    _ = h y := hleft (h y)

/-!
## 19 An involution is bijective

Proposition: Let f be a function from natural numbers to natural numbers.
If f(f(x)) = x for every natural number x, then f is both injective and surjective.

Structure: a universally quantified equality premise and a conjunctive conclusion; the surjective witness depends on the target.
-/
theorem p19_involution_bijective :
    ∀ f : Nat → Nat, (∀ x : Nat, f (f x) = x) →
      (Function.Injective f ∧ Function.Surjective f) := by
  intro f h
  constructor
  · intro x y hxy
    calc
      x = f (f x) := (h x).symm
      _ = f (f y) := congrArg f hxy
      _ = y := h y
  · intro y
    exact ⟨f y, h y⟩

/-!
## 20 Equality of function values defines an equivalence relation

Proposition: Let f be a function from natural numbers to natural numbers and define R by R(x,y) if and only if f(x)=f(y).
Then R is reflexive, symmetric, and transitive.
Reflexivity means R(x,x) for every x; symmetry means R(x,y) implies R(y,x);
transitivity means R(x,y) and R(y,z) imply R(x,z).

Structure: a local relation definition, three conjuncts, a binary predicate, and independent scopes for each branch.
-/
theorem p20_equal_images_equivalence :
    ∀ f : Nat → Nat,
      let R : Nat → Nat → Prop := fun x y => f x = f y
      (∀ x : Nat, R x x) ∧
      (∀ x y : Nat, R x y → R y x) ∧
      (∀ x y z : Nat, (R x y ∧ R y z) → R x z) := by
  intro f
  change (∀ x : Nat, f x = f x) ∧
    (∀ x y : Nat, f x = f y → f y = f x) ∧
    (∀ x y z : Nat, (f x = f y ∧ f y = f z) → f x = f z)
  refine ⟨?_, ?_, ?_⟩
  · intro x
    rfl
  · intro x y h
    exact h.symm
  · intro x y z h
    exact h.1.trans h.2

/-!
## 21 Predicate implication under a surjection

Proposition: Let f be a surjection from natural numbers to natural numbers, and let P and Q be predicates on natural numbers.
For every natural number y, P(y) implies Q(y) if and only if
for every natural number x, P(f(x)) implies Q(f(x)).

Structure: predicate parameters, a surjectivity assumption, separately quantified biconditional sides, and transfer through a preimage.
P and Q are fixed input predicates.
-/
theorem p21_surjective_predicate_implication :
    ∀ (f : Nat → Nat) (P Q : Nat → Prop), Function.Surjective f →
      ((∀ y : Nat, P y → Q y) ↔ (∀ x : Nat, P (f x) → Q (f x))) := by
  intro f P Q hsurj
  constructor
  · intro h x hx
    exact h (f x) hx
  · intro h y hy
    rcases hsurj y with ⟨x, hx⟩
    subst y
    exact h x hy

/-!
## 22 A strictly increasing natural-number function is above the identity

Proposition: Let f be a strictly increasing function from natural numbers to natural numbers, meaning that for all natural numbers m and n,
m < n implies f(m) < f(n).Then n ≤ f(n) for every natural number n.

Structure: nested universal quantification and implication in the premise, followed by a universal conclusion; both domain and codomain are natural numbers.
-/
theorem p22_strict_increase_ge_identity :
    ∀ f : Nat → Nat,
      (∀ m n : Nat, m < n → f m < f n) →
      ∀ n : Nat, n ≤ f n := by
  intro f h n
  induction n with
  | zero => exact Nat.zero_le (f 0)
  | succ n ih =>
    have hstep : f n < f (n + 1) := h n (n + 1) (by omega)
    omega

/-!
## 23 A monotone unbounded sequence eventually exceeds every threshold

Proposition: Let a be a natural-number-valued sequence that is nondecreasing, meaning m ≤ n implies a(m) ≤ a(n).
The following two statements are equivalent:
(i) for every natural threshold M, there exists an index n with M < a(n);
(ii) for every natural threshold M, there exists an index N such that every n ≥ N satisfies M < a(n).

Structure: a global monotonicity assumption, biconditional, ∀M∃N∀n, and an indexed condition.
N may depend on M, and the same N applies to every later n.
-/
theorem p23_monotone_unbounded_iff_eventually :
    ∀ a : Nat → Nat,
      (∀ m n : Nat, m ≤ n → a m ≤ a n) →
      ((∀ M : Nat, ∃ n : Nat, M < a n) ↔
       (∀ M : Nat, ∃ N : Nat, ∀ n : Nat, N ≤ n → M < a n)) := by
  intro a hmono
  constructor
  · intro h M
    rcases h M with ⟨N, hN⟩
    refine ⟨N, ?_⟩
    intro n hn
    exact Nat.lt_of_lt_of_le hN (hmono N n hn)
  · intro h M
    rcases h M with ⟨N, hN⟩
    exact ⟨N, hN N (Nat.le_refl N)⟩

/-!
## 24 The sum of two eventually bounded sequences is eventually bounded

Proposition: Let a and b be natural-number-valued sequences, and let A and B be natural numbers.
If there exists an index N₁ such that every n ≥ N₁ satisfies a(n) ≤ A, and there exists an index N₂ such that every n ≥ N₂
satisfies b(n) ≤ B, then there exists an index N such that every n ≥ N
satisfies a(n)+b(n) ≤ A+B.

Structure: two independent ∃∀ premises, a common eventual threshold, and a universal conclusion.
The premises use independent N₁ and N₂; the conclusion does not require N to be minimal.
-/
theorem p24_eventual_bounds_add :
    ∀ (a b : Nat → Nat) (A B : Nat),
      ((∃ N₁ : Nat, ∀ n : Nat, N₁ ≤ n → a n ≤ A) ∧
       (∃ N₂ : Nat, ∀ n : Nat, N₂ ≤ n → b n ≤ B)) →
      ∃ N : Nat, ∀ n : Nat, N ≤ n → a n + b n ≤ A + B := by
  intro a b A B h
  rcases h with ⟨⟨N₁, ha⟩, ⟨N₂, hb⟩⟩
  refine ⟨N₁ + N₂, ?_⟩
  intro n hn
  have han : a n ≤ A := ha n (by omega)
  have hbn : b n ≤ B := hb n (by omega)
  exact Nat.add_le_add han hbn

/-!
## 25 Unique solution and value of an integer translation equation

Proposition: For every pair of integers a and b, the equation x+a=b has a unique integer solution, and that solution equals b-a.

Structure: universally quantified parameters, an existential witness, the equation, an explicit solution value, and uniqueness.
Uniqueness requires every integer y satisfying the equation to equal x; it does not add y=b-a as a premise.
-/
theorem p25_integer_translation_unique_solution :
    ∀ a b : Int, ∃ x : Int,
      x + a = b ∧ x = b - a ∧ (∀ y : Int, y + a = b → y = x) := by
  intro a b
  refine ⟨b - a, ?_, rfl, ?_⟩
  · omega
  · intro y hy
    omega

end PropositionExamples
