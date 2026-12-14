"""Semantic-boundary regression tests and audit of all generated letter views."""
import copy
import datetime as dt
import json
from pathlib import Path
import sys
import uuid

from conclusion_split import Splitter, canonical, letter, walk

ROOT = Path(__file__).resolve().parent


def atom(name, ref=None, fingerprint=None):
    n = {"kind": "atom", "expr": name, "references": [] if ref is None else [ref], "children": []}
    if fingerprint:
        n["elaborated_expr_hash"] = fingerprint
    return n


def op(kind, *children):
    return {"kind": kind, "children": list(children)}


def quant(kind, name, body):
    return {"kind": kind, "binder": {"id": name + "-binder", "name": name, "type": "Nat"}, "children": [body]}


def annotate(n, path="goal"):
    n["id"] = path
    n.setdefault("expr", n["kind"])
    for i, c in enumerate(n.get("children", [])):
        annotate(c, path + f".{i}")
    return n


def project(n):
    return Splitter({"id": "test", "components": []}, annotate(copy.deepcopy(n)), "original").build()


def main():
    checks = []
    def check(name, ok):
        checks.append({"check": name, "passed": bool(ok)})

    p = project(op("and", atom("a"), op("and", atom("b"), atom("c"))))
    check("Associative conjunction flattens", p["formula"] == "and(A, B, C)")
    p = project(op("implies", atom("a"), op("implies", atom("b"), atom("c"))))
    check("Curried premises form joint antecedent", p["formula"] == "implies(and(A, B), C)")
    check("Premise/result roles", [b["role"] for b in p["blocks"]] == ["condition", "condition", "conclusion"])
    p = project(op("implies", atom("a"), quant("forall", "x", op("implies", atom("b"), atom("c")))))
    check("No moving conditions across quantifier", p["formula"] == "implies(A, B)" and p["blocks"][1]["body_formula"] == "implies(C, D)")
    check("Local within retained", p["relations"][0]["within"] == "B" and p["relations"][-1]["within"] is None)
    p = project(quant("exists", "x", quant("exists", "y", atom("p"))))
    check("Adjacent exists heads group with ordered bindings", len(p["blocks"][0]["binders"]) == 2 and p["relations"][0]["kind"] is None)
    p = project(quant("exists_unique", "x", quant("exists_unique", "y", atom("p"))))
    check("Nested unique existence is not merged", len(p["blocks"]) == 3 and len(p["blocks"][0]["binders"]) == 1)
    p = project(op("or", op("not", atom("a")), op("and", atom("b"), atom("c"))))
    check("Mixed connectives/negation preserved", p["formula"] == "or(not(A), and(B, C))")
    p = project(op("and", atom("same", fingerprint="one"), atom("same", fingerprint="two")))
    check("Same printed text with different Expr does not merge", len(p["blocks"]) == 2)
    p = project(op("and", atom("same", fingerprint="one"), atom("same", fingerprint="one")))
    check("Same Expr same scope reuses letter and retains occurrences", p["formula"] == "and(A, A)" and len(p["blocks"][0]["occurrences"]) == 2)
    p = project(op("and", quant("exists", "x", atom("same", "x-binder", "one")), quant("exists", "y", atom("same", "y-binder", "one"))))
    check("Distinct bound variables remain distinct", len([b for b in p["blocks"] if b["kind"] == "atom"]) == 2)
    p = project(op("implies", atom("same", fingerprint="one"), atom("same", fingerprint="one")))
    check("Same content in premise and conclusion retains roles", len(p["blocks"]) == 2)
    check("Labels beyond Z", [letter(i) for i in (0, 25, 26, 51, 52)] == ["A", "Z", "AA", "AZ", "BA"])
    p = project(quant("forall", "x", quant("exists", "y", atom("p"))))
    check("Different quantifier order remains nested", p["blocks"][0]["kind"] == "forall" and p["blocks"][1]["kind"] == "exists")
    let = quant("let", "x", atom("p")); let["value"] = "1"
    p = project(let)
    check("Let definition retained", p["blocks"][0]["value"] == "1")

    run = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(json.loads(
        (ROOT / "latest.json").read_text(encoding="utf-8"))["run"])
    manifests = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    check("Successful extraction", manifests["status"] == "success" and bool(manifests["cases"]))
    for case in manifests["cases"]:
        for dirname in ("conclusion", "conclusion_expanded"):
            folder = run / case["id"] / dirname
            if dirname == "conclusion_expanded" and not folder.exists():
                continue
            view = json.loads((folder / "conclusion.json").read_text(encoding="utf-8"))
            check(case["id"] + " " + dirname + " projection checks", all(view["validation"][k] for k in
                  ("all_nodes_covered", "within_consistent", "normalized_structural_roundtrip")))
            valid = True
            for block in view["blocks"]:
                saved = json.loads((folder / "subtrees" / (block["id"] + ".json")).read_text(encoding="utf-8"))
                valid &= saved == block and saved["subtree"]["id"] == saved["subtree_node_id"]
                valid &= (folder / "subtrees" / (block["id"] + ".md")).is_file()
            check(case["id"] + " " + dirname + " query files match subtrees", valid)
    p = project(op("and", op("iff", atom("a"), atom("b", fingerprint="key")),
                   op("iff", atom("b", fingerprint="key"), atom("c"))))
    check("Adjacent equivalences reuse the shared member", p["formula"] == "and(iff(A, B), iff(B, C))")
    p = project(op("iff", atom("a"), quant("forall", "s", op("implies", atom("b"), atom("c")))))
    check("Quantified implication retains local premise", p["formula"] == "iff(A, B)" and p["blocks"][1]["body_formula"] == "implies(C, D)")
    stamp = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y%m%d-%H%M%S")
    out = ROOT / "test-runs" / (stamp + "-split-" + uuid.uuid4().hex[:6])
    out.mkdir(parents=True)
    result = {"passed": sum(c["passed"] for c in checks), "total": len(checks), "run": str(run), "checks": checks}
    (out / "results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "report.md").write_text(f"# 结论切分回归与输出检查\n\n通过 {result['passed']}/{result['total']} 项。\n\n" +
        "\n".join(f"- {'PASS' if c['passed'] else 'FAIL'} — {c['check']}" for c in checks), encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "total": result["total"], "report": str(out / "report.md")}, ensure_ascii=False))
    if result["passed"] != result["total"]:
        print(json.dumps([c for c in checks if not c["passed"]]))
    return 0 if result["passed"] == result["total"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
