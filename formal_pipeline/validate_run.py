"""Audit a finished run against actual files and binding scopes."""
import collections
import json
from pathlib import Path
import sys

if __package__:
    from .run_pipeline import ROOT, save, sha, walk
    from .assess_adapter import reconstruct
else:
    from run_pipeline import ROOT, save, sha, walk
    from assess_adapter import reconstruct


def validate(run):
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    checks = []

    def check(name, ok):
        checks.append({"check": name, "passed": bool(ok)})

    check("Run succeeded", manifest["status"] == "success")
    emitted = [c["id"] for c in manifest["cases"]]
    check("All requested cases emitted", bool(emitted) and emitted == manifest.get("requested_ids", emitted)
          and all(c["status"] == "success" for c in manifest["cases"]))
    cache = {}
    counts = collections.Counter()
    for case in manifest["cases"]:
        if case["status"] != "success":
            continue
        folder = run / case["id"]
        d = json.loads((folder / "structure.json").read_text(encoding="utf-8"))
        projection = json.loads((folder / "conclusion/conclusion.json").read_text(encoding="utf-8"))
        check(case["id"] + " projection matches statement", d["id"] == projection["id"] == case["id"]
              and projection["formula"] == case["conclusion_formula"])
        path = Path(d["goal"]["source"]["file"])
        check(case["id"] + " source hash unchanged", sha(path) == d["source_file_sha256"])

        def source_ok(src):
            if src is None:
                return True
            if src["file"] not in cache:
                cache[src["file"]] = Path(src["file"]).read_bytes()
            actual = cache[src["file"]][src["start_byte"]:src["end_byte"]].decode("utf-8").replace("\r\n", "\n")
            return actual == src["text"]

        source_checks = []
        def all_sources(obj):
            if isinstance(obj, dict):
                if {"file", "start_byte", "end_byte", "text"} <= obj.keys():
                    source_checks.append(source_ok(obj))
                for v in obj.values():
                    all_sources(v)
            elif isinstance(obj, list):
                for v in obj:
                    all_sources(v)
        all_sources(d)
        syntax = json.loads((folder / "syntax.json").read_text(encoding="utf-8"))
        all_sources(syntax)
        check(case["id"] + " source byte ranges reproduce actual text", all(source_checks) and len(source_checks) > 0)

        def scoped(node, available):
            if not set(node["references"]) <= available:
                return False
            inside = available | ({node["binder"]["id"]} if "binder" in node else set())
            for i, c in enumerate(node.get("children", [])):
                scope = available if node["kind"] == "implies" and i == 0 else inside
                if not scoped(c, scope):
                    return False
            if "expansion" in node and not scoped(node["expansion"]["tree"], available):
                return False
            return True
        available = set()
        valid = True
        for c in d["components"]:
            valid &= scoped(c["type_tree"], available)
            available.add(c["binder"]["id"])
        valid &= scoped(d["goal"], available)
        check(case["id"] + " references respect binder scope", valid)
        check(case["id"] + " all outer components have source locations", all(c["source"] for c in d["components"]))
        opt = json.loads((folder / "assess_opt.json").read_text(encoding="utf-8"))
        meta = json.loads((folder / "assess_adapter.json").read_text(encoding="utf-8"))
        canonical = lambda s: "".join(c for c in s if not c.isspace() and c not in "()")
        check(case["id"] + " ASSESS slot tree token-order roundtrip", canonical(reconstruct(opt)) == canonical(meta["normalized_input"]))
        counts.update(n["source"]["precision"] for n in walk(d["goal"]))
    result = {"passed": sum(c["passed"] for c in checks), "total": len(checks),
              "source_precision_counts": dict(counts), "checks": checks}
    save(run / "validation.json", result)
    (run / "validation.md").write_text("# 输出核验\n\n" + f"通过 {result['passed']}/{result['total']} 项。\n\n"
        + "\n".join(f"- {'PASS' if c['passed'] else 'FAIL'} — {c['check']}" for c in checks)
        + "\n\n源码精度统计（不是逻辑判断准确率）：\n\n```json\n" + json.dumps(dict(counts), indent=2) + "\n```\n", encoding="utf-8")
    report_path = run / "report.md"
    body = report_path.read_text(encoding="utf-8").split("\n<!-- validation -->")[0]
    body += "\n<!-- validation -->\n\n## 输出核验\n\n"
    body += f"[核验报告](validation.md)：通过 **{result['passed']}/{result['total']}** 项。\n\n"
    body += "结论逻辑节点来源精度（包含定义展开；不是模型准确率）：\n\n"
    body += "| 精度 | 节点数 |\n|---|---:|\n" + "\n".join(f"| {k} | {v} |" for k, v in counts.items()) + "\n"
    report_path.write_text(body, encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "checks"}, ensure_ascii=False))
    return result["passed"] == result["total"]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(json.loads((ROOT / "latest.json").read_text(encoding="utf-8"))["run"])
    raise SystemExit(0 if validate(run) else 1)
