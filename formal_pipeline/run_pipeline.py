"""Deterministic Lean component/logic extraction. No LLM/API dependency.

Every invocation creates a timestamped run directory, including failed runs.
Raw Lean syntax, elaboration information and definition expansion provenance are
kept separately from the readable projection. Source coordinates are UTF-8 byte
offsets and 1-based Unicode code-point line/column pairs, end-exclusive.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import hashlib
import functools
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import traceback
import uuid

if __package__:
    from . import assess_adapter, conclusion_split
else:
    import assess_adapter
    import conclusion_split

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parents[1] / "nl logic tree/reference_dataset_15"
DEFAULT_UNFOLD = ["ReferenceDataset15.ExteriorDifferential", "ReferenceDataset15.WeaklyConverges"]


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_context(project):
    records = json.loads((project / "validation/source_hashes.json").read_text(encoding="utf-8-sig"))
    actual = {}
    for r in records:
        digest = sha(project / r["file"])
        if digest.lower() != r["sha256"].lower():
            raise ValueError(f"Source differs from validated compiled context: {r['file']}. Run the project's verify.ps1 before extraction.")
        actual[r["file"]] = digest
    return actual


def runtime(project=PROJECT):
    version = (project / "lean-toolchain").read_text().strip().replace("/", "--").replace(":", "---")
    lean = Path(os.environ.get("ELAN_HOME", Path.home() / ".elan")) / "toolchains" / version / "bin" / ("lean.exe" if os.name == "nt" else "lean")
    if not lean.exists():
        raise FileNotFoundError(f"Lean toolchain missing: {lean}")
    libs = [ROOT, project / ".lake/build/lib/lean"]
    for depdir in (project / "vendor", project / ".lake/packages"):
        libs += sorted(p for p in depdir.glob("*/.lake/build/lib/lean") if p.is_dir())
    env = os.environ.copy()
    env["LEAN_PATH"] = os.pathsep.join(map(str, libs))
    return lean, env


def command(args, cwd, env, timeout, stem):
    start = time.monotonic()
    status = {"command": list(map(str, args)), "cwd": str(cwd), "timeout_seconds": timeout}
    try:
        p = subprocess.run(list(map(str, args)), cwd=cwd, env=env, capture_output=True, timeout=timeout)
        out, err = p.stdout, p.stderr
        status.update(exit_code=p.returncode, timed_out=False)
    except subprocess.TimeoutExpired as e:
        out, err = e.stdout or b"", e.stderr or b""
        status.update(exit_code=None, timed_out=True)
    status["seconds"] = round(time.monotonic() - start, 3)
    stem.with_suffix(".stdout.log").write_bytes(out)
    stem.with_suffix(".stderr.log").write_bytes(err)
    save(stem.with_suffix(".process.json"), status)
    return status, out.decode("utf-8", errors="replace")


@functools.lru_cache(maxsize=32)
def physical_offsets(path, content):
    raw = Path(path).read_bytes()
    normalized = content.encode("utf-8")
    if raw == normalized:
        return None
    if raw.replace(b"\r\n", b"\n") != normalized:
        raise ValueError(f"Source changed or unsupported encoding: {path}")
    offsets = [0]
    i = 0
    while i < len(raw):
        i += 2 if raw[i:i+2] == b"\r\n" else 1
        offsets.append(i)
    return offsets


def location(path, content, start, end, precision="exact_syntax"):
    data = content.encode("utf-8")
    if not 0 <= start <= end <= len(data):
        raise ValueError(f"Invalid source range {path}: {start}:{end}")
    before = data[:start].decode("utf-8")
    through = data[:end].decode("utf-8")
    offsets = physical_offsets(str(path), content)
    return {"file": str(path), "start_byte": offsets[start] if offsets else start,
            "end_byte": offsets[end] if offsets else end,
            "normalized_start_byte": start, "normalized_end_byte": end,
            "start": {"line": before.count("\n") + 1, "column": len(before.rsplit("\n", 1)[-1]) + 1},
            "end": {"line": through.count("\n") + 1, "column": len(through.rsplit("\n", 1)[-1]) + 1},
            "precision": precision, "text": data[start:end].decode("utf-8")}


def remap_span(span, mapping):
    if not span:
        return None
    a, b = span["start_byte"], span["end_byte"]
    if not mapping["generated_start"] <= a <= b <= mapping["generated_end"]:
        return None
    offset = mapping["original_start"] - mapping["generated_start"]
    return location(mapping["path"], mapping["content"], a + offset, b + offset)


def walk(tree, expansions=True):
    yield tree
    for child in tree.get("children", []):
        yield from walk(child, expansions)
    if expansions and "expansion" in tree:
        yield from walk(tree["expansion"]["tree"], expansions)


def declaration_source(name, project):
    short = name.rsplit(".", 1)[-1]
    matches = []
    verified = project / "validation/source_hashes.json"
    files = json.loads(verified.read_text(encoding="utf-8-sig")) if verified.is_file() else []
    for p in sorted(project / record["file"] for record in files if record["file"].endswith(".lean")):
        text = p.read_text(encoding="utf-8")
        m = re.search(r"(?m)^(?:def|abbrev)\s+" + re.escape(short) + r"\b", text)
        if m:
            # Conservative definition block, ending at the next top-level declaration/comment.
            tail = re.search(r"(?m)^(?:/--|def |abbrev |theorem |structure |end )", text[m.end():])
            end = m.end() + tail.start() if tail else len(text)
            matches.append(location(p, text, len(text[:m.start()].encode()), len(text[:end].encode()), "definition_block"))
    return matches[0] if len(matches) == 1 else None


def enrich(raw, row, mapping, project):
    syntax_nodes = list(walk(raw["syntax"]))
    for node in syntax_nodes:
        node["source"] = remap_span(node.get("span"), mapping)
    infos = collections.defaultdict(list)
    for info in raw["term_infos"]:
        src = remap_span(info.get("span"), mapping)
        if src:
            info["source"] = src
            infos[info["key"]].append(src)
    goal_source = remap_span(raw["goal_span"], mapping)
    if not goal_source:
        raise ValueError("Goal source map missing")

    def annotate(node, enclosing, expanded_from=None):
        candidates = infos.get(node.pop("key", ""), []) if not expanded_from else []
        candidates = [s for s in candidates if enclosing["start_byte"] <= s["start_byte"]
                      and s["end_byte"] <= enclosing["end_byte"]]
        unique = {(s["start_byte"], s["end_byte"]): s for s in candidates}
        # A matching elaborated expression is evidence, not permission to choose
        # arbitrarily between repeated occurrences. Keep all candidates if ambiguous.
        if len(unique) > 1:
            smallest = min(unique.values(), key=lambda s: s["end_byte"] - s["start_byte"])
            if all(s["start_byte"] <= smallest["start_byte"] and smallest["end_byte"] <= s["end_byte"] for s in unique.values()):
                unique = {(smallest["start_byte"], smallest["end_byte"]): smallest}
        if len(unique) == 1:
            node["source"] = next(iter(unique.values())) | {"precision": "exact_elaboration_match"}
        elif unique:
            node["source"] = enclosing | {"precision": "enclosing_ambiguous"}
            node["source_candidates"] = list(unique.values())
        else:
            node["source"] = enclosing | {"precision": "definition_block" if expanded_from else "enclosing_expression"}
        if expanded_from:
            node["derived_from_definition"] = expanded_from
        for child in node.get("children", []):
            annotate(child, node["source"], expanded_from)
        if "expansion" in node:
            expansion = node["expansion"]
            source = declaration_source(expansion["definition"], project)
            expansion["definition_source"] = source
            expansion["invocation_source"] = node["source"]
            annotate(expansion["tree"], source or node["source"], expansion["definition"])
            if not source:
                for derived in walk(expansion["tree"]):
                    derived["source"]["precision"] = "expansion_callsite_only"

    instance_sources = iter(sorted((n["source"] for n in syntax_nodes
        if n["kind"] == "Lean.Parser.Term.instBinder" and n["source"]
        and n["source"]["end_byte"] <= goal_source["start_byte"]), key=lambda s: s["start_byte"]))
    for component in raw["components"]:
        component["source"] = remap_span(component["span"], mapping)
        component["name_source"] = component["source"]
        binder = component["binder"]
        binder["display_name"] = binder["name"]
        if binder["binder_info"].endswith("instImplicit"):
            instance_source = next(instance_sources, None)
            if instance_source:
                component["source"] = instance_source
            if "." in binder["name"]:
                binder["display_name"] = "实例 " + binder["id"].rsplit(".", 1)[-1]
        if component["source"]:
            a, b = component["source"]["start_byte"], component["source"]["end_byte"]
            enclosing_binders = [n["source"] for n in syntax_nodes if n["source"]
                and n["kind"].endswith("Binder") and n["source"]["start_byte"] <= a <= b <= n["source"]["end_byte"]]
            if enclosing_binders:
                component["source"] = min(enclosing_binders, key=lambda s: s["end_byte"] - s["start_byte"])
        annotate(component["type_tree"], component["source"] or goal_source)
    annotate(raw["goal"], goal_source)
    for info in raw["term_infos"]:
        info.pop("key", None)
    raw.update(title=row["title_zh"], natural_language=row["source_text"],
               lean_statement=row["lean_statement"], declaration=row["lean_declaration"],
               proof_status=row.get("proof_status", "unknown"),
               source_file_sha256=sha(mapping["path"]),
               projection="Lean Expr logic view; mathematical atoms folded; exact Syntax retained separately")
    return raw


def tree_lines(node, prefix="", last=True):
    label = node["kind"].upper()
    if "binder" in node and node["kind"] != "implies":
        b = node["binder"]
        label += f" {b['name']} : {b['type']}"
    elif node["kind"] == "atom":
        label += " " + node["expr"]
    src = node["source"]
    label = " ".join(label.split())
    yield prefix + ("└─ " if last else "├─ ") + label
    yield prefix + ("   " if last else "│  ") + f"[{src['start']['line']}:{src['start']['column']} · {src['precision']}]"
    children = node.get("children", [])
    for i, child in enumerate(children):
        yield from tree_lines(child, prefix + ("   " if last else "│  "), i == len(children) - 1)


def report(data):
    lines = [f"# {data['id']} · {data['title']}", "", data["natural_language"], "",
             "## 实际 Lean 陈述", "", "```lean", data["lean_statement"], "```", "",
             "## 外层组件", "", "| ID | 角色 | 名称 | 类型 | 参数形式 | 源码行 |", "|---|---|---|---|---|---|"]
    for c in data["components"]:
        b = c["binder"]
        src = c["source"]
        lines.append(f"| {b['id']} | {b['role']} | {b.get('display_name', b['name'])} | {b['type'].replace('|', '&#124;').replace(chr(10), ' ')} | {b['binder_info']} | {src['start']['line'] if src else '—'} |")
    lines += ["", "## 结论逻辑树", "", "```text", *tree_lines(data["goal"]), "```", ""]
    for n in walk(data["goal"], expansions=False):
        if "expansion" in n:
            x = n["expansion"]
            lines += [f"## 定义展开：{x['definition']}", "", f"调用位置：`{n['id']}`。保留原节点，仅增加展开视图。", "",
                      "```text", *tree_lines(x["tree"]), "```", ""]
    nodes = list(walk(data["goal"]))
    counts = collections.Counter(n["source"]["precision"] for n in nodes)
    lines += ["## 来源与边界", "", f"- 源码：`{data['goal']['source']['file']}`。",
              f"- 证明状态：`{data['proof_status']}`；本次检查陈述与结构，不补证明。",
              f"- 逻辑节点来源精度：`{dict(counts)}`。",
              "- exact_elaboration_match：按已 elaboration 表达式及局部绑定上下文匹配到源码；其他标记表示包围表达式/定义块，不能当作精确子表达式定位。",
              "- 数学原子在逻辑视图折叠；完整源码语法树保存于 syntax.json。类型类参数与绑定 ID 保存在 structure.json。",
              "- [细粒度算子树](operators.md) 使用 ASSESS 构树类节选和 Lean.Syntax 范围。算子树不保证直接拼回可编译代码。",
              "- 本工具是 Lean 原生提取与 DSR 风格组件投影的工程适配，不是 DSR 模型生成结果。", ""]
    return "\n".join(lines)


def operator_report(node):
    def render(n, prefix="", last=True):
        yield prefix + ("└─ " if last else "├─ ") + " ".join(n["formal_content"].split())
        for i, c in enumerate(n.get("children", [])):
            yield from render(c, prefix + ("   " if last else "│  "), i == len(n["children"]) - 1)
    return "# ASSESS 算子树（Syntax 适配输入）\n\n使用 OPTBuilder 节选。来源范围另存 assess_adapter.json。此树用于结构比较。\n\n```text\n" + "\n".join(render(node)) + "\n```\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ids", nargs="+", help="Default: all statements in the dataset")
    ap.add_argument("--project", type=Path, default=PROJECT)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--unfold", nargs="*", default=DEFAULT_UNFOLD, help="Fully qualified definition allowlist, depth fixed at 1; empty list disables")
    ap.add_argument("--reuse-lean-run", type=Path, help="Re-render an existing successful Lean run; clearly recorded as replay, does not execute Lean again")
    args = ap.parse_args()
    run = build(args.project, args.ids, args.timeout, args.unfold, args.reuse_lean_run)
    return 0 if run else 1


def build(project=PROJECT, ids=None, timeout=900, unfold=None, reuse_lean_run=None):
    """Return this invocation's successful output path, never a previous latest.json."""
    args = argparse.Namespace(project=Path(project).resolve(), ids=ids, timeout=timeout,
                              unfold=DEFAULT_UNFOLD if unfold is None else unfold,
                              reuse_lean_run=reuse_lean_run)
    stamp = dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y%m%d-%H%M%S")
    run = ROOT / "runs" / f"{stamp}-{uuid.uuid4().hex[:6]}"
    run.mkdir(parents=True)
    manifest = {"status": "running", "run_directory": str(run), "started_at": stamp,
                "timezone": "Asia/Shanghai", "unfold_allowlist": args.unfold,
                "expansion_depth": 1, "cases": [], "implementation_sha256": sha(ROOT / "FormalExport.lean")}
    save(run / "manifest.json", manifest)
    print(f"Run directory: {run}", flush=True)
    try:
        rows = [json.loads(s) for s in (args.project / "data/dataset.jsonl").read_text(encoding="utf-8").splitlines() if s.strip()]
        if args.ids:
            unknown = set(args.ids) - {r["id"] for r in rows}
            if unknown:
                raise ValueError(f"Unknown ids: {sorted(unknown)}")
            rows = [r for r in rows if r["id"] in args.ids]
        selected = [r["id"] for r in rows]
        if not selected or len(selected) != len(set(selected)) or any(not re.fullmatch(r"[\w-]+", k) for k in selected):
            raise ValueError("Expected distinct, nonempty statement IDs without path separators")
        manifest["requested_ids"] = selected
        manifest["project"] = str(args.project)
        lean, env = runtime(args.project)
        manifest["source_hashes"] = check_context(args.project)
        for row in rows:
            if row["lean_file"] not in manifest["source_hashes"]:
                raise ValueError(f"Unverified source file: {row['lean_file']}")
        manifest["builder_sha256"] = sha(assess_adapter.SOURCE)
        for name in ("FormalExport.lean", "run_pipeline.py", "assess_adapter.py", "conclusion_split.py"):
            shutil.copy2(ROOT / name, run / ("snapshot_" + name))
        manifest["execution_mode"] = "replay_saved_lean_output" if args.reuse_lean_run else "live_lean"
        manifest["lean"] = str(lean)
        manifest["lean_path"] = env["LEAN_PATH"]
        if args.reuse_lean_run:
            previous = json.loads((args.reuse_lean_run / "manifest.json").read_text(encoding="utf-8"))
            if previous["status"] != "success" or previous["unfold_allowlist"] != args.unfold:
                raise ValueError("Replay requires a successful run with the same unfolding policy")
            for row in rows:
                old = json.loads((args.reuse_lean_run / row["id"] / "structure.json").read_text(encoding="utf-8"))
                if old["source_file_sha256"] != sha(args.project / row["lean_file"]):
                    raise ValueError("Cannot replay changed sources")
            manifest["replayed_from"] = str(args.reuse_lean_run.resolve())
            if previous["source_hashes"] != manifest["source_hashes"]:
                raise ValueError("Cannot replay a different compiled source context")
            manifest["implementation_sha256"] = previous["implementation_sha256"]
        else:
            status, out = command([lean, "-j1", "-o", run / "FormalExport.olean", ROOT / "FormalExport.lean"],
                                  ROOT, env, args.timeout, run / "compile")
            if status["exit_code"] != 0:
                raise RuntimeError("Exporter compilation failed/timed out; see compile logs")
        env["LEAN_PATH"] = str(run) + os.pathsep + env["LEAN_PATH"]
        # All statements share one Lean process. Module loading on Windows can
        # dominate extraction time; do not pay it once per declaration/file.
        for group in [rows]:
            files = sorted({r["lean_file"] for r in group})
            imports = "\n".join("import " + f.removesuffix(".lean").replace("/", ".") for f in files)
            generated = f"import FormalExport\n{imports}\nset_option maxRecDepth 4096\nset_option maxHeartbeats 2000000\n"
            mappings = {}
            for row in group:
                path = args.project / row["lean_file"]
                content = path.read_text(encoding="utf-8")
                opens = "\n".join(re.findall(r"(?m)^(?:open .*|universe .*)$", content))
                ns = row["lean_declaration"].rpartition(".")[0]
                generated += f"section\n{opens}\n"
                if ns:
                    generated += f"namespace {ns}\n"
                stmt = row["lean_statement"]
                start = content.find(stmt)
                if start < 0 or content.find(stmt, start + 1) >= 0:
                    raise ValueError(f"Statement not uniquely found in actual source: {row['id']}")
                m = re.match(r"theorem\s+\S+", stmt)
                if not m:
                    raise ValueError(f"Expected a theorem signature for {row['id']}")
                tail = stmt[m.end():]
                prefix = f"#formal_extract {json.dumps(row['id'])} unfold [{', '.join(args.unfold)}]"
                offset = len((generated + prefix).encode())
                mappings[row["id"]] = {"path": path, "content": content,
                    "generated_start": offset, "generated_end": offset + len(tail.encode()),
                    "original_start": len(content[:start + m.end()].encode()), "tail": tail}
                generated += prefix + tail + "\n"
                if ns:
                    generated += f"end {ns}\n"
                generated += "end\n\n"
            genpath = run / "batch_extract.lean"
            if args.reuse_lean_run:
                generated = (args.reuse_lean_run / "batch_extract.lean").read_text(encoding="utf-8")
                for row in group:
                    mapping = mappings[row["id"]]
                    prefix = f"#formal_extract {json.dumps(row['id'])} unfold [{', '.join(args.unfold)}]"
                    found = generated.find(prefix + mapping["tail"])
                    if found < 0:
                        raise ValueError("Replay input not found")
                    mapping["generated_start"] = len(generated[:found + len(prefix)].encode())
                    mapping["generated_end"] = mapping["generated_start"] + len(mapping["tail"].encode())
            genpath.write_text(generated, encoding="utf-8")
            print(f"Extracting {', '.join(r['id'] for r in group)}...", flush=True)
            if args.reuse_lean_run:
                out = (args.reuse_lean_run / "batch.stdout.log").read_text(encoding="utf-8")
                for suffix in ("stdout.log", "stderr.log", "process.json"):
                    shutil.copy2(args.reuse_lean_run / ("batch." + suffix), run / ("batch." + suffix))
                status = json.loads((run / "batch.process.json").read_text(encoding="utf-8"))
            else:
                status, out = command([lean, "-j1", genpath], ROOT, env, args.timeout, run / "batch")
            raw_results = {}
            for line in out.splitlines():
                if line.startswith("FORMAL_JSON:"):
                    raw = json.loads(line[len("FORMAL_JSON:"):])
                    raw_results[raw["id"]] = raw
            for row in group:
                item = {"id": row["id"], "title": row["title_zh"], "status": "failed"}
                if row["id"] in raw_results and status["exit_code"] == 0:
                    raw = raw_results[row["id"]]
                    folder = run / row["id"]
                    save(folder / "raw.json", raw)
                    data = enrich(raw, row, mappings[row["id"]], args.project)
                    mapping = mappings[row["id"]]
                    opt, opt_meta, processed = assess_adapter.build(data["syntax"], mapping["tail"], mapping["original_start"])
                    save(folder / "assess_opt.json", opt)
                    (folder / "operators.md").write_text(operator_report(opt), encoding="utf-8")
                    save(folder / "assess_adapter.json", opt_meta)
                    (folder / "assess_processed.jsonl").write_text("\n".join(processed) + "\n", encoding="utf-8")
                    save(folder / "syntax.json", data.pop("syntax"))
                    save(folder / "elaboration.json", data.pop("term_infos"))
                    save(folder / "structure.json", data)
                    split = conclusion_split.export(data, folder)
                    links = "\n## 结论切分\n\n[字母结构与可查询子树](conclusion/report.md)\n"
                    if (folder / "conclusion_expanded/report.md").exists():
                        links += "\n[定义展开后的切分](conclusion_expanded/report.md)\n"
                    (folder / "report.md").write_text(report(data) + links, encoding="utf-8")
                    nodes = list(walk(data["goal"]))
                    item.update(status="success", logical_nodes=len(nodes),
                                conclusion_formula=split["formula"], conclusion_blocks=len(split["blocks"]),
                                source_precision=dict(collections.Counter(n["source"]["precision"] for n in nodes)))
                else:
                    item["error"] = "Lean timeout" if status["timed_out"] else "Lean process failed or did not emit this case"
                manifest["cases"].append(item)
                save(run / "manifest.json", manifest)
        manifest["status"] = "success" if all(c["status"] == "success" for c in manifest["cases"]) else "partial_failure"
    except Exception as e:
        manifest.update(status="failed", error=str(e))
        (run / "error.log").write_text(traceback.format_exc(), encoding="utf-8")
    finally:
        save(run / "manifest.json", manifest)
        conclusion_split.write_index(run, manifest["cases"])
        lines = ["# 形式侧提取运行报告", "", f"状态：**{manifest['status']}**；时间：{stamp}（北京时间）。", "",
                 "[结论切分总览：字母表达与可查询子树](conclusions.md)", "",
                 f"执行模式：`{manifest.get('execution_mode', 'setup_failed')}`。" + (f" 重用 `{manifest['replayed_from']}` 的真实 Lean 输出，本次只更新后处理与报告。" if args.reuse_lean_run and manifest.get('replayed_from') else " 本次实际调用 Lean。"), "",
                 "| 命题 | 状态 | 逻辑节点（含展开） | 结果 |", "|---|---|---:|---|"]
        for c in manifest["cases"]:
            link = f"[{c['title']}]({c['id']}/report.md)" if c["status"] == "success" else c.get("error", "")
            lines.append(f"| {c['id']} | {c['status']} | {c.get('logical_nodes', '—')} | {link} |")
        if manifest.get("error"):
            lines += ["", "错误：" + manifest["error"]]
        lines += ["", "每条结果包含可读 Markdown、结构 JSON、源码语法树与 elaboration 信息。运行目录保留实际输入、stdout/stderr、超时与退出码；失败不会标记为成功。", ""]
        (run / "report.md").write_text("\n".join(lines), encoding="utf-8")
        save(ROOT / "latest.json", {"run": str(run), "status": manifest["status"]})
        print(f"Status: {manifest['status']}\nReport: {run / 'report.md'}", flush=True)
    return run if manifest["status"] == "success" else None


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
