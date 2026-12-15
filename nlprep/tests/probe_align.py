#!/usr/bin/env python3
"""Probe pair_align.py: grouping, label parsing, retirement, candidate building."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import pair_align as pa  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def main():
    # 名字亲和度：同族要归到一起，不同定理不能混
    check("前缀包含算同族",
          pa.name_affinity("opNorm_matrixCombo_le", "opNorm_matrixCombo_le_sqrt"))
    check("前三段相同算同族",
          pa.name_affinity("hasQuadSolution_trace_of_exists_orthonormalBasis_le",
                           "hasQuadSolution_trace_of_forall_orthonormalBasis_le"))
    check("命名空间不影响同族",
          pa.name_affinity(
              "IsFrobeniusOrthonormal.hasQuadSolution_trace_of_norm_sum_sq_le",
              "hasQuadSolution_trace_of_exists_orthonormalBasis_le"))
    check("只共享两段不算同族（不同定理）",
          not pa.name_affinity("exists_eta_hasNonzeroQuadSolution",
                               "exists_eta_hasQuadSolution_trace"))
    check("无关名字不算同族",
          not pa.name_affinity("quadEval_eq_dotProduct_mulVec",
                               "trace_mul_vecMulVec_self"))

    decls = [
        {"name": "th_a", "statement": "{f : ℂ → ℂ} (h : IsOpen Ω) : f = g"},
        {"name": "th_a_of_forall", "statement": "{f : ℂ → ℂ} (h : IsOpen Ω) : f = g"},
        {"name": "other_thing", "statement": "∃ x, x ≠ 0"},
    ]
    groups = pa.group_declarations(decls, 0.6)
    member = {m: g["group"] for g in groups for m in g["members"]}
    check("同族声明归入一组", member["th_a"] == member["th_a_of_forall"])
    check("无关声明独立成组", member["other_thing"] != member["th_a"])

    # 标签解析
    check("parse_label 原样", pa.parse_label("fl_weaker") == "fl_weaker")
    check("parse_label 大小写", pa.parse_label("FL_STRONGER") == "fl_stronger")
    check("parse_label 别名", pa.parse_label("weaker") == "fl_weaker")
    check("parse_label 破折号", pa.parse_label("fl-weaker") == "fl_weaker")
    check("parse_label 认不出返回 None", pa.parse_label("maybe") is None)

    # 退役规则
    groups = [{"group": "g0", "members": ["d1", "d2"]},
              {"group": "g1", "members": ["d3"]}]
    pairs = [{"sid": "s1", "decl": "d1", "label": "equivalent"},
             {"sid": "s1", "decl": "d2", "label": "equivalent"},
             {"sid": "s2", "decl": "d3", "label": "equivalent"}]
    claimed, retired = pa.retire(pairs, groups)
    check("完全匹配的声明被认领", set(claimed) == {"d1", "d2", "d3"})
    check("组内全覆盖的语句可退役", set(retired) == {"s1", "s2"})

    pairs2 = [{"sid": "s1", "decl": "d1", "label": "equivalent"}]   # g0 只覆盖一半
    claimed2, retired2 = pa.retire(pairs2, groups)
    check("组内只覆盖一半时语句不退役", retired2 == [],
          "retired=%s" % retired2)

    pairs3 = [{"sid": "s1", "decl": "d1", "label": "equivalent"},
              {"sid": "s1", "decl": "d2", "label": "fl_weaker"}]
    claimed3, retired3 = pa.retire(pairs3, groups)
    check("有 fl_weaker 时语句不退役", retired3 == [])

    pairs4 = [{"sid": "s1", "decl": "d1", "label": "fl_stronger"},
              {"sid": "s1", "decl": "d2", "label": "equivalent"}]
    claimed4, retired4 = pa.retire(pairs4, groups)
    check("fl_stronger 也算覆盖", retired4 == ["s1"])

    pairs5 = [{"sid": "s1", "decl": "d1", "label": "none"}]
    claimed5, retired5 = pa.retire(pairs5, groups)
    check("none 不认领声明", claimed5 == [])

    # 候选构造：去重、保留来源
    audit = [{"sid": "s1", "verdict": "has-counterpart", "lean": "d1"},
             {"sid": "s1", "verdict": "has-counterpart", "lean": "d1"},
             {"sid": "s2", "verdict": "needs-human", "lean": ""}]
    cand = pa.build_candidates(audit, seeds=[("s3", "d3")])
    check("候选去重", len(cand) == 2, "cand=%s" % cand)
    check("候选来源标对",
          {c["from"] for c in cand} == {"scan", "seed"})

    # 每批落盘与续跑：给出 done 集合时不该再问模型
    class NoModel:
        pass
    decls_ids = [{"name": "d1", "statement": "x = y"}]
    pairs = [{"sid": "s1", "decl": "d1", "from": "scan"}]
    got = pa.judge_pairs(pairs, {"s1": "text"}, decls_ids, {},
                         done={("s1", "d1")})
    check("已判过的对不再重复问", got == [], "got=%s" % got)

    import io as _io
    sink = _io.StringIO()
    got2 = pa.judge_pairs([], {"": ""}, decls_ids, {}, sink=sink)
    check("没有待判时 sink 不写东西", got2 == [] and sink.getvalue() == "")

    print()
    if FAILED:
        print("RED: %d %s" % (len(FAILED), FAILED))
        return 1
    print("全部 green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
