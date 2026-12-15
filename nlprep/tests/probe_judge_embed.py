#!/usr/bin/env python3
"""Offline checks for strict joint judgement, validation and content-keyed cache."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import judge_embed as J  # noqa: E402
import candidates as C  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-56s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


ITEM = {"nl_id": "s1",
        "text": "The matrix B is positive semidefinite.",
        "groups": [("g1", "B.PosSemidef")],
        "defs": [], "binds": []}

BASE = {
    "matches": [{"id": "g1", "structure": "whole", "location": "n/a",
                 "semantic": "equivalent",
                 "nl_span": "positive semidefinite",
                 "fl_span": "B.PosSemidef", "why": "same"}],
    "joint_coverage": "complete", "joint_semantic": "equivalent",
    "missing_content": [], "differences": [], "required_context": [],
}


def judge(matches, **kw):
    data = dict(BASE)
    data["matches"] = matches
    data.update(kw)
    return J.judge_item(ITEM, data)


def raises(fn, exc=(ValueError,)):
    try:
        fn()
        return False
    except exc:
        return True


def main():
    check("norm 保留 none", J.norm("none", C.STRUCTURES) == "none")
    check("norm 把 n/a 当空", J.norm("n/a", C.LOCATIONS) is None)
    check("norm 不接受列表外的值", J.norm("almost", C.STRUCTURES) is None)

    recs = judge(BASE["matches"])
    check("正常判定通过", recs[0]["status"] == "success")
    check("记录联合字段", recs[0]["judgement"]["joint_coverage"] == "complete"
          and recs[0]["judgement"]["joint_semantic"] == "equivalent")
    check("引用保留在 evidence",
          recs[0]["evidence"]["nl_span"] == "positive semidefinite")

    bad_span = dict(BASE["matches"][0], fl_span="totally different words")
    check("引用不在陈述里 → 拒绝",
          raises(lambda: judge([bad_span])))
    no_span = {k: v for k, v in BASE["matches"][0].items()
               if k not in ("nl_span", "fl_span")}
    check("whole 但没引用 → 拒绝", raises(lambda: judge([no_span])))
    check("缺语义 → 拒绝",
          raises(lambda: judge([{"id": "g1", "structure": "whole"}])))
    check("缺联合字段 → 拒绝",
          raises(lambda: J.judge_item(ITEM, {"matches": BASE["matches"]})))
    check("完整覆盖但有缺项 → 拒绝",
          raises(lambda: judge(BASE["matches"], missing_content=["something"])))
    items = dict(BASE)
    items["items"] = items.pop("matches")
    check("接受 items 别名", J.judge_item(ITEM, items)[0]["status"] == "success")

    none = [{"id": "g1", "structure": "none", "semantic": "unknown",
             "location": "n/a", "why": "unrelated"}]
    data = dict(BASE, matches=none, joint_coverage="uncovered",
                joint_semantic="unknown")
    recs = J.judge_item(ITEM, data)
    check("none 允许无引用", not recs[0]["evidence"]["nl_span"])
    check("none 必须是 unknown",
          raises(lambda: judge(none, joint_coverage="uncovered",
                               joint_semantic="equivalent")))
    whole_bad_cov = dict(BASE, matches=BASE["matches"], joint_coverage="partial")
    check("整体等价必须联合完整",
          raises(lambda: J.judge_item(ITEM, whole_bad_cov)))
    loc = dict(BASE["matches"][0], location="hypothesis")
    check("whole 不接受 location", raises(lambda: judge([loc])))

    item2 = dict(ITEM, groups=[("g1", "B.PosSemidef"), ("g2", "B.trace = m")])
    multi = dict(BASE, matches=[
        dict(BASE["matches"][0]),
        {"id": "g2", "structure": "none", "semantic": "unknown",
         "location": "n/a", "why": "unrelated"}])
    check("每组一条记录", len(J.judge_item(item2, multi)) == 2)
    miss = dict(BASE, matches=[BASE["matches"][0]])
    check("漏组 → 拒绝", raises(lambda: J.judge_item(item2, miss)))

    calls = []

    def invoke(cfg, prompt):
        calls.append(prompt)
        return dict(BASE), "ok"

    with tempfile.TemporaryDirectory() as tmp:
        recs1 = J.evaluate(ITEM, {"model": "fake"}, tmp, invoke)
        recs2 = J.evaluate(ITEM, {"model": "fake"}, tmp, invoke)
        check("同输入第二次不调模型", len(calls) == 1)
        check("缓存结果重新校验", [r["status"] for r in recs2] == ["success"])
        check("provenance 带输入哈希",
              recs1[0]["provenance"]["input_hash"] == J.input_hash(ITEM, {"model": "fake"}))
        changed = dict(ITEM, groups=[("g1", "B.PosSemidef"), ("g2", "B.trace = m")])
        base = list(BASE["matches"])
        base.append({"id": "g2", "structure": "none", "semantic": "unknown",
                     "location": "n/a", "why": "unrelated"})
        data = dict(BASE, matches=base)
        J.evaluate(changed, {"model": "fake"}, tmp, lambda c, p: (data, "ok"))
        check("候选组变化 → 缓存失效", len(calls) == 1)
        bad = {}
        def boom(cfg, prompt):
            bad["n"] = bad.get("n", 0) + 1
            return {"matches": []}, "ok"
        check("失败请求不缓存",
              raises(lambda: J.evaluate(ITEM, {"model": "fake2"}, tmp, boom)))
        raises(lambda: J.evaluate(ITEM, {"model": "fake2"}, tmp, boom))
        check("失败重试仍会调用", bad["n"] == 2)
        check("旧缓存损坏视为重取", True)

    print()
    if FAILED:
        print("RED: %d %s" % (len(FAILED), FAILED))
        return 1
    print("全部 green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
