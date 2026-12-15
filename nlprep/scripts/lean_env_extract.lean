import Lean
@@IMPORTS@@
open Lean

partial def levelKey : Level → String
  | .zero => "0"
  | .succ l => "s(" ++ levelKey l ++ ")"
  | .max a b => "max(" ++ levelKey a ++ "," ++ levelKey b ++ ")"
  | .imax a b => "imax(" ++ levelKey a ++ "," ++ levelKey b ++ ")"
  | .param n => "p" ++ n.toString
  | .mvar _ => "?"

-- Structural key for alpha-insensitive grouping: binder names are ignored,
-- mdata is stripped, and de Bruijn indices / constant names are preserved.
partial def exprKey (e : Expr) : String :=
  match e with
  | .const n ls => "c" ++ n.toString ++ "[" ++ String.join (ls.map (fun l => levelKey l ++ ",")) ++ "]"
  | .bvar i => "b" ++ toString i
  | .fvar id => "f" ++ id.name.toString
  | .mvar id => "m" ++ id.name.toString
  | .app f a => "a(" ++ exprKey f ++ "," ++ exprKey a ++ ")"
  | .lam _ t b _ => "l(" ++ exprKey t ++ "," ++ exprKey b ++ ")"
  | .forallE _ t b _ => "p(" ++ exprKey t ++ "," ++ exprKey b ++ ")"
  | .letE _ t v b _ => "e(" ++ exprKey t ++ "," ++ exprKey v ++ "," ++ exprKey b ++ ")"
  | .mdata _ b => exprKey b
  | .proj n i e => "j" ++ n.toString ++ ":" ++ toString i ++ "(" ++ exprKey e ++ ")"
  | .sort l => "sort(" ++ levelKey l ++ ")"
  | .lit l =>
      match l with
      | .natVal n => "n" ++ toString n
      | .strVal s => "s" ++ toString s.length ++ ":" ++ s

run_cmd do
  let env ← getEnv
  let prefixStr := @@PREFIX_LIT@@
  let outPath := @@OUT_LIT@@
  -- Scope by the defining module. Imported packages can share the namespace.
  -- Keep internal constants for dependency traversal, including private names.
  let modules : Array String := @@MODULES@@
  let mut rows : Array Json := #[]
  for idx in [:env.header.moduleNames.size] do
    let mod := env.header.moduleNames[idx]!.toString
    unless modules.contains mod do continue
    for c in env.header.moduleData[idx]!.constants do
      let n := c.name
      let userName := privateToUserName n
      let ranges ← findDeclarationRangesCore? n
      let pos := ranges.map (·.selectionRange.pos)
      let kind := match c with
        | .axiomInfo _ => "axiom"
        | .defnInfo _ => "defn"
        | .thmInfo _ => "theorem"
        | .opaqueInfo _ => "opaque"
        | .quotInfo _ => "quot"
        | .inductInfo _ => "inductive"
        | .ctorInfo _ => "ctor"
        | .recInfo _ => "rec"
      let fmt ← Lean.Elab.Command.liftTermElabM (Lean.Meta.ppExpr c.type)
      let typeStr := fmt.pretty
      let typeShape := exprKey c.type
      let vopt := ConstantInfo.value? c true
      let valStr ← match vopt with
        | some e =>
            if kind == "theorem" || kind == "axiom" then
              pure ""
            else
              let fmtv ← Lean.Elab.Command.liftTermElabM (Lean.Meta.ppExpr e)
              pure fmtv.pretty
        | none => pure ""
      let valueShape := match vopt with
        | some e => if kind == "theorem" || kind == "axiom" then "" else exprKey e
        | none => ""
      let td := c.type.getUsedConstants.map (fun x => Json.str x.toString)
      -- The type of an inductive does not contain its field/constructor types.
      -- Keep the constructor links so graph traversal sees those references.
      let ctors := match c with
        | .inductInfo info => info.ctors.toArray.map (fun x => Json.str x.toString)
        | _ => #[]
      let vd := match vopt with
        | some e => e.getUsedConstants.map (fun x => Json.str x.toString)
        | none => #[]
      rows := rows.push (Json.mkObj [
        ("full_name", Json.str n.toString),
        ("user_name", Json.str userName.toString),
        ("module", Json.str mod),
        ("line", toJson (pos.map (·.line))),
        ("column", toJson (pos.map (·.column))),
        ("projection", Json.bool (env.isProjectionFn n)),
        ("auxiliary", Json.bool (isAuxRecursor env n || isNoConfusion env n)),
        ("internal", Json.bool n.isInternal),
        ("kind", Json.str kind),
        ("type", Json.str typeStr),
        ("type_shape", Json.str typeShape),
        ("value", Json.str valStr),
        ("value_shape", Json.str valueShape),
        ("value_available", Json.bool vopt.isSome),
        ("type_deps", Json.arr td),
        ("constructors", Json.arr ctors),
        ("value_deps", Json.arr vd)])
  let out := Json.compress (Json.mkObj [
    ("backend", Json.str "lean-env"),
    ("prefix", Json.str prefixStr),
    ("declarations", Json.arr rows)])
  IO.FS.writeFile outPath out
