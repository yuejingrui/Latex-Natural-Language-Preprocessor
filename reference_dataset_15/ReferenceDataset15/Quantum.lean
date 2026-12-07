import Mathlib

noncomputable section
open scoped BigOperators
namespace ReferenceDataset15
namespace Clifford

abbrev Bits (n : ℕ) := Fin n → Bool
abbrev State (n : ℕ) := Bits n → ℂ

inductive Gate (n : ℕ) where
  | H (q : Fin n)
  | S (q : Fin n)
  | CNOT (control target : Fin n) (distinct : control ≠ target)

def zeroState (n : ℕ) : State n := fun b => if b = fun _ => false then 1 else 0

/-- Exact amplitudes; H is normalized, and CNOT has distinct wires. -/
def Gate.apply {n : ℕ} : Gate n → State n → State n
  | .H q, ψ => fun b =>
      (ψ (Function.update b q false) +
        (if b q then -1 else 1) * ψ (Function.update b q true)) / (Real.sqrt 2 : ℂ)
  | .S q, ψ => fun b => (if b q then Complex.I else 1) * ψ b
  | .CNOT c t _, ψ => fun b => ψ (Function.update b t (b c ^^ b t))

def probability {n : ℕ} (circuit : List (Gate n)) (b : Bits n) : ℝ :=
  Complex.normSq ((circuit.foldl (fun ψ g => g.apply ψ) (zeroState n)) b)

def unary (n : ℕ) : List Bool := List.replicate n true ++ [false]
def Gate.encode {n : ℕ} : Gate n → List Bool
  | .H q => [false, false] ++ unary q.val
  | .S q => [false, true] ++ unary q.val
  | .CNOT c t _ => [true, false] ++ unary c.val ++ unary t.val

/-- A uniquely parseable, polynomial-length encoding of a circuit and output string. -/
def inputCode {n : ℕ} (circuit : List (Gate n)) (b : Bits n) : List Bool :=
  unary n ++ unary circuit.length ++ circuit.flatMap Gate.encode ++ List.ofFn b

inductive Move where | left | right | stay

/-- A deterministic one-tape binary Turing machine; false is the blank symbol.
The finite transition table cannot call an oracle or an arbitrary Lean function on the tape. -/
structure Machine where
  states : ℕ
  initial : Fin states
  transition : Fin states → Bool → Option (Fin states × Bool × Move)

structure Configuration (T : Machine) where
  state : Option (Fin T.states)
  left : List Bool
  right : List Bool

def Machine.start (T : Machine) (input : List Bool) : Configuration T :=
  ⟨some T.initial, [], input⟩

def Machine.step (T : Machine) (c : Configuration T) : Configuration T :=
  match c.state with
  | none => c
  | some q =>
    match T.transition q (c.right.headD false) with
    | none => { c with state := none }
    | some (q', write, move) =>
      match move with
      | .stay => ⟨some q', c.left, write :: c.right.drop 1⟩
      | .right => ⟨some q', write :: c.left, c.right.drop 1⟩
      | .left => ⟨some q', c.left.drop 1,
          c.left.headD false :: write :: c.right.drop 1⟩

def Machine.run (T : Machine) (input : List Bool) (time : ℕ) : Configuration T :=
  (T.step^[time]) (T.start input)

/-- Output 0 or the exact dyadic rational 2^(-exponent). This representation
is sufficient for Clifford output probabilities and is polynomially interconvertible
with binary rational output on these probabilities. -/
def outputCode (isZero : Bool) (exponent : ℕ) : List Bool :=
  if isZero then [false, true] else true :: unary exponent

def readsOutput {T : Machine} (c : Configuration T) (code : List Bool) : Prop :=
  ∀ i : ℕ, c.right[i]?.getD false = code[i]?.getD false

end Clifford

/-- p09: a single uniform deterministic machine, with uniform polynomial
constants, computes every requested exact full-output Z probability. -/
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

end ReferenceDataset15
