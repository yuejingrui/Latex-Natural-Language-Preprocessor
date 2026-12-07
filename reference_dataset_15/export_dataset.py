"""Export the checked theorem declarations without inventing validation results."""
from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent

def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))

sources = [json.loads(s) for s in (ROOT / "data/source.jsonl").read_text(encoding="utf-8-sig").splitlines()]
notes = read_json("semantic_notes.json")
checks = {r["file"]: r for r in read_json("validation/results.json")}
hashes = {r["file"]: r["sha256"].lower() for r in read_json("validation/source_hashes.json")}
reviews_path = ROOT / "validation/independent_reviews.json"
reviews = read_json("validation/independent_reviews.json") if reviews_path.exists() else []
declarations = {}
for path in sorted((ROOT / "ReferenceDataset15").glob("*.lean")):
    rel = path.relative_to(ROOT).as_posix()
    assert checks[rel]["exit_code"] == 0, f"Not checked: {rel}"
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert digest == hashes[rel], f"Source changed after validation: {rel}"
    code = path.read_text(encoding="utf-8-sig")
    for m in re.finditer(r"(?m)^theorem (p\d{2}_\w+)\b", code):
        name = m.group(1)
        end = code.index("\n  sorry", m.start()) + len("\n  sorry")
        theorem = code[m.start():end]
        assert theorem.endswith(":= by\n  sorry")
        pid = name[:3]
        assert pid not in declarations
        declarations[pid] = {
            "lean_declaration": "ReferenceDataset15." + name,
            "lean_file": rel,
            "lean_line": code.count("\n", 0, m.start()) + 1,
            "lean_statement": theorem.rsplit(":= by", 1)[0].rstrip(),
            "lean_code": theorem,
            "source_sha256": digest,
        }

expected = [f"p{i:02}" for i in range(1, 16)]
assert [s["id"] for s in sources] == expected
assert sorted(declarations) == expected
rows = []
for source in sources:
    pid = source["id"]
    decl = declarations[pid]
    rows.append({
        "id": pid,
        "title": source["title"],
        "title_zh": notes[pid]["title_zh"],
        "source_text": source["text"],
        "source_transcription": source["source"],
        **decl,
        "context_files": ["审校约定.md", "semantic_notes.json", decl["lean_file"]],
        "semantic_notes": notes[pid]["notes"],
        "independent_review": [r for r in reviews if pid in r["ids"]],
        "proof_status": "open_explicit_sorry",
        "typecheck": {"lean_version": "4.36.0", "mathlib_version": "v4.36.0",
                      "exit_code": 0, "log": checks[decl["lean_file"]]["log"],
                      "meaning": "声明通过 elaboration；不代表证明完成或自动确认语义保真"},
    })

(ROOT / "data/dataset.jsonl").write_text(
    "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n", encoding="utf-8")

md = ["# 高级数学命题与 Lean 形式化：15 条参考数据", "",
      "版本：2026-12-07。全部陈述通过 Lean 4.36.0 / Mathlib v4.36.0 类型检查；证明仍为显式 `sorry`。",
      "", "每条代码依赖对应 Lean 文件中已展开的数学定义。请使用项目总入口或完整源文件，不能仅凭一个定理片段在空环境编译。",
      "", "约定和校正见 [审校约定](审校约定.md)，可复现步骤见 [README](README.md)。", ""]
for row in rows:
    md += [f"## {row['id']} — {row['title_zh']}", "", row["source_text"], "",
           f"源文件：[{row['lean_file']}]({row['lean_file']})；声明：`{row['lean_declaration']}`。", "",
           "```lean", row["lean_code"], "```", "", "语义核对：", ""]
    md += ["- " + note for note in row["semantic_notes"]]
    md += [""]
(ROOT / "命题与Lean形式化_15条.md").write_text("\n".join(md), encoding="utf-8")

report = {"records": len(rows), "ids": expected,
          "source_hashes_match_checked_files": True,
          "all_typechecks_exit_zero": True,
          "all_main_theorems_have_explicit_sorry": True}
(ROOT / "validation/dataset_checks.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print("Exported and cross-checked 15 records, theorem declarations, and source hashes.")
