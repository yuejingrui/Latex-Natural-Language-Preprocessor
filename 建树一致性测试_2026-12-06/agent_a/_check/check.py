import json, sys

path = sys.argv[1]
with open(path, encoding="utf-8") as fh:
    doc = json.load(fh)

errs = []

def walk(node, ctx, out, refs):
    if isinstance(node, dict):
        out.append(node)
        for v in node.values():
            walk(v, ctx, out, refs)
    elif isinstance(node, list):
        for v in node:
            walk(v, ctx, out, refs)
    elif isinstance(node, str):
        if node.startswith("$"):
            refs.append((node[1:], ctx))

if not isinstance(doc, list):
    errs.append("top level is not a list")
print("count:", len(doc))

for i, p in enumerate(doc):
    pid = p.get("id")
    unknown_top = set(p.keys()) - {"id", "objects", "operators", "tree", "status", "issues"}
    if unknown_top:
        errs.append(f"{pid}: unexpected top keys {unknown_top}")
    obj_ids = [o["id"] for o in p["objects"]]
    if len(obj_ids) != len(set(obj_ids)):
        errs.append(f"{pid}: duplicate object ids")
    ops = [o["id"] for o in p["operators"]]
    if len(ops) != len(set(ops)):
        errs.append(f"{pid}: duplicate operator ids")
    all_ids = set(obj_ids) | set(ops)
    nodes = []
    refs = []
    for key in ("parameters", "definitions", "assumptions", "conclusion"):
        walk(p["tree"][key], key, nodes, refs)
    node_ids = {}
    for n in nodes:
        if "id" in n:
            if n["id"] in all_ids:
                errs.append(f"{pid}: duplicate id {n['id']}")
            all_ids.add(n["id"])
            node_ids[n["id"]] = n
        for b in n.get("bind", []):
            if b not in obj_ids:
                errs.append(f"{pid}: bind references unknown object {b}")
    bind_owner = {}
    for n in nodes:
        for b in n.get("bind", []):
            bind_owner[b] = n.get("id")
    params = [x[1:] for x in p["tree"]["parameters"] if isinstance(x, str) and x.startswith("$")]
    for o in p["objects"]:
        at = o["scope"].get("at")
        if at != pid and at not in node_ids:
            errs.append(f"{pid}: object {o['id']} scope at unknown {at}")
        b = bind_owner.get(o["id"])
        if b is not None and b != at:
            errs.append(f"{pid}: object {o['id']} bound by {b} but scope at {at}")
        if b is None and o["id"] not in params and at != pid:
            errs.append(f"{pid}: object {o['id']} neither bound nor parameter but scope at {at}")
    for op in p["operators"]:
        at = op["scope"].get("at")
        if at != pid and at not in node_ids:
            errs.append(f"{pid}: operator {op['id']} scope at unknown {at}")
        if op["basis"] != "standard" and op["basis"] not in node_ids:
            errs.append(f"{pid}: operator {op['id']} basis unknown {op['basis']}")
    for r, ctx in refs:
        if r not in obj_ids:
            errs.append(f"{pid}: ${r} not an object")
        elif r not in bind_owner and r not in params:
            errs.append(f"{pid}: ${r} used but neither bound nor a parameter")
    if p["status"] in ("candidate", "unknown") and "issues" not in p:
        errs.append(f"{pid}: status {p['status']} without issues")
    if list(p["tree"].keys()) != ["parameters", "definitions", "assumptions", "conclusion"]:
        errs.append(f"{pid}: tree keys {list(p['tree'].keys())}")
    for k in ("parameters", "definitions", "assumptions"):
        if not isinstance(p["tree"][k], list):
            errs.append(f"{pid}: tree.{k} not a list")

print("errors:", len(errs))
for e in errs:
    print(" -", e)
print("ids:", [p["id"] for p in doc])
