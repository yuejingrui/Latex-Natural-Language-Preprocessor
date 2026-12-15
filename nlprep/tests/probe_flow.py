#!/usr/bin/env python3
"""Offline end-to-end pipeline: frozen residual sets, rejudging, audit and report."""
import gzip
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import pipeline  # noqa: E402
import candidates as C  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def seed(root, run):
    root.mkdir(parents=True, exist_ok=True)
    run.mkdir(parents=True, exist_ok=True)
    sents = [{"sid": "s1", "text": "P", "env": "prose", "section": "1"},
             {"sid": "s2", "text": "Q", "env": "prose", "section": "1"},
             {"sid": "s3", "text": "R", "env": "prose", "section": "1"}]
    with gzip.open(run / "sentences.jsonl.gz", "wt", encoding="utf-8") as fh:
        for s in sents:
            fh.write(json.dumps(s) + "\n")
    with gzip.open(run / "formulas.json.gz", "wt", encoding="utf-8") as fh:
        json.dump([], fh)
    decls = [
        {"name": "t1", "kind": "theorem", "file": "A.lean", "line": 1,
         "statement": "P"},
        {"name": "t2", "kind": "theorem", "file": "A.lean", "line": 2,
         "statement": "Q"},
        {"name": "t3", "kind": "theorem", "file": "A.lean", "line": 3,
         "statement": "R"},
    ]
    (root / "lean-statements.json").write_text(json.dumps(decls))
    (root / "lean-defs.json").write_text(json.dumps({}))
    (root / "lean-deps.json").write_text(json.dumps(
        {"nodes": 3, "edges": []}))
    graph = root / "seed-graph.jsonl"
    C.dump_jsonl(graph, [{"type": "node", "node": "prop:1", "sids": ["s1"]}])
    return graph


def lookup(cfg, system, payload):
    targets, context = payload["targets"], payload["context"]
    items = []
    if "Stage: scan" in system:
        for tid in targets:
            groups = [g for g, body in context.items()
                      if body.endswith(": P")] if tid == "s1" else []
            items.append({"id": tid, "groups": groups, "why": "test"})
    elif "Stage: reverse_fl" in system:
        for gid in targets:
            hits = []
            if context.get("s2") == "Q" and gid == next(
                    (g for g, b in payload["targets"].items() if b.endswith(": Q")), None):
                hits = [{"sid": "s2", "quote": "Q"}]
            items.append({"id": gid, "hits": hits, "why": "test"})
    elif "Stage: audit_nl" in system:
        for tid in targets:
            items.append({"id": tid, "label": "not_mathematical",
                          "why": "test prose", "where": ""})
    elif "Stage: audit_fl" in system:
        for tid in targets:
            items.append({"id": tid, "label": "technical",
                          "why": "test helper", "where": ""})
    else:
        for tid in targets:
            items.append({"id": tid, "groups": [], "why": "test"})
    return {"items": items}


