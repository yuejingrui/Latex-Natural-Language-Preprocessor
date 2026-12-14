import Lean

open Lean Meta Elab Command Term

namespace FormalExport

def obj := Json.mkObj
def str := Json.str

def span (stx : Syntax) : Json :=
  match stx.getPos?, stx.getTailPos? with
  | some a, some b => obj [("start_byte", toJson a.byteIdx), ("end_byte", toJson b.byteIdx)]
  | _, _ => Json.null

partial def syntaxJson (stx : Syntax) : Json :=
  obj [("kind", str stx.getKind.toString), ("span", span stx), ("is_atom", toJson stx.isAtom),
    ("text", str (stx.reprint.getD "")),
    ("children", toJson (stx.getArgs.map syntaxJson))]

def text (e : Expr) : MetaM String := do
  return (← ppExpr (← instantiateMVars e)).pretty

-- Abstract local variables in context order, so matching survives the fresh
-- free variables introduced when walking quantified expressions.
def exprKey (e : Expr) : MetaM String := do
  let e ← instantiateMVars e
  return reprStr (e.abstract (← getLCtx).getFVars)

partial def termInfos (t : InfoTree) : Array TermInfo := Id.run do
  match t with
  | .context _ c => return termInfos c
  | .node i cs =>
    let mut a := #[]
    if let .ofTermInfo ti := i then a := a.push ti
    for c in cs do a := a ++ termInfos c
    return a
  | _ => return #[]

def infoJson (ti : TermInfo) : MetaM Json :=
  withLCtx ti.lctx #[] do
    return obj [("span", span ti.stx), ("syntax_kind", str ti.stx.getKind.toString),
      ("key", str (← exprKey ti.expr)), ("expr", str (← text ti.expr)),
      ("binder", toJson ti.isBinder)]

def binderJson (x : Expr) (id : String) : MetaM Json := do
  let d ← x.fvarId!.getDecl
  let p ← isProp d.type
  return obj [("id", str id), ("name", str d.userName.toString),
    ("type", str (← text d.type)), ("is_proposition", toJson p),
    ("binder_info", str (reprStr d.binderInfo)),
    ("role", str (if p then "condition" else "declaration"))]

def refs (e : Expr) (bindings : Array (FVarId × String)) : Json :=
  toJson (bindings.filterMap fun (v, id) => if e.hasFVar && (e.find? (· == mkFVar v)).isSome then some id else none)

