#!/usr/bin/env python3
"""Offline checks for the compiled-environment Lean extractor and its consumers."""
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import lean_env as E  # noqa: E402
import judge_embed as J  # noqa: E402
import flow_match as F  # noqa: E402
import pair_align as PA  # noqa: E402
import anchor_prop as A  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-58s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


def raw():
    P = "Papers.arxiv_XXXX"
    return {
        "backend": "lean-env", "prefix": P, "declarations": [
            {"full_name": P + ".HasQuadSolution", "kind": "defn", "internal": False,
             "type": "Q → Prop", "value": "fun Q => ∃ x, quadEval Q x = 0",
             "value_available": True, "type_deps": ["Eq", "Real"], "value_deps": ["quadEval"]},
            {"full_name": P + ".quadEval", "kind": "defn", "internal": False,
             "type": "Matrix → Vector → Real", "value": "fun Q x => xᵀ * Q * x",
             "value_available": True, "type_deps": [], "value_deps": ["Real"]},
            {"full_name": P + ".helper", "kind": "theorem", "internal": True,
             "type": "P", "value": "", "value_available": False,
             "type_deps": [], "value_deps": [P + ".quadEval"]},
            {"full_name": P + ".main", "kind": "theorem", "internal": False,
             "type": "HasQuadSolution Q", "value": "", "value_available": False,
             "type_deps": [P + ".HasQuadSolution"], "value_deps": [P + ".helper"]},
            {"full_name": P + ".other", "kind": "theorem", "internal": False,
             "type": "other", "value": "", "value_available": False,
             "type_deps": [], "value_deps": []},
            {"full_name": "_private.Papers.arxiv_XXXX.Mod.0." + P + ".priv",
             "kind": "theorem", "internal": True, "type": "p", "value": "",
             "value_available": False, "type_deps": [P + ".quadEval"], "value_deps": []},
            {"full_name": "_private.Papers.arxiv_XXXX.Mod.0." + P + ".main.match_1_1",
             "kind": "defn", "internal": True, "type": "p", "value": "",
             "value_available": False, "type_deps": [], "value_deps": []},
            {"full_name": P + ".main._proof_1", "kind": "theorem", "internal": True,
             "type": "p", "value": "", "value_available": False,
             "type_deps": [], "value_deps": []},
        ],
    }


