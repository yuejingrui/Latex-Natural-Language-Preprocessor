#!/usr/bin/env python3
"""Probe pipeline_status.py: stage detection, JSON array loading, dedupe."""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import pipeline_status as PS  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def write(path, rows):
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def stage(rows, key):
    for s, ok, d, n in rows:
        if key in s:
            return ok, d
    return None, None


def main():
    with tempfile.TemporaryDirectory() as tmp:
        json.dump([{"name": "t", "statement": "x = y"}],
                  open(os.path.join(tmp, "lean-statements.json"), "w",
                       encoding="utf-8"))
        json.dump({"d": {"name": "d", "kind": "def", "body": "def d := 1"}},
                  open(os.path.join(tmp, "lean-defs.json"), "w",
                       encoding="utf-8"))
        write(os.path.join(tmp, "bindings.jsonl"),
              [{"id": "b1", "kind": "definition"}])
        json.dump({"groups": [{"group": "g1", "members": ["t"]}]},
                  open(os.path.join(tmp, "align-plan.json"), "w",
                       encoding="utf-8"))
        rows = PS.report(tmp)
        ok, d = stage(rows, "1 提取")
        check("提取读到 JSON 数组", ok and "1、定义 1" in d, d)

        write(os.path.join(tmp, "groups-grp1.jsonl"),
              [{"sid": "s1", "groups": ["g1"], "text": "a"},
               {"sid": "s2", "groups": [], "text": "b"}])
        rows = PS.report(tmp)
        ok, d = stage(rows, "3 第一级扫描")
        check("扫描计数正确", ok and "2 句：配上 1" in d, d)

        write(os.path.join(tmp, "groups-part0.jsonl"),
              [{"sid": "s1", "groups": ["g1"]}])
        ok, d = stage(PS.report(tmp), "3 第一级扫描")
        check("不重复计备份文件", "2 句" in d, d)

        ok, d = stage(PS.report(tmp), "7 NL 未匹配审计")
        check("缺 NL 审计 → TODO", ok is False, d)

        write(os.path.join(tmp, "unmatched-nl-0of1.jsonl"),
              [{"id": "s2", "label": "candidate-miss", "status": "ok"}])
        write(os.path.join(tmp, "unmatched-fl-0of1.jsonl"),
              [{"id": "g1", "label": "technical", "status": "ok"}])
        rows = PS.report(tmp)
        check("NL 审计齐 → OK", stage(rows, "7 NL 未匹配审计")[0] is True)
        check("FL 审计齐 → OK", stage(rows, "7 FL 未匹配审计")[0] is True)

        ok, d = stage(rows, "6 双向补匹配")
        check("缺补匹配 → TODO", ok is False, d)

        # 图形与依赖
        ok, d = stage(rows, "2 图")
        check("缺图 → TODO", ok is False, d)
        write(os.path.join(tmp, "lean-deps.json"),
              [{"nodes": 1, "edges": [{"from": "a", "to": "t"}]}])
        write(os.path.join(tmp, "nl-graph.jsonl"),
              [{"type": "node", "node": "p1"}])
        ok, d = stage(PS.report(tmp), "2 图")
        check("图齐 → OK", ok is True and "Lean 引用边 1" in d, d)

        ok, d = stage(rows, "8 报告")
        check("缺报告 → TODO", ok is False, d)

    print()
    if FAILED:
        print("RED: %d %s" % (len(FAILED), FAILED))
        return 1
    print("全部 green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
