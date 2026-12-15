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

from lean_project import add_scope_arguments, in_namespace, module_sources, project_root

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
    if not prefix:
        return full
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
        user = r.get("user_name") or full
        name = _strip_name(user, prefix)
        generated = (kind in ("ctor", "rec", "quot") or
                     bool(_GENERATED.search(name)))
        raw_internal = bool(r.get("internal"))
        if "module" in r:
            # A public-looking compiler helper (e.g. S.mk.inj) may have no
            # declaration site. Projections have a site but belong to a field.
            target = (kind in TARGET_KINDS and in_namespace(user, prefix)
                      and bool(r.get("line")) and not r.get("projection")
                      and not r.get("auxiliary"))
        else:
            # Older exports lack module and source-range metadata.
            target = (kind in TARGET_KINDS and not generated
                      and (private or (not raw_internal and in_namespace(full, prefix))))
        private_source = private and target
        public_source = not private and target
        rows.append({
            "file": r.get("file", ""),
            "line": r.get("line") or 0,
            "column": r.get("column"),
            "full_name": full,
            "name": name,
            "kind": kind,
            "type": r.get("type") or "",
            "type_shape": r.get("type_shape") or "",
            "value": r.get("value") or "",
            "value_shape": r.get("value_shape") or "",
            "value_available": bool(r.get("value_available")),
            "type_deps": sorted(set(r.get("type_deps") or [])),
            "constructors": sorted(set(r.get("constructors") or [])),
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
            "file": r["file"],
            "line": r["line"],
            "column": r["column"],
        })
    out.sort(key=lambda x: (x["name"], x["full_name"]))
    return out


def definition_bodies(rows):
    """Definition entries in the old `lean-defs.json` shape, keyed by full name."""
    out = {}
    by_name = {r["full_name"]: r for r in rows}
    for r in rows:
        if r["kind"] not in DEF_KINDS or r.get("aux"):
            continue
        body = "%s : %s" % (r["name"], r["type"])
        if r.get("value"):
            body += " := " + r["value"]
        elif r.get("constructors"):
            body += " where" + "".join(
                f"\n  | {name} : {by_name[name]['type']}"
                for name in r["constructors"] if name in by_name)
        out[r["full_name"]] = {
            "name": r["name"],
            "kind": r["kind"],
            "file": r["file"],
            "line": r["line"],
            "column": r["column"],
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
    for dep in entry.get("constructors") or []:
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


_project_root = project_root


def _modules(project, modules_dir=None):
    return sorted(module_sources(project, modules_dir)[1])


def _namespace_from_sources(project, modules):
    """Common namespace for display; heterogeneous projects can have no prefix."""
    from lean_source import mask
    paths = modules if isinstance(modules, dict) else {
        mod: project / (mod.replace(".", os.sep) + ".lean") for mod in modules
    }
    parts = []
    for path in paths.values():
        text = mask(path.read_text(encoding="utf-8-sig"))
        parts.extend(n.split(".") for n in re.findall(r"(?m)^\s*namespace\s+([\w.']+)", text))
    common = []
    for col in zip(*parts):
        if len(set(col)) != 1:
            break
        common.append(col[0])
    return ".".join(common)


def _source_locations(raw, project, paths):
    """Use only unique exact names when the imported module lacks source ranges."""
    from lean_source import parse_file
    fallback = {}
    for row in raw["declarations"]:
        mod = row["module"]
        path = paths[mod]
        rel = path.relative_to(project).as_posix()
        row["file"] = rel
        if row.get("line"):
            row["location_source"] = "lean"
        elif _kind(row["kind"]) in TARGET_KINDS:
            if mod not in fallback:
                try:
                    fallback[mod] = parse_file(path, rel)
                except ValueError:
                    fallback[mod] = {}
            match = fallback[mod].get(row["user_name"])
            if match and match["private"] == row["full_name"].startswith("_private."):
                row["line"] = match["line"]
                row["location_source"] = "source"


def extract(lean, out_dir, namespace=None, modules_dir=None, timeout=1800,
            build=False, keep_generated=False):
    """Run the Lean extractor and write both raw and derived artifacts."""
    project, paths = module_sources(lean, modules_dir)
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    logs = out_dir / "logs"
    logs.mkdir(exist_ok=True)
    modules = sorted(paths)
    prefix = namespace or ""
    if build:
        b = subprocess.run(["lake", "build"], cwd=project,
                           capture_output=True, text=True, encoding="utf-8", timeout=timeout)
        (logs / "lean-build.log").write_text(b.stdout + b.stderr, encoding="utf-8")
        if b.returncode:
            raise RuntimeError("lake build failed; see logs/lean-build.log")
    template = TEMPLATE.read_text(encoding="utf-8")
    imports = "\n".join("import " + m for m in modules)
    generated = template.replace("@@IMPORTS@@", imports)
    generated = generated.replace("@@PREFIX_LIT@@", json.dumps(prefix, ensure_ascii=False))
    generated = generated.replace("@@MODULES@@", "#" + json.dumps(modules, ensure_ascii=False))
    raw_path = logs / "lean-env-raw.json"
    raw_path.unlink(missing_ok=True)
    generated = generated.replace("@@OUT_LIT@@", json.dumps(str(raw_path), ensure_ascii=False))
    script = logs / "lean-env-extract.lean"
    script.write_text(generated + "\n", encoding="utf-8")
    cmd = ["lake", "env", "lean", str(script)]
    try:
        r = subprocess.run(cmd, cwd=project, capture_output=True, text=True, encoding="utf-8",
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
    _source_locations(raw, project, paths)
    if not namespace:
        # Infer only from actual targets, so top-level and sibling declarations survive.
        targets = [r["user_name"] for r in raw["declarations"] if r.get("line")]
        candidate = _namespace_from_sources(project, paths)
        if candidate and all(in_namespace(n, candidate) for n in targets):
            raw["prefix"] = prefix = candidate
    outputs = build_outputs(raw, prefix)
    if not outputs["lean-statements.json"]:
        raise ValueError(f"no located Lean declarations in selected modules and namespace {prefix!r}")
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
    add_scope_arguments(ap)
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
