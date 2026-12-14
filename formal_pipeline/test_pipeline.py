"""Regression checks for binding, roles, logical operators and source maps.

Uses Lean itself, without loading Mathlib; emits readable and JSON test results.
Run: python test_pipeline.py
"""
import datetime as dt
import json
from pathlib import Path
import sys
import uuid

import assess_adapter
from run_pipeline import ROOT, command, runtime, save, enrich, walk


FIXTURES = {
    "roles": "(P Q : Prop) (f : Nat → Nat) (h : P) : P ↔ ∀ n : Nat, n > 0 → Q",
    "forall_exists": ": ∀ x : Nat, ∃ y : Nat, x < y",
    "exists_forall": ": ∃ y : Nat, ∀ x : Nat, x < y",
    "shadow": ": ∀ x : Nat, (∃ x : Nat, x = 0) ∧ x = x",
    "connectives": "(P Q : Prop) : ¬ P ∨ (P ∧ Q)",
    "unique": ": ∃! x : Nat, x = 0",
    "let": ": let x := 1; x = 1",
    "unfold": "(n : Nat) : PipelineFixture n",
    "instance": "(α : Type) [DemoClass α] : True",
    "unicode": "(𝕜 : Type) (α : 𝕜) : α = α",
}


def main():
    stamp = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y%m%d-%H%M%S")
    out = ROOT / "test-runs" / f"{stamp}-{uuid.uuid4().hex[:6]}"
    out.mkdir(parents=True)
    results = []
    lean, env = runtime(ROOT)
    s, _ = command([lean, "-j1", "-o", out / "FormalExport.olean", ROOT / "FormalExport.lean"], ROOT, env, 300, out / "compile")
    assert s["exit_code"] == 0, "Exporter failed compilation"
    import os
    env["LEAN_PATH"] = str(out) + os.pathsep + env["LEAN_PATH"]
    header = '''import FormalExport
def ExistsUnique {α : Sort u} (p : α → Prop) := ∃ x, p x ∧ ∀ y, p y → y = x
syntax "∃! " ident " : " term ", " term : term
macro_rules | `(∃! $x:ident : $ty:term, $p:term) => `(ExistsUnique (fun $x : $ty => $p))
def PipelineFixture (n : Nat) : Prop := n = 0 ∧ n ≤ 1
class DemoClass (α : Type) : Prop where
  witness : True
'''
    content = header
    maps = {}
    path = out / "fixtures.lean"
    for name, tail in FIXTURES.items():
        prefix = f'#formal_extract "{name}" unfold [PipelineFixture] '
        a = len((content + prefix).encode())
        maps[name] = {"path": path, "generated_start": a, "generated_end": a + len(tail.encode()), "original_start": a}
        content += prefix + tail + "\n"
    path.write_text(content, encoding="utf-8")
    for m in maps.values():
        m["content"] = content
    s, stdout = command([lean, "-j1", path], ROOT, env, 300, out / "extract")
    assert s["exit_code"] == 0, "Fixture elaboration failed; inspect logs"
    records = {}
    for line in stdout.splitlines():
        if line.startswith("FORMAL_JSON:"):
            raw = json.loads(line[12:])
            name = raw["id"]
            d = enrich(raw, {"title_zh": name, "source_text": name, "lean_statement": FIXTURES[name], "lean_declaration": name}, maps[name], ROOT)
            opt, meta, _ = assess_adapter.build(d["syntax"], FIXTURES[name], maps[name]["original_start"])
            assert meta["token_order_roundtrip"]
            save(out / (name + ".json"), d)
            records[name] = d
    assert set(records) == set(FIXTURES)

    def check(name, condition):
        results.append({"check": name, "passed": bool(condition)})

    roles = records["roles"]
    check("Prop parameters are declarations; proof parameters are conditions", [c["binder"]["role"] for c in roles["components"]] == ["declaration", "declaration", "declaration", "condition"])
    check("Function type is not implication", roles["components"][2]["type_tree"]["kind"] == "function_type")
    check("Local implication stays under iff/forall", roles["goal"]["children"][1]["children"][0]["kind"] == "implies")
    check("Quantifier order preserved", records["forall_exists"]["goal"]["kind"] == "forall" and records["exists_forall"]["goal"]["kind"] == "exists")
    shadow = records["shadow"]["goal"]
    conjunction = shadow["children"][0]
    inner = conjunction["children"][0]
    check("Shadowed variables have distinct binding references", inner["children"][0]["references"] == [inner["binder"]["id"]] and conjunction["children"][1]["references"] == [shadow["binder"]["id"]])
    check("Negation/disjunction/conjunction preserved", [n["kind"] for n in walk(records["connectives"]["goal"])] == ["or", "not", "atom", "and", "atom", "atom"])
    check("Unique existence retained", records["unique"]["goal"]["kind"] == "exists_unique")
    check("Local let retained", records["let"]["goal"]["kind"] == "let")
    expansion = records["unfold"]["goal"].get("expansion", {})
    check("Allowlisted definition expands one level without replacing original", records["unfold"]["goal"]["kind"] == "atom" and expansion.get("tree", {}).get("kind") == "and")
    check("Propositional typeclass remains a condition", records["instance"]["components"][1]["binder"]["role"] == "condition")
    uni = records["unicode"]["goal"]["source"]
    check("UTF-8/CRLF source mapping with non-BMP scalar name", path.read_bytes()[uni["start_byte"]:uni["end_byte"]].decode() == "α = α")
    all_ids_valid = True
    for d in records.values():
        ids = {c["binder"]["id"] for c in d["components"]}
        ids.update(n["binder"]["id"] for n in walk(d["goal"]) if "binder" in n)
        all_ids_valid &= all(set(n["references"]) <= ids for n in walk(d["goal"]))
    check("Every local reference resolves to a binder", all_ids_valid)
    check("ASSESS builder roundtrip", len(records) == len(FIXTURES))

    # Invalid elaboration must fail, not produce a successful placeholder tree.
    bad = out / "invalid.lean"
    bad.write_text('import FormalExport\n#formal_extract "bad" unfold [] : definitely_missing_identifier\n', encoding="utf-8")
    s, stdout = command([lean, "-j1", bad], ROOT, env, 300, out / "invalid")
    check("Invalid input fails explicitly", not s["timed_out"] and s["exit_code"] != 0 and "FORMAL_JSON:" not in stdout)
    save(out / "results.json", results)
    (out / "report.md").write_text("# 回归检查\n\n" + "\n".join(f"- {'PASS' if r['passed'] else 'FAIL'} — {r['check']}" for r in results) + "\n", encoding="utf-8")
    print(json.dumps({"passed": sum(r["passed"] for r in results), "total": len(results), "report": str(out / "report.md")}, ensure_ascii=False))
    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