def main():
    rows = E.normalize_declarations(raw())
    by = {r["full_name"].rsplit(".", 1)[-1]: r for r in rows}
    check("公共声明是目标", by["main"]["target"] and not by["main"]["internal"])
    check("internal 声明不是目标", not by["helper"]["target"])
    check("手写 private 声明是目标", by["priv"]["target"] and not by["priv"]["aux"])
    check("private 生成辅助声明不是目标",
          not by["match_1_1"]["target"] and by["match_1_1"]["aux"])
    check("公共辅助声明不是目标", not by["_proof_1"]["target"])
    stmts = E.public_statements(rows)
    check("lean-statements 含公共和手写 private 目标",
          {s["name"] for s in stmts} ==
          {"HasQuadSolution", "quadEval", "main", "other", "priv"}, stmts)
    check("statement 是 elaboration 类型", any(
        s["name"] == "main" and s["statement"] == "HasQuadSolution Q" for s in stmts))
    defs = E.definition_bodies(rows)
    qkey = next((k for k in defs if k.endswith(".quadEval")), None)
    check("定义体从 value 生成", qkey is not None and
          "xᵀ * Q * x" in defs[qkey]["body"])
    deps = E.build_outputs(raw())["lean-deps.json"]
    edges = {(e["from"], e["to"], e["kind"]) for e in deps["edges"]}
    P = "Papers.arxiv_XXXX"
    check("真实 type 依赖", (P + ".main", P + ".HasQuadSolution", "type") in edges, edges)
    check("private helper 后的 proof 依赖",
          (P + ".main", P + ".quadEval", "proof") in edges, edges)
    check("不在外部库之外造边", all(e["to"].startswith(P + ".") for e in deps["edges"]), edges)

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        E._write(root / "lean-env.json", raw())
        E._write(root / "lean-statements.json", stmts)
        plan = {"groups": [{"group": "g1", "members": ["main"]}]}
        E._write(root / "align-plan.json", plan)
        E._write(root / "lean-defs.json", defs)
        (root / "bindings.jsonl").write_text("", encoding="utf-8")
        got = J.definitions_for([("g1", "main")], defs, str(root),
                                {"g1": ["main"]})
        check("judge 使用真实依赖取定义",
              any("quadEval" in x or "HasQuadSolution" in x for x in got), got)
        # A statement word that merely shares a definition short name must not
        # pull the definition in: the old fallback did this.
        got2 = J.definitions_for([("g1", "quadEval")], defs, str(root),
                                 {"g1": ["other"]})
        check("不按短名字符串误取定义", got2 == [], got2)
        E._write(root / "lean-backend.json", {"backend": "source"})
        got3 = J.definitions_for([("g1", "quadEval")], defs, str(root),
                                 {"g1": ["other"]})
        check("源码后端时不混用旧环境定义", bool(got3), got3)

    # Project discovery from a nested source directory.
    with tempfile.TemporaryDirectory() as tmp:
        proj = Path(tmp) / "proj"
        (proj / "Papers" / "P").mkdir(parents=True)
        (proj / "lakefile.toml").write_text("")
        (proj / "Papers" / "P" / "A.lean").write_text("namespace Papers.arxiv_1\n")
        got = E._project_root(proj / "Papers" / "P")
        check("从包的源目录找到项目根", got.samefile(proj), (got, proj))
        mods = E._modules(proj)
        check("列出模块", mods == ["Papers.P.A"], mods)
        check("从源码找到命名空间", E._namespace_from_sources(proj, mods) ==
              "Papers.arxiv_1")
        check("输入不修改", raw()["prefix"] == "Papers.arxiv_XXXX")

    # Structural grouping: identical elaborated types group even when names and
    # surface tokens do not overlap; distinct types do not.
    decls = [
        {"name": "alpha", "kind": "theorem", "statement": "one two",
         "type_shape": "p(cP,cQ)", "value_shape": ""},
        {"name": "zeta", "kind": "theorem", "statement": "three four",
         "type_shape": "p(cP,cQ)", "value_shape": ""},
        {"name": "other", "kind": "theorem", "statement": "three four",
         "type_shape": "p(cP,cR)", "value_shape": ""},
    ]
    grp = PA.group_declarations(decls, 0.6)
    check("结构相同声明合并", any(set(g["members"]) == {"alpha", "zeta"} for g in grp), grp)
    check("结构不同不合并", all(set(g["members"]) != {"alpha", "other"} for g in grp), grp)

    # Full Lean names are the identity: equal short names in different namespaces
    # must not collapse during grouping or dependency mapping.
    same_short = [
        {"name": "same", "full_name": "Papers.arxiv_XXXX.A.same",
         "kind": "theorem", "statement": "alpha", "type_shape": "p(cA)"},
        {"name": "same", "full_name": "Papers.arxiv_XXXX.B.same",
         "kind": "theorem", "statement": "beta", "type_shape": "p(cB)"},
    ]
    grp = PA.group_declarations(same_short, 0.6)
    allm = {m for g in grp for m in g["members"]}
    check("重名短名按 full_name 区分",
          allm == {d["full_name"] for d in same_short}, grp)
    check("结构合并优先级在组上标记",
          {g.get("basis") for g in grp} <= {"singleton", "exact", "heuristic", "mixed"})

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        E._write(root / "align-plan.json", {"groups": [
            {"group": "g1", "members": ["Papers.arxiv_XXXX.priv"]},
            {"group": "g2", "members": ["Papers.arxiv_XXXX.main"]}]})
        E._write(root / "lean-deps.json", {"edges": [
            {"from": "Papers.arxiv_XXXX.priv", "to": "Papers.arxiv_XXXX.main",
             "kind": "proof", "scope": "paper"}]})
        member_of, members = A.groups_map(root)
        adj = A.lean_graph(root, member_of)
        check("private 全名依赖可传播",
              "g2" in adj["g1"] and "g1" in adj["g2"], (member_of, adj))

    # Different elaborated literals must not be re-merged by lexical similarity.
    bounded = [
        {"name": "bound_nat_le_10", "full_name": "Papers.arxiv_XXXX.A.bound_nat_le_10",
         "kind": "theorem", "statement": "∀ x : Nat, x ≤ 10",
         "type_shape": "p(cNat[],le(b0,n10))"},
        {"name": "bound_nat_le_20", "full_name": "Papers.arxiv_XXXX.A.bound_nat_le_20",
         "kind": "theorem", "statement": "∀ x : Nat, x ≤ 20",
         "type_shape": "p(cNat[],le(b0,n20))"},
    ]
    grp = PA.group_declarations(bounded, 0.6)
    check("结构不同的字面量不因词汇相似合并",
          len(grp) == 2 and all(len(g["members"]) == 1 for g in grp), grp)

    # Lexical seed: proposes by overlap, does not call the model, and returns 0
    # for very short labels so the pipeline can choose full-scan fallback.
    with tempfile.TemporaryDirectory() as tmp:
        m = object.__new__(F.Matching)
        m.root = Path(tmp)
        m.nl = {"prop:a": "alpha beta gamma"}
        m.fl = {"g1": "alpha gamma delta", "g2": "zeta eta theta"}
        m.proposals = {}
        from collections import defaultdict
        m.proposals = defaultdict(list)
        got = m.seed()
        check("种子按词重合提议", got["links"] >= 1 and
              any(k[0] == "prop:a" and k[1] == "g1" for k in m.proposals), got)
        m2 = object.__new__(F.Matching)
        m2.root = Path(tmp)
        m2.nl = {"prop:b": "P"}
        m2.fl = {"g1": "P"}
        m2.proposals = defaultdict(list)
        check("短文本无词项时返回零", m2.seed()["links"] == 0)

    print()
    if FAILED:
        print("RED: %d %s" % (len(FAILED), FAILED))
        return 1
    print("全部 green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
