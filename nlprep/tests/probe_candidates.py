#!/usr/bin/env python3
"""Probe candidates.py and merge_candidates.py."""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import candidates as C  # noqa: E402
import merge_candidates as M  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-56s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def write(path, rows):
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def main():
    # 记录格式
    r = C.record("s1", "g1", "scan")
    check("record 填齐字段", set(r) == set(C.FIELDS), sorted(r))
    check("默认 status 是 success", r["status"] == "success")
    try:
        C.record("s1", "g1", "scan", status="done")
        ok = False
    except ValueError:
        ok = True
    check("非法 status 直接报错", ok)
    check("stage 决定版本号",
          C.record("s", "g", "judge-pair")["provenance"]["version"]
          > C.record("s", "g", "scan")["provenance"]["version"])

    # 合并：同键保留历史，成功压过失败
    store = {}
    C.merge(store, [C.record("s1", "g1", "scan", status="request_failed")])
    C.merge(store, [C.record("s1", "g1", "scan", judgement={"semantic": "equivalent"})])
    check("两次尝试都留在历史里", len(store[("s1", "g1")]["history"]) == 2)
    check("当前记录取成功的那次",
          C.current(store[("s1", "g1")])["status"] == "success")

    store2 = {}
    C.merge(store2, [C.record("s1", "g1", "scan",
                              judgement={"semantic": "equivalent"})])
    C.merge(store2, [C.record("s1", "g1", "scan", status="request_failed")])
    check("失败不覆盖已有成功",
          C.current(store2[("s1", "g1")])["status"] == "success")

    store3 = {}
    C.merge(store3, [C.record("s1", "g1", "scan", status="request_failed")])
    check("只有失败时当前就是失败", C.current(store3[("s1", "g1")])["status"]
          == "request_failed")
    check("失败键进入待重跑", C.pending(store3) == [("s1", "g1")])

    # 幂等
    recs = [C.record("s1", "g1", "scan"), C.record("s2", "g2", "scan")]
    a, b = {}, {}
    C.merge(a, recs)
    C.merge(b, recs)
    C.merge(b, recs)
    check("重复合并结果不变",
          [(x["nl_id"], x["fl_id"]) for x in C.rows(a)]
          == [(x["nl_id"], x["fl_id"]) for x in C.rows(b)])
    check("重复合并不重复历史",
          len(b[("s1", "g1")]["history"]) == 1)

    # 后期阶段压过早期阶段
    store4 = {}
    C.merge(store4, [C.record("s1", "g1", "scan",
                              judgement={"semantic": "fl_weaker"})])
    C.merge(store4, [C.record("s1", "g1", "judge-embed",
                              judgement={"semantic": "equivalent"})])
    check("后期阶段胜出",
          C.current(store4[("s1", "g1")])["judgement"]["semantic"] == "equivalent")
    check("早期判定仍在历史里",
          any(x["judgement"].get("semantic") == "fl_weaker"
              for x in store4[("s1", "g1")]["history"]))

    # 记录类型：配对 / 节点 / 片段证据
    check("句与组是配对",
          C.kind(C.record("s1", "g1", "scan")) == "pair")
    check("只有 fl 是 FL 节点",
          C.kind(C.record("", "g1", "audit-fl")) == "node-fl")
    check("只有 nl 是 NL 节点",
          C.kind(C.record("s1", "", "audit-nl")) == "node-nl")
    check("frag 前缀是片段证据",
          C.kind(C.record("frag:c0.0", "g1", "verify")) == "evidence")
    main, ev = C.split([C.record("s1", "g1", "scan"),
                        C.record("frag:c0.0", "g1", "verify")])
    check("split 把证据分出去", len(main) == 1 and len(ev) == 1)

    # 声明映射到组
    d2g = {"declA": "g7"}
    check("已知声明映射到组", M.gid("declA", d2g) == "g7")
    check("未知声明单独成键", M.gid("declB", d2g) == "decl:declB")

    # 适配器：端到端
    with tempfile.TemporaryDirectory() as tmp:
        write(os.path.join(tmp, "groups-grp1.jsonl"),
              [{"sid": "s1", "groups": ["g1", "g2"], "decls": ["a", "b"],
                "why": "w", "text": "t"}])
        write(os.path.join(tmp, "candidates-grp1.jsonl"),
              [{"sid": "s1", "verdict": "has-counterpart", "lean": "a"}])
        write(os.path.join(tmp, "align-labelled.jsonl"),
              [{"sid": "s1", "decl": "a", "label": "fl_weaker", "why": "w",
                "quote": "q"}])
        write(os.path.join(tmp, "unmatched-nl-0of3.jsonl"),
              [{"id": "s9", "side": "nl", "status": "ok",
                "label": "candidate-miss", "why": "w", "where": "", "text": "t"}])
        write(os.path.join(tmp, "unmatched-fl-0of3.jsonl"),
              [{"id": "g9", "side": "fl", "status": "ok", "label": "technical",
                "why": "w", "text": "t"}])
        write(os.path.join(tmp, "corr1-0of3.jsonl"),
              [{"task": "t-c0-p0-b0", "id": "g5", "chunk": 0, "piece": 0,
                "status": "ok", "verdict": "stated", "quote": "q", "why": "w"}])
        write(os.path.join(tmp, "corr2-0of4.jsonl"),
              [{"task": "s0-b0", "id": "s9", "slice": 0, "status": "ok",
                "groups": ["g5"], "why": "w"}])
        # 计划文件是单个 JSON 对象，不是 JSONL
        with open(os.path.join(tmp, "align-plan.json"), "w",
                  encoding="utf-8") as fh:
            json.dump({"groups": [{"group": "g5", "members": ["a"]}]}, fh)
        out = os.path.join(tmp, "candidates.jsonl")
        M.main(["--root", tmp, "--out", out])
        rows = C.load_jsonl(out)
        keys = {(r["nl_id"], r["fl_id"]) for r in rows}
        check("scan 的每个组都成为一条", ("s1", "g1") in keys and ("s1", "g2") in keys)
        check("声明被映射到组", ("s1", "g5") in keys, sorted(keys)[:6])
        check("NL 节点记录保留", ("s9", "") in keys)
        check("FL 节点记录保留", ("", "g9") in keys)
        check("miss-lookup 成为配对", ("s9", "g5") in keys)
        judge = [r for r in rows if (r["nl_id"], r["fl_id"]) == ("s1", "g5")]
        got = judge[0]["judgement"].get("semantic") if judge else None
        check("第二级标签落在同一键上", got == "fl_weaker", got)
        check("合并后每个键只有一行",
              len(rows) == len({(r["nl_id"], r["fl_id"]) for r in rows}))
        check("主表里没有片段证据",
              all(r["kind"] != "evidence" for r in rows))
        ev_rows = C.load_jsonl(os.path.join(tmp, "evidence.jsonl"))
        check("片段证据落到 evidence.jsonl", len(ev_rows) == 1)
        check("证据记录带引用", ev_rows[0]["evidence"]["quote"] == "q")

    print()
    if FAILED:
        print("RED: %d %s" % (len(FAILED), FAILED))
        return 1
    print("全部 green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