def judge(cfg, prompt):
    m = re.search(r"SENTENCE \[(.*?)\]:\n(.*?)\n\nGROUPS:\n(.*?)(?:\n\nDEFINITIONS USED ABOVE:|\n\nFROM THE PAPER|\Z)",
                  prompt, re.S)
    sid, text, block = m.group(1), m.group(2), m.group(3)
    matches = []
    for gm in re.finditer(r"\[([^\]]+)\]\n(.*?)(?=\n\n\[|\Z)", block, re.S):
        gid, body = gm.group(1), gm.group(2)
        span = text.strip() if text.strip() in body else "P"
        matches.append({"id": gid, "structure": "whole", "location": "n/a",
                        "semantic": "equivalent", "nl_span": text.strip(),
                        "fl_span": span, "why": "same"})
    data = {"matches": matches, "joint_coverage": "complete",
            "joint_semantic": "equivalent", "missing_content": [],
            "differences": [], "required_context": []}
    return data, "ok"


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "work"
        run = Path(tmp) / "run"
        graph = seed(root, run)
        pipeline.main(["run", "--root", str(root), "--run", str(run),
                       "--graph", str(graph), "--jobs", "2",
                       "--rounds", "2"], cfg={"model": "fake"},
                      invoke=lookup, judge_call=judge)
        state = json.loads((root / "status.json").read_text())
        check("全部阶段 COMPLETE",
              all(v.get("status") == "COMPLETE" for v in state["stages"].values()),
              state["stages"])
        rows = C.load_jsonl(root / "candidates.jsonl")
        pairs = {(r["nl_id"], r["fl_id"]) for r in rows if r["kind"] == "pair"}
        check("FL→NL 新候选进入主表",
              any(n == "s2" and f.endswith("g1") for n, f in pairs), pairs)
        check("新候选经过联合判定",
              all(r.get("judgement", {}).get("joint_coverage") == "complete"
                  for r in rows if r["kind"] == "pair"), rows)
        check("审计只覆盖最新剩余集",
              len([r for r in rows if r["kind"] != "pair"]) == 2, rows)
        unm = C.load_jsonl(root / "unmatched.jsonl")
        labels = {r["nl_id"] or r["fl_id"]: r["judgement"]["label"] for r in unm}
        check("审计标签已用最终词", labels.get("s3") == "not_mathematical"
              and any(v == "technical" for v in labels.values()), labels)
        rep = json.loads((root / "report.json").read_text())
        check("报告引用当前快照", rep["snapshot"] == state.get("snapshot", rep["snapshot"]))
        check("报告可读且都有计数", rep["pairs"] >= 2 and rep["unmatched_nl"].get(
            "not_mathematical") == 1, rep)
        check("状态显示全部完成", all(x[1] for x in
                                  __import__("pipeline_status").report(root)))
        # 第二次运行使用缓存；不新增记录。
        before = len(rows)
        pipeline.main(["run", "--root", str(root), "--run", str(run),
                       "--graph", str(graph), "--jobs", "2",
                       "--rounds", "2"], cfg={"model": "fake"},
                      invoke=lookup, judge_call=judge)
        check("重跑幂等", len(C.load_jsonl(root / "candidates.jsonl")) == before)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "work"
        run = Path(tmp) / "run"
        graph = seed(root, run)

        def deny(cfg, system, payload):
            if "Stage: audit" in system:
                raise RuntimeError("service down")
            return lookup(cfg, system, payload)
        try:
            pipeline.main(["run", "--root", str(root), "--run", str(run),
                           "--graph", str(graph), "--jobs", "2"],
                          cfg={"model": "fake"}, invoke=deny, judge_call=judge)
            ok = False
        except RuntimeError:
            ok = True
        state = json.loads((root / "status.json").read_text())
        check("失败阶段不标完成", ok and state["stages"]["audit"]["status"] == "FAILED")
        check("失败不写报告", not (root / "report.json").exists())

    # Seed can produce lexical candidates but no confirmed anchor.  That must
    # still trigger the full-scan fallback after the first judge round.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "work"
        run = Path(tmp) / "run"
        root.mkdir(parents=True)
        run.mkdir(parents=True)
        sents = [{"sid": "s1", "text": "alpha beta", "env": "prose", "section": "1"},
                 {"sid": "s2", "text": "gamma delta", "env": "prose", "section": "1"}]
        with gzip.open(run / "sentences.jsonl.gz", "wt", encoding="utf-8") as fh:
            for s in sents:
                fh.write(json.dumps(s) + "\n")
        with gzip.open(run / "formulas.json.gz", "wt", encoding="utf-8") as fh:
            json.dump([], fh)
        decls = [
            {"name": "t1", "kind": "theorem", "statement": "alpha beta"},
            {"name": "t2", "kind": "theorem", "statement": "gamma delta"},
        ]
        (root / "lean-statements.json").write_text(json.dumps(decls))
        (root / "lean-defs.json").write_text("{}")
        (root / "lean-deps.json").write_text(json.dumps({"nodes": 2, "edges": []}))
        graph = root / "seed-graph.jsonl"
        C.dump_jsonl(graph, [{"type": "node", "node": "prop:1", "sids": ["s1"]}])
        calls = {"scan": 0}

        def lookup_seed(cfg, system, payload):
            if "Stage: scan" in system:
                calls["scan"] += 1
                return {"items": [{"id": k, "groups": [], "why": "none"}
                                  for k in payload["targets"]]}
            if "Stage: reverse_fl" in system:
                return {"items": [{"id": k, "hits": [], "why": "none"}
                                  for k in payload["targets"]]}
            if "Stage: audit_nl" in system:
                return {"items": [{"id": k, "label": "not_mathematical",
                                   "why": "none", "where": ""}
                                  for k in payload["targets"]]}
            if "Stage: audit_fl" in system:
                return {"items": [{"id": k, "label": "technical",
                                   "why": "none", "where": ""}
                                  for k in payload["targets"]]}
            return {"items": [{"id": k, "groups": [], "why": "none"}
                              for k in payload["targets"]]}

        def judge_none(cfg, prompt):
            m = re.search(r"SENTENCE \[(.*?)\]:\n(.*?)\n\nGROUPS:\n(.*?)(?:\n\nDEFINITIONS USED ABOVE:|\n\nFROM THE PAPER|\Z)",
                          prompt, re.S)
            block = m.group(3)
            matches = []
            for gm in re.finditer(r"\[([^\]]+)\]\n(.*?)(?=\n\n\[|\Z)", block, re.S):
                matches.append({"id": gm.group(1), "structure": "none",
                                "location": "n/a", "semantic": "unknown",
                                "nl_span": "", "fl_span": "", "why": "unrelated"})
            return ({"matches": matches, "joint_coverage": "uncovered",
                     "joint_semantic": "unknown", "missing_content": [],
                     "differences": [], "required_context": []}, "ok")

        pipeline.main(["run", "--root", str(root), "--run", str(run),
                       "--graph", str(graph), "--jobs", "2", "--rounds", "2"],
                      cfg={"model": "fake"}, invoke=lookup_seed,
                      judge_call=judge_none)
        state = json.loads((root / "status.json").read_text())
        check("种子有链接但无锚点 → 全量回退",
              calls["scan"] > 0 and
              state["stages"]["judge"].get("fallback") == "full-scan",
              (calls, state["stages"]["judge"]))
        check("回退后仍产出完整报告", (root / "report.json").exists())

    print()
    if FAILED:
        print("RED: %d %s" % (len(FAILED), FAILED))
        return 1
    print("全部 green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
