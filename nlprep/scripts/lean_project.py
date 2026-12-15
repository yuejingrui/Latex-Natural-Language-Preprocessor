"""Shared project and module discovery for Lean extraction."""
from pathlib import Path
import os
import re

# Prune before walking, including ignored Lake checkouts on Windows.
EXCLUDED = {".lake", "vendor", "build", "downloads", "node_modules", "__pycache__"}


def project_root(path, *, required=True):
    path = Path(path).resolve(strict=True)
    start = path if path.is_dir() else path.parent
    for p in (start, *start.parents):
        if (p / "lakefile.toml").is_file() or (p / "lakefile.lean").is_file():
            return p
    for p in (start, *start.parents):
        if (p / "lean-toolchain").is_file():
            return p
    if required:
        raise ValueError(f"no lakefile or lean-toolchain above {path}")
    return start


def scan_root(project, lean, modules_dir=None):
    if modules_dir is not None:
        root = (project / modules_dir).resolve(strict=True)
        if not root.is_dir() or not root.is_relative_to(project):
            raise ValueError(f"--modules-dir must be a directory under {project}")
        return root
    root = Path(lean).resolve(strict=True)
    if root == project and (project / "Papers").is_dir():
        return project / "Papers"
    return root


def _raise(error):
    raise error


def files(root):
    """Yield the intended Lean inputs; never descend into dependency checkouts."""
    if root.is_file():
        if root.suffix != ".lean":
            raise ValueError(f"expected a Lean file: {root}")
        yield root
        return
    for base, dirs, names in os.walk(root, onerror=_raise):
        path = Path(base)
        dirs[:] = sorted(d for d in dirs if d.lower() not in EXCLUDED
                         and not d.startswith(".") and not (path / d).is_symlink()
                         and not (path / d / "lakefile.lean").is_file()
                         and not (path / d / "lakefile.toml").is_file())
        for name in sorted(names):
            if name.endswith(".lean") and name != "lakefile.lean" and not name.startswith("."):
                p = path / name
                if not p.is_symlink():
                    yield p


def module_sources(lean, modules_dir=None, *, required=True):
    project = project_root(lean, required=required)
    root = scan_root(project, lean, modules_dir)
    if not root.resolve().is_relative_to(project):
        raise ValueError(f"module root outside project: {root}")
    base = project
    roots = []
    toml_path = project / "lakefile.toml"
    if toml_path.is_file():
        import tomllib
        config = tomllib.loads(toml_path.read_text(encoding="utf-8-sig"))
        src = (project / config.get("srcDir", ".")).resolve()
        if not src.is_relative_to(project) or not src.is_dir():
            raise ValueError(f"invalid Lake srcDir: {src}")
        if root == project:
            root = src
        if root.is_relative_to(src):
            base = src
        # A project can contain standalone validation scripts with no .olean.
        # Default to its declared libraries. An explicit directory takes priority.
        if modules_dir is None and root == src and Path(lean).resolve() == project:
            for lib in config.get("lean_lib", []):
                for name in lib.get("roots", [lib["name"]]):
                    roots.append(name)
                roots.extend(s.removesuffix(".*").removesuffix(".+")
                             for s in lib.get("globs", []) if isinstance(s, str))
            if not roots:
                roots.extend(e.get("root", "Main") for e in config.get("lean_exe", []))
    modules = {}
    for path in files(root):
        rel = path.relative_to(base).with_suffix("")
        if roots and not any(in_namespace(".".join(rel.parts), n) for n in roots):
            continue
        # Module names go into generated Lean import commands.
        if not all(re.fullmatch(r"[^\W\d][\w']*", part) for part in rel.parts):
            if required:
                raise ValueError(f"invalid Lean module path: {path}")
        name = ".".join(rel.parts)
        if name in modules:
            raise ValueError(f"ambiguous module path: {name}")
        modules[name] = path
    if not modules:
        raise ValueError(f"no Lean source files under {root}")
    return project, modules


def in_namespace(full, prefix):
    return not prefix or full == prefix or full.startswith(prefix + ".")


def add_scope_arguments(parser):
    parser.add_argument("--namespace", help="restrict targets to this Lean namespace")
    parser.add_argument("--modules-dir", type=Path,
                        help="module directory, absolute or relative to the Lean project")