partial def logic (e₀ : Expr) (path : String) (bindings : Array (FVarId × String))
    (allow : Array Name) (fuel : Nat) : MetaM Json := do
  let e := (← instantiateMVars e₀).consumeMData
  let base := [("id", str path), ("expr", str (← text e)),
    ("key", str (← exprKey e)), ("references", refs e bindings)]
  let finish := fun (kind : String) (extra : List (String × Json)) => obj (base ++ [("kind", str kind)] ++ extra)
  match e with
  | .forallE n ty body bi =>
    let prop ← isProp ty
    let proposition ← isProp e
    let isImp := proposition && prop && !body.hasLooseBVars
    if isImp then
      let b ← withLocalDecl n bi ty fun x => binderJson x (path ++ ".binder")
      let premise ← logic ty (path ++ ".premise") bindings allow fuel
      -- The unused proof binder must not shift source-matching context keys.
      -- instantiate1 only drops its de Bruijn level; the dummy is never used.
      let child ← logic (body.instantiate1 (mkConst ``True.intro)) (path ++ ".body") bindings allow fuel
      return finish "implies" [("binder", b), ("children", toJson #[premise, child])]
    withLocalDecl n bi ty fun x => do
      let bid := path ++ ".binder"
      let b ← binderJson x bid
      let child ← logic (body.instantiate1 x) (path ++ ".body") (bindings.push (x.fvarId!, bid)) allow fuel
      let kind := if proposition then "forall" else if body.hasLooseBVars then "dependent_function_type" else "function_type"
      return finish kind [("binder", b), ("children", toJson #[child])]
  | .letE n ty val body _ =>
    withLetDecl n ty val fun x => do
      let bid := path ++ ".binder"
      let b ← binderJson x bid
      let child ← logic (body.instantiate1 x) (path ++ ".body") (bindings.push (x.fvarId!, bid)) allow fuel
      return finish "let" [("binder", b), ("value", str (← text val)), ("children", toJson #[child])]
  | _ =>
    let head := e.getAppFn.constName?
    let args := e.getAppArgs
    if head == some ``And || head == some ``Or || head == some ``Iff then
      if args.size == 2 then
        let a ← logic args[0]! (path ++ ".0") bindings allow fuel
        let b ← logic args[1]! (path ++ ".1") bindings allow fuel
        let kind := if head == some ``And then "and" else if head == some ``Or then "or" else "iff"
        return finish kind [("children", toJson #[a,b])]
    if head == some ``Not && args.size == 1 then
      let a ← logic args[0]! (path ++ ".0") bindings allow fuel
      return finish "not" [("children", toJson #[a])]
    if (head == some ``Exists || head == some `ExistsUnique) && args.size == 2 then
      let pred := args[1]!
      let ty := args[0]!
      let n := match pred with | .lam n _ _ _ => n | _ => `witness
      return ← withLocalDeclD n ty fun x => do
        let bid := path ++ ".binder"
        let b ← binderJson x bid
        let child ← logic (pred.beta #[x]) (path ++ ".body") (bindings.push (x.fvarId!, bid)) allow fuel
        return finish (if head == some ``Exists then "exists" else "exists_unique")
          [("binder", b), ("children", toJson #[child])]
    let mut extra := [("head", toJson (head.map Name.toString)), ("children", toJson (#[] : Array Json))]
    if let some h := head then
      if allow.contains h && fuel > 0 then
        if let some unfolded ← unfoldDefinition? e then
          let child ← logic unfolded (path ++ ".expanded") bindings allow (fuel - 1)
          extra := extra ++ [("expansion", obj [("definition", str h.toString),
            ("method", str "Lean.Meta.unfoldDefinition?"), ("tree", child)])]
    return finish "atom" extra

syntax (name := formalExtract) "#formal_extract " str " unfold " "[" ident,* "]" bracketedBinder* " : " term : command

@[command_elab formalExtract] def elabFormalExtract : CommandElab := fun stx => do
  let `(command| #formal_extract $id:str unfold [$defs:ident,*] $bs:bracketedBinder* : $goal:term) := stx
    | throwUnsupportedSyntax
  modifyInfoState fun s => { s with enabled := true }
  let result ← liftTermElabM do
    Term.elabBindersEx bs fun pairs => do
      let e ← Term.elabType goal
      Term.synthesizeSyntheticMVarsNoPostponing
      let e ← instantiateMVars e
      if e.hasMVar then throwError "Unresolved metavariables in statement"
      unless ← isProp e do throwError "Expected a proposition"
      let mut components := #[]
      let mut bindings := #[]
      for i in [:pairs.size] do
        let (syn, x) := pairs[i]!
        let bid := s!"parameter.{i}"
        let b ← binderJson x bid
        let tree ← logic (← inferType x) (bid ++ ".type") bindings #[] 0
        components := components.push (obj [("binder", b), ("span", span syn), ("type_tree", tree)])
        bindings := bindings.push (x.fvarId!, bid)
      let tree ← logic e "goal" bindings (defs.getElems.map (·.getId)) 1
      let mut infos := #[]
      for t in (← getInfoState).trees do
        for ti in termInfos t do infos := infos.push (← infoJson ti)
      let full ← mkForallFVars (pairs.map (·.2)) e
      return obj [("id", str id.getString), ("statement_type", str (← text full)),
        ("components", toJson components), ("goal", tree),
        ("syntax", syntaxJson stx), ("goal_span", span goal), ("term_infos", toJson infos)]
  liftIO <| IO.println ("FORMAL_JSON:" ++ result.compress)

end FormalExport
