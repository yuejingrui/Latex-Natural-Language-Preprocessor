#!/usr/bin/env python3
"""Read a paper's Lean declarations and dependencies from the compiled environment.

Unlike the source scanners, this loads the project through `lake env lean` and
reads `Lean.Environment` constants.  Each declaration records:

* its elaborated type (a pretty-printed `Expr`);
* its definition value where one exists (proof terms are not printed);
* constants used by its type and by its value/proof;
* internal/private names so dependency paths can be followed through helpers
  without making those helpers matching targets.

The extractor is deliberately separate from matching: the pipeline consumes
`lean-env.json`, `lean-statements.json`, `lean-defs.json` and `lean-deps.json`.
The source scanners remain only as an explicit fallback backend.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "lean_env_extract.lean"
# Lean constructor kinds that can be source-level declarations.  Constructors and
# recursors are kept in raw output for closure but are not matching targets.
TARGET_KINDS = {"theorem", "def", "opaque", "inductive", "axiom"}
DEF_KINDS = {"def", "opaque", "inductive"}
# Compiler-generated helpers (equation lemmas, matches, proof/simp auxiliaries).
# Private declarations written by the formalizer are NOT in this pattern and
# remain matching targets; only generated helpers are skipped.
_GENERATED = re.compile(
    r"\.(?:match_\d+(?:_\d+)*|eq_\d+(?:_\d+)*|_proof_\d+(?:_\d+)*"
    r"|_simp_\d+(?:_\d+)*|_c\d+|_closed\d*|_box\d*)(?:\.|$)")
KIND_MAP = {
    "defn": "def",
    "theorem": "theorem",
    "opaque": "opaque",
    "inductive": "inductive",
    "axiom": "axiom",
    "ctor": "ctor",
    "rec": "rec",
    "quot": "quot",
}


def _strip_name(full, prefix):
    """Remove the paper namespace from a public name; find a private short name."""
    if full.startswith(prefix + "."):
        return full[len(prefix) + 1:]
    # Private declarations are named
    # `_private.<Module>.<n>.<prefix>.<source name>`.
    marker = prefix + "."
    pos = full.rfind(marker)
    if pos >= 0:
        return full[pos + len(marker):]
    return full


def _kind(raw):
    return KIND_MAP.get(raw, raw)


def normalize_declarations(raw_doc, prefix=None):
    """Add the derived public/internal/source-name fields to raw Lean rows."""
    prefix = prefix or raw_doc.get("prefix") or ""
    rows = []
    for r in raw_doc.get("declarations") or []:
        full = r["full_name"]
        kind = _kind(r.get("kind", ""))
        private = full.startswith("_private.")
        name = _strip_name(full, prefix)
        generated = (kind in ("ctor", "rec", "quot") or
                     bool(_GENERATED.search(name)))
        raw_internal = bool(r.get("internal"))
        private_source = (private and not generated and kind in TARGET_KINDS)
        public_source = (not private and not raw_internal and not generated
                         and full.startswith(prefix + ".") and kind in TARGET_KINDS)
        target = private_source or public_source
        rows.append({
            "full_name": full,
            "name": name,
            "kind": kind,
            "type": r.get("type") or "",
            "type_shape": r.get("type_shape") or "",
            "value": r.get("value") or "",
            "value_shape": r.get("value_shape") or "",
            "value_available": bool(r.get("value_available")),
            "type_deps": sorted(set(r.get("type_deps") or [])),
            "value_deps": sorted(set(r.get("value_deps") or [])),
            "private": private,
            "internal": not target,
            "aux": not target,
            "public": public_source,
            "private_source": private_source,
            "target": target,
        })
    rows.sort(key=lambda x: (x["full_name"],))
    return rows


def public_statements(rows):
    """The source-level declarations that matching targets see."""
    out = []
    for r in rows:
        if not r["target"]:
            continue
        out.append({
            "name": r["name"],
            "full_name": r["full_name"],
            "kind": r["kind"],
            "statement": r["type"],
            "type_shape": r.get("type_shape") or "",
            "value_shape": r.get("value_shape") or "",
            "private": r.get("private", False),
            "file": "",
            "line": 0,
        })
    out.sort(key=lambda x: (x["name"], x["full_name"]))
    return out


def definition_bodies(rows):
    """Definition entries in the old `lean-defs.json` shape, keyed by full name."""
    out = {}
    for r in rows:
        if r["kind"] not in DEF_KINDS or r.get("aux"):
            continue
        body = "%s : %s" % (r["name"], r["type"])
        if r.get("value"):
            body += " := " + r["value"]
        out[r["full_name"]] = {
            "name": r["name"],
            "kind": r["kind"],
            "file": "",
            "line": 0,
            "body": body,
        }
    return out


def _direct_neighbors(entry):
    """Paper-internal neighbours visible to a declaration.

    A type edge and a proof/definition edge are kept apart.  External names are
    retained in `lean-env.json` but do not enter the paper dependency graph.
    """
    out = []
    for dep in entry.get("type_deps") or []:
        out.append((dep, "type"))
    proof_kind = "definition" if entry["kind"] in DEF_KINDS else "proof"
    for dep in entry.get("value_deps") or []:
        out.append((dep, proof_kind))
    return out


def paper_dependencies(rows):
    """Edges between public paper declarations, following private helpers.

    The graph stops when it reaches another public target, so public A -> public
    B is one edge and B's own outgoing edges are B's business.  A path through a
    private helper is still recorded as A -> the eventual public dependency.
    """
    by_full = {r["full_name"]: r for r in rows}
    targets = {r["full_name"] for r in rows if r["target"]}
    edges = set()
    for src in sorted(targets):
        entry = by_full[src]
        stack = [(dep, role) for dep, role in _direct_neighbors(entry)]
        visited = set()
        while stack:
            mid, role = stack.pop()
            if mid == src:
                continue
            if mid in targets:
                edges.add((src, mid, role))
                continue
            node = by_full.get(mid)
            if node is None:
                continue
            if (mid, role) in visited:
                continue
            visited.add((mid, role))
            stack.extend((dep, role) for dep, _ in _direct_neighbors(node))
    return [{"from": a, "to": b, "kind": k, "scope": "paper"}
            for a, b, k in sorted(edges)]


def build_outputs(raw_doc, prefix=None):
    rows = normalize_declarations(raw_doc, prefix)
    statements = public_statements(rows)
    defs = definition_bodies(rows)
    edges = paper_dependencies(rows)
    names = {r["full_name"] for r in rows}
    library = sum(1 for r in rows if r["target"] for dep in
                  (r["type_deps"] + r["value_deps"]) if dep not in names)
    return {
        "lean-env.json": raw_doc,
        "lean-statements.json": statements,
        "lean-defs.json": defs,
        "lean-deps.json": {
            "backend": "lean-env",
            "namespace": prefix or raw_doc.get("prefix") or "",
            "nodes": len(statements),
            "declarations": len(rows),
            "library_refs": library,
            "edges": edges,
        },
    }


def _project_root(path):
    path = Path(path).resolve()
    cur = path if path.is_dir() else path.parent
    for p in (cur, *cur.parents):
        if (p / "lakefile.toml").is_file() or (p / "lakefile.lean").is_file():
            return p
    # a built project may still have lean-toolchain; use its parent
    for p in (cur, *cur.parents):
        if (p / "lean-toolchain").is_file():
            return p
    raise ValueError("no lakefile or lean-toolchain above %s" % path)


def _modules(project, modules_dir=None):
    root = Path(modules_dir) if modules_dir else (project / "Papers")
    if not root.is_dir():
        root = project
    out = []
    for p in sorted(root.rglob("*.lean")):
        rel = p.relative_to(project)
        if ".lake" in rel.parts or p.name == "lakefile.lean" or p.name.startswith("."):
            continue
        parts = list(rel.with_suffix("").parts)
        if not parts:
            continue
        out.append(".".join(parts))
    # de-dup in case modules_dir overlaps
    return sorted(set(out))


def _namespace_from_sources(project, modules):
    counts = {}
    for mod in modules:
        p = project / (mod.replace(".", os.sep) + ".lean")
        try:
            text = p.read_text(encoding="utf-8")
        except OSError:
            continue
        for m in re.finditer(r"(?m)^\s*namespace\s+([A-Za-z0-9_.']+)", text):
            name = m.group(1)
            if name.startswith("Papers"):
                counts[name] = counts.get(name, 0) + 1
    if counts:
        # A paper normally has one namespace; if several, take the most common,
        # preferring the shortest one (inner namespaces extend it).
        return max(counts, key=lambda n: (counts[n], -len(n)))
    if modules and all(m.split(".")[0] == "Papers" for m in modules):
        # common prefix of module names, leaving the final module component out
        parts = [m.split(".")[:-1] for m in modules]
        common = []
        for col in zip(*parts):
            if len(set(col)) == 1:
                common.append(col[0])
            else:
                break
        return ".".join(common) or "Papers"
    return ""


def extract(lean, out_dir, namespace=None, modules_dir=None, timeout=1800,
            build=False, keep_generated=False):
    """Run the Lean extractor and write both raw and derived artifacts."""
    project = _project_root(lean)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    logs = out_dir / "logs"
    logs.mkdir(exist_ok=True)
    modules = _modules(project, modules_dir)
    if not modules:
        raise ValueError("no Lean modules found under %s" % project)
    prefix = namespace or _namespace_from_sources(project, modules)
    if not prefix:
        raise ValueError("cannot determine Lean namespace; pass --namespace")
    if build:
        b = subprocess.run(["lake", "build"], cwd=project,
                           capture_output=True, text=True, timeout=timeout)
        (logs / "lean-build.log").write_text(b.stdout + b.stderr, encoding="utf-8")
        if b.returncode:
            raise RuntimeError("lake build failed; see logs/lean-build.log")
    template = TEMPLATE.read_text(encoding="utf-8")
    imports = "\n".join("import " + m for m in modules)
    generated = template.replace("@@IMPORTS@@", imports)
    generated = generated.replace("@@PREFIX_LIT@@", json.dumps(prefix))
    raw_path = logs / "lean-env-raw.json"
    generated = generated.replace("@@OUT_LIT@@", json.dumps(str(raw_path)))
    script = logs / "lean-env-extract.lean"
    script.write_text(generated + "\n", encoding="utf-8")
    cmd = ["lake", "env", "lean", str(script)]
    try:
        r = subprocess.run(cmd, cwd=project, capture_output=True, text=True,
                           timeout=timeout)
    except FileNotFoundError as exc:
        raise RuntimeError("lake is not available in PATH") from exc
    (logs / "lean-env-extract.log").write_text(
        (r.stdout or "") + (r.stderr or ""), encoding="utf-8")
    if r.returncode:
        raise RuntimeError("Lean environment extraction failed; see logs/lean-env-extract.log")
    if not raw_path.is_file():
        raise RuntimeError("Lean extraction produced no output")
    raw = json.loads(raw_path.read_text(encoding="utf-8"))
    raw["project"] = str(project)
    raw["modules"] = modules
    raw["prefix"] = prefix
    outputs = build_outputs(raw, prefix)
    for name, data in outputs.items():
        _write(os.path.join(out_dir, name), data)
    if not keep_generated:
        try:
            script.unlink()
        except OSError:
            pass
    print("Lean 环境：%d 个声明目标，%d 个环境声明（含内部/辅助），%d 条论文依赖边，%d 处库引用"
          % (len(outputs["lean-statements.json"]), len(raw["declarations"]),
             len(outputs["lean-deps.json"]["edges"]),
             outputs["lean-deps.json"]["library_refs"]))
    return outputs


def _write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        os.replace(tmp, path)
        try:
            os.chmod(path, 0o644)
        except OSError:
            pass
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lean", required=True,
                    help="Lean project directory (or any path inside it)")
    ap.add_argument("--out", required=True,
                    help="work directory receiving lean-env/lean-statements/lean-defs/lean-deps")
    ap.add_argument("--namespace", default=None,
                    help="paper namespace, e.g. Papers.arxiv_2106_08119")
    ap.add_argument("--modules-dir", default=None,
                    help="directory of modules to import (default: project/Papers)")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--build", action="store_true",
                    help="run lake build before reading the environment")
    ap.add_argument("--keep-generated", action="store_true")
    a = ap.parse_args(argv)
    try:
        extract(a.lean, a.out, a.namespace, a.modules_dir, a.timeout,
                a.build, a.keep_generated)
    except Exception as exc:  # noqa: BLE001
        print("lean_env: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
