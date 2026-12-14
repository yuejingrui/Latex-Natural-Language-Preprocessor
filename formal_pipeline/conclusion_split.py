"""Project formal conclusions into queryable letter blocks and r4-style relations.

This is a formal-side comparison view, not an NL annotation: no English sentence
boundaries or contiguous natural-language spans are invented. `within` records
block attachment; `scope` independently records Lean binding identities.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

LOGICAL = {"and", "or", "implies", "iff", "not"}
HEADS = {"forall", "exists", "exists_unique", "let"}


def letter(index):
    result = ""
    while index >= 0:
        result = chr(65 + index % 26) + result
        index = index // 26 - 1
    return result


def walk(node):
    yield node
    for child in node.get("children", []):
        yield from walk(child)


def canonical(node):
    """Only associative and/or flattening and implication currying are allowed."""
    kind = node["kind"]
    children = node.get("children", [])
    if kind in {"and", "or"}:
        parts = []
        for child in children:
            c = canonical(child)
            parts.extend(c[1] if c[0] == kind else [c])
        return [kind, parts]
    if kind == "implies":
        premises = []
        tail = node
        while tail["kind"] == "implies":
            p = canonical(tail["children"][0])
            premises.extend(p[1] if p[0] == "and" else [p])
            tail = tail["children"][1]
        return ["implies", ["and", premises], canonical(tail)]
    if kind in HEADS:
        b = node["binder"]
        return [kind, b["id"], b["type"], node.get("value"), canonical(children[0])]
    if kind in LOGICAL:
        return [kind, [canonical(c) for c in children]]
    return ["atom", node["expr"], node.get("references", [])]


class Splitter:
    def __init__(self, data, tree, view):
        self.data, self.tree, self.view = data, tree, view
        self.blocks, self.relations = [], []
        self.block_map, self.relation_map, self.atoms = {}, {}, {}
        self.claimed = set()
        self.outer = [c["binder"] for c in data.get("components", [])]

    def relation(self, kind, args, within, nodes=(), transform=None):
        rid = f"r{len(self.relations) + 1}"
        record = {"id": rid, "kind": kind, "args": args, "within": within,
                  "source_node_ids": [n["id"] for n in nodes]}
        if transform:
            record["transformation"] = transform
        self.relations.append(record)
        self.relation_map[rid] = record
        self.claimed.update(record["source_node_ids"])
        return rid

    def block(self, node, kind, role, within, scope, binders=()):
        bid = letter(len(self.blocks))
        record = {"id": bid, "role": role, "kind": kind, "text": node["expr"],
                  "within": within, "scope": [b["id"] for b in scope],
                  "scope_binders": copy.deepcopy(scope), "binders": copy.deepcopy(list(binders)),
                  "introduces_variable": bool(binders),
                  "subtree_node_id": node["id"], "source": node.get("source"),
                  "occurrences": [{"node_id": node["id"], "source": node.get("source")}],
                  "subtree": copy.deepcopy(node)}
        self.blocks.append(record)
        self.block_map[bid] = record
        return record

    def emit(self, node, within, scope, role="conclusion"):
        kind = node["kind"]
        if kind in {"and", "or"}:
            originals, terms = [], []
            def flatten(n):
                if n["kind"] == kind:
                    originals.append(n)
                    for c in n["children"]:
                        flatten(c)
                else:
                    terms.append(n)
            flatten(node)
            args = [self.emit(n, within, scope, role) for n in terms]
            return self.relation(kind, args, within, originals, "associative_flatten")
        if kind == "implies":
            premises, originals = [], []
            tail = node
            while tail["kind"] == "implies":
                originals.append(tail)
                premises.append(tail["children"][0])
                tail = tail["children"][1]
            # Merge nested conjunctive premises, but never cross a quantifier.
            flat = []
            def premise(n):
                if n["kind"] == "and":
                    originals.append(n)
                    for c in n["children"]:
                        premise(c)
                else:
                    flat.append(n)
            for p in premises:
                premise(p)
            args = [self.emit(p, within, scope, "condition") for p in flat]
            antecedent = args[0] if len(args) == 1 else self.relation("and", args, within, transform="joint_premises")
            consequent = self.emit(tail, within, scope, role)
            return self.relation("implies", [antecedent, consequent], within, originals, "curry_to_joint_premises")
        if kind in {"iff", "not"}:
            args = [self.emit(c, within, scope, role) for c in node["children"]]
            return self.relation(kind, args, within, [node])
        if kind in HEADS:
            # Group adjacent ∀ or ∃ binders in one head. Do not merge ∃!:
            # nested uniqueness is not an assertion of unique tuple existence.
            chain, tail = [node], node["children"][0]
            if kind in {"forall", "exists"}:
                while tail["kind"] == kind:
                    chain.append(tail)
                    tail = tail["children"][0]
            binders = [n["binder"] for n in chain]
            block = self.block(node, kind, role, within, scope, binders)
            block["head_node_ids"] = [n["id"] for n in chain]
            block["value"] = node.get("value")
            self.claimed.update(block["head_node_ids"])
            root = self.emit(tail, block["id"], scope + binders, role)
            block["body_root"] = root
            block["body_relation"] = (root if root in self.relation_map else
                                      self.relation(None, [root], block["id"]))
            return block["id"]
        if kind != "atom":
            raise ValueError(f"Unsupported conclusion node kind: {kind}")
        # Deduplicate the same expression only within the same binder scope,
        # attachment and role. All original occurrences remain queryable.
        # Pretty-printed text alone is not semantic evidence: hidden arguments
        # may differ. Reuse a letter only with identical raw elaborated Expr keys.
        key = (within, tuple(b["id"] for b in scope), role,
               node.get("elaborated_expr_hash", node["id"]), tuple(node.get("references", [])))
        self.claimed.add(node["id"])
        if key in self.atoms:
            bid = self.atoms[key]
            self.block_map[bid]["occurrences"].append({"node_id": node["id"], "source": node.get("source")})
            return bid
        block = self.block(node, "atom", role, within, scope)
        self.atoms[key] = block["id"]
        return block["id"]

    def formula(self, ref):
        if ref in self.block_map:
            return ref
        r = self.relation_map[ref]
        if r["kind"] is None:
            return self.formula(r["args"][0])
        return f"{r['kind']}({', '.join(self.formula(a) for a in r['args'])})"

    def restored(self, ref):
        if ref in self.block_map:
            b = self.block_map[ref]
            if b["kind"] == "atom":
                return copy.deepcopy(b["subtree"])
            body = self.restored(b["body_root"])
            for binder in reversed(b["binders"]):
                body = {"kind": b["kind"], "binder": binder, "value": b["value"], "children": [body]}
            return body
        r = self.relation_map[ref]
        if r["kind"] is None:
            return self.restored(r["args"][0])
        return {"kind": r["kind"], "children": [self.restored(a) for a in r["args"]]}

    def build(self):
        root = self.emit(self.tree, None, self.outer)
        for b in self.blocks:
            b["body_formula"] = self.formula(b["body_root"]) if "body_root" in b else None
        # Same within along relation->relation edges, as required by NL r4.
        seen = set(self.block_map)
        for r in self.relations:
            if not all(a in seen for a in r["args"]):
                raise ValueError("Forward/missing relation reference")
            for a in r["args"]:
                if a in self.relation_map and self.relation_map[a]["within"] != r["within"]:
                    raise ValueError("Inconsistent relation attachment")
            seen.add(r["id"])
        original_ids = {n["id"] for n in walk(self.tree)}
        if original_ids != self.claimed:
            raise ValueError(f"Uncovered original nodes: {original_ids - self.claimed}")
        if canonical(self.tree) != canonical(self.restored(root)):
            raise ValueError("Projection failed normalized structural roundtrip")
        return {"schema": "formal_conclusion_blocks.v1", "id": self.data["id"], "view": self.view,
                "root": root, "formula": self.formula(root),
                "external_components": copy.deepcopy(self.data.get("components", [])),
                "blocks": self.blocks, "relations": self.relations, "issues": [],
                "validation": {"all_nodes_covered": True, "within_consistent": True,
                               "normalized_structural_roundtrip": True, "source_node_count": len(original_ids)},
                "notes": ["Formal-side projection inspired by NL r4, not an NL sentence annotation.",
                          "Letters are local to this proposition and view; quantifier heads reference whole subtrees.",
                          "within is attachment; scope stores separate Lean binder identities.",
                          "Associative and/or flattening and joint-premise implication rewriting only; original subtrees retained."]}


def expanded_tree(tree):
    n = copy.deepcopy(tree)
    if "expansion" in n:
        return expanded_tree(n["expansion"]["tree"])
    n["children"] = [expanded_tree(c) for c in n.get("children", [])]
    return n


def head_text(b):
    quant = {"forall": "∀", "exists": "∃", "exists_unique": "∃!", "let": "let"}[b["kind"]]
    binders = ", ".join(f"{v['name']} : {v['type']}" for v in b["binders"])
    if b["kind"] == "let":
        binders += " := " + str(b["value"])
    return f"{quant} {binders}，{b['body_formula']}"


def markdown(view):
    lines = [f"# {view['id']} · 结论切分（{view['view']}）", "",
             "## 结论的字母表达", "", "```text", view["formula"], "```", "",
             "字母代表可查询的完整子树；量词头部的内部组成在下表继续展开。外层声明与假设仍保存在原报告。", "",
             "| 字母 | 角色 | 内容 / 内部结构 | 局部归属 | 子树 |", "|---|---|---|---|---|"]
    for b in view["blocks"]:
        text = head_text(b) if b["kind"] in HEADS else b["text"]
        text = " ".join(text.split()).replace("|", "&#124;")
        lines.append(f"| {b['id']} | {b['role']} | {text} | {b['within'] or '—'} | [{b['subtree_node_id']}](subtrees/{b['id']}.md) |")
    lines += ["", "## 块间关系", "", "| ID | kind | args | within |", "|---|---|---|---|"]
    for r in view["relations"]:
        lines.append(f"| {r['id']} | {r['kind'] or 'null（附着）'} | {', '.join(r['args'])} | {r['within'] or '—'} |")
    lines += ["", "## 解释与核验", "",
              "- condition 表示局部前件位置，不是把它提升为全局假设；否定或复杂前件内部的块也不单独断言为真。",
              "- ∀、∃、∃!、let 的头部作为块；其完整子树和 body_root 一起保留。存在头部仍为结论（若位于前件则为条件）。",
              "- 连续 AND/OR 展平；A → B → C 显示为 implies(and(A,B),C)，不跨量词移动条件。",
              "- 仅在原始 elaborated Expr 键、作用域、归属、角色及绑定引用相同时共用原子字母；occurrences 保存全部源码出现位置。不会只凭显示文本相同合并。",
              "- 此处沿用自然语言侧关系组织方式，没有伪造自然语言父句、连续原文块或自动完成跨侧语义对齐。",
              "- 展开视图仅使用本次结构文件已记录的定义展开；原始视图保留命名谓词。两个视图的字母编号独立。",
              "- 已检查：原逻辑节点全覆盖、关系引用与 within 一致、按允许的结合/柯里化规则重建结构一致。该检查不是额外 Lean 等价证明。", ""]
    return "\n".join(lines)


def subtree_markdown(block):
    lines = [f"# {block['id']} · 可查询子树", "", f"角色：`{block['role']}`；局部归属：`{block['within']}`。", "",
             "## 完整表达式", "", "```lean", block["text"], "```", "",
             "## 所处绑定上下文", "", "| 绑定 ID | 名称 | 类型 |", "|---|---|---|"]
    for b in block["scope_binders"]:
        lines.append(f"| {b['id']} | {b.get('display_name', b['name'])} | {b['type'].replace('|', '&#124;').replace(chr(10), ' ')} |")
    lines += ["", "## 源码出现位置", ""]
    for occurrence in block["occurrences"]:
        s = occurrence.get("source")
        if s:
            target = Path(s["file"]).as_posix()
            lines.append(f"- `{occurrence['node_id']}` → [源码 {s['start']['line']}:{s['start']['column']}](<{target}:{s['start']['line']}>)；精度 `{s['precision']}`。")
    lines += ["", "## 子树", "", "```text"]
    def display(n, depth=0):
        label = n["kind"].upper()
        if "binder" in n:
            label += " " + n["binder"]["name"] + " : " + n["binder"]["type"]
        if n["kind"] == "atom":
            label += " " + n["expr"]
        yield "  " * depth + " ".join(label.split())
        for c in n.get("children", []):
            yield from display(c, depth + 1)
    lines += [*display(block["subtree"]), "```", "", f"[完整 JSON]({block['id']}.json)", ""]
    return "\n".join(lines)


def write_view(data, tree, folder, name):
    view = Splitter(data, tree, name).build()
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "subtrees").mkdir(exist_ok=True)
    (folder / "conclusion.json").write_text(json.dumps(view, ensure_ascii=False, indent=2), encoding="utf-8")
    (folder / "report.md").write_text(markdown(view), encoding="utf-8")
    for b in view["blocks"]:
        (folder / "subtrees" / f"{b['id']}.json").write_text(json.dumps(b, ensure_ascii=False, indent=2), encoding="utf-8")
        (folder / "subtrees" / f"{b['id']}.md").write_text(subtree_markdown(b), encoding="utf-8")
    return view


def export(data, folder):
    tree = copy.deepcopy(data["goal"])
    raw_file = folder / "raw.json"
    if raw_file.exists():
        raw = json.loads(raw_file.read_text(encoding="utf-8"))
        def with_expansions(n):
            yield n
            for child in n.get("children", []):
                yield from with_expansions(child)
            if "expansion" in n:
                yield from with_expansions(n["expansion"]["tree"])
        keys = {n["id"]: n["key"] for n in with_expansions(raw["goal"]) if "key" in n}
        for n in with_expansions(tree):
            if n["id"] in keys:
                n["elaborated_expr_hash"] = hashlib.sha256(keys[n["id"]].encode()).hexdigest()
    result = write_view(data, tree, folder / "conclusion", "original")
    if any("expansion" in n for n in walk(tree)):
        write_view(data, expanded_tree(tree), folder / "conclusion_expanded", "expanded")
    return result


def write_index(run, cases):
    lines = ["# 结论切分总览", "", "每个命题独立使用 A、B、C…编号；字母可点开查询完整子树、绑定上下文和源码位置。", "",
             "量词作为头部块保留，头部下面的关系通过 within 附着；本文件不是自然语言原文的切分标注。", ""]
    for case in cases:
        path = run / case["id"] / "conclusion/conclusion.json"
        if not path.exists():
            continue
        v = json.loads(path.read_text(encoding="utf-8"))
        lines += [f"## {case['id']} · {case['title']}", "", "```text", v["formula"]]
        for b in v["blocks"]:
            if b["kind"] in HEADS:
                lines.append(f"{b['id']} := {head_text(b)}")
        lines += ["```", "", f"[完整切分与字母字典]({case['id']}/conclusion/report.md)", ""]
        if (run / case["id"] / "conclusion_expanded/report.md").exists():
            lines += [f"[定义展开后的切分]({case['id']}/conclusion_expanded/report.md)", ""]
    (run / "conclusions.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Query a letter subtree in a generated conclusion view")
    parser.add_argument("case", type=Path, help="Path to run/p01 etc.")
    parser.add_argument("label", help="A, B, ... AA, AB ...")
    parser.add_argument("--expanded", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    folder = args.case / ("conclusion_expanded" if args.expanded else "conclusion")
    view = json.loads((folder / "conclusion.json").read_text(encoding="utf-8"))
    block = next((b for b in view["blocks"] if b["id"] == args.label.upper()), None)
    if block is None:
        parser.error(f"Unknown label {args.label}; available: " + ", ".join(b["id"] for b in view["blocks"]))
    print(json.dumps(block, ensure_ascii=False, indent=2) if args.json else subtree_markdown(block))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
