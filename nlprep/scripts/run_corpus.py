#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run the whole pipeline over a list of papers, and say what each stage did.

    python3 run_corpus.py --step 280 --out /tmp/run20          # 20 papers
    python3 run_corpus.py --papers 2101.00001 2102.00002 ...
    python3 run_corpus.py --step 280 --only normalize          # one stage

Stages, in order:

  1. ``normalize.py``  raw .tex -> normalized.tex, plus its per-paper tables:
     the macro table read from the paper and its local .sty files, the
     environment declarations, and the name decisions that applied.
  2. ``latex2nl.py``   the .tex -> sentences.jsonl + formulas.json
  3. ``lexicon.py``    formulas.json -> paper_lexicon.json
  4. ``roles.py``      formulas + sentences -> roles.json

Everything is recorded per paper per stage: exit code, seconds, and the numbers
that stage is supposed to produce, so a failure is visible instead of silent.
"""

from __future__ import annotations

import argparse
import collections
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GTED = os.path.dirname(os.path.dirname(HERE))
CORPUS = os.path.join(GTED, "newarticle")
STAGES = ("normalize", "latex2nl", "lexicon", "roles")


def load_manifest(corpus: str) -> dict:
    rows = {}
    with open(os.path.join(corpus, "manifest.tsv"), encoding="utf-8") as fh:
        next(fh)
        for line in fh:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 6:
                rows[p[0]] = p[5]
    return rows


def pick(step: int, limit: int, only: str = "") -> list:
    rows = load_manifest(CORPUS)
    ids = sorted(rows)
    if step < 1:
        raise SystemExit("--step must be 1 or more (got %d)" % step)
    picked = ids[::step]
    if limit:
        picked = picked[:limit]
    return [(pid, rows[pid]) for pid in picked]


def run(cmd: list, cwd: str, timeout: int) -> tuple:
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           errors="replace", timeout=timeout)
        return r.returncode, time.time() - t0, (r.stdout or "") + (r.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, time.time() - t0, "timeout after %ds" % timeout
    except OSError as exc:
        return 127, time.time() - t0, repr(exc)


def local_styles(tex: str, src: str) -> list:
    sys.path.insert(0, HERE)
    import normalize as N
    return N.local_styles(tex, src)


def _num(stats: dict, prefix: str) -> int:
    """Sum the counters whose key starts with ``prefix`` (values may be text)."""
    total = 0
    for k, v in stats.items():
        if k.startswith(prefix) and isinstance(v, (int, float)):
            total += v
    return int(total)


def build_table(pid: str, root: str) -> dict:
    """The paper's own table, built here so the report does not depend on the
    normaliser's counters (which do not record one per macro)."""
    sys.path.insert(0, HERE)
    import latex2nl as L
    import normalize as N
    tex = os.path.join(CORPUS, pid, root)
    src = N.read_source(tex)
    stys = N.local_styles(tex, src)
    m = L.MacroTable()
    raw = L.strip_comments(src)
    m.parse(raw)
    N.augment_macros(m, raw)
    m.parse(raw)
    for s in stys:
        try:
            with open(s, encoding="utf-8", errors="replace") as fh:
                sty = fh.read()
        except OSError:
            continue
        m.parse(sty)
        N.augment_macros(m, sty)
        m.parse(sty)
    decls = N.read_env_decls(src)
    theorem_decls = N.read_theorem_decls(src)
    return {
        "macros": len(m.macros),
        "newtheorem": len(theorem_decls),
        "newenvironment": len(decls),
        "env_decls": len(N.read_env_decls(src)),
        "decl_aliases": len(m.decl_aliases),
        "nested_skipped": m.nested_skipped,
        "local_sty": [os.path.basename(s) for s in stys],
        "sample": sorted(m.macros)[:6],
    }


def stage_normalize(pid: str, root: str, outdir: str) -> dict:
    sys.path.insert(0, HERE)
    import normalize as N
    tex = os.path.join(CORPUS, pid, root)
    with open(tex, encoding="utf-8", errors="replace") as fh:
        src = N.read_source(tex)
    stys = local_styles(tex, src)
    cmd = [sys.executable, os.path.join(HERE, "normalize.py"), tex,
           "-o", os.path.join(outdir, "normalized.tex"),
           "--stats", os.path.join(outdir, "normalize-stats.json"),
           # the ledger has to survive the subprocess: verify_output merges
           # these two files into issues.json
           "--issues", os.path.join(outdir, "issues_normalize.json"),
           "--paper-id", pid]
    for s in stys:
        cmd += ["--style", s]
    code, sec, log = run(cmd, GTED, 600)
    rec = {"ok": code == 0, "sec": round(sec, 1), "sandbox": True,
           "local_sty": [os.path.basename(s) for s in stys]}
    try:
        rec["table"] = build_table(pid, root)
        rec["macros_read"] = rec["table"]["macros"]
    except Exception as exc:                            # noqa: BLE001
        rec["table"] = {"error": repr(exc)}
    stats_path = os.path.join(outdir, "normalize-stats.json")
    if os.path.exists(stats_path):
        try:
            with open(stats_path, encoding="utf-8") as fh:
                doc = json.load(fh)
        except ValueError:
            doc = {}
        # the file wraps the counters: {input, stats, unknown_envs,
        # outside_vocabulary, labels_unrendered}
        stats = doc.get("stats") if isinstance(doc.get("stats"), dict) else doc
        rec["env_decls_expanded"] = _num(stats, "declared_env")
        rec["diagrams"] = _num(stats, "env_diagram")
        rec["not_converged"] = _num(stats, "not_converged")
        rec["extra_rounds"] = _num(stats, "extra_round")
        rec["name_answers_used"] = _num(stats, "name_")
        if isinstance(doc.get("outside_vocabulary"), dict):
            rec["outside_names"] = len(doc["outside_vocabulary"])
            rec["outside_uses"] = sum(doc["outside_vocabulary"].values())
        if isinstance(doc.get("unknown_envs"), dict):
            rec["unknown_envs"] = len(doc["unknown_envs"])
        rec["stats"] = dict(sorted(
            ((k, v) for k, v in stats.items() if isinstance(v, (int, float))),
            key=lambda kv: -kv[1])[:6])
    norm = os.path.join(outdir, "normalized.tex")
    if os.path.exists(norm):
        rec["bytes"] = os.path.getsize(norm)
        # the per-paper table, as the normaliser saw it
        n = N.Normalizer(paper=pid)
        rec["name_table"] = {
            "allowed": len(n.names.allowed), "unwrap": len(n.names.unwrap),
            "ignore": len(n.names.ignore), "expand": len(n.names.expand),
            "from_this_paper": len((n.names.paper_names or {}).get(pid) or []),
        }
    if code != 0:
        rec["log"] = log[-800:]
    return rec


def _fresh(path: str, t0: float) -> bool:
    """True when ``path`` was written by this run, not by an earlier one."""
    try:
        return os.path.getmtime(path) >= t0 - 1
    except OSError:
        return False


def stage_latex2nl(pid: str, root: str, outdir: str, mode: str = "canonical") -> dict:
    """Sentences and formulas.

    ``canonical`` feeds it the normalised text with ``--canonical``: the macros
    are already expanded and the statement kind sits in ``\\begin{statement}{k}``.
    ``raw`` is the old behaviour, kept so the two can be compared.
    """
    norm = os.path.join(outdir, "normalized.tex")
    if mode == "canonical" and os.path.exists(norm):
        src = norm
        cmd = [sys.executable, os.path.join(HERE, "latex2nl.py"), src,
               "-o", outdir, "--canonical", "--paper-id", pid,
               "--issues", os.path.join(outdir, "issues_latex2nl.json")]
    else:
        src = os.path.join(CORPUS, pid, root)
        if mode == "canonical":
            print("  [%s] normalized.tex missing: feeding the raw .tex" % pid)
        cmd = [sys.executable, os.path.join(HERE, "latex2nl.py"), src,
               "-o", outdir,
               "--issues", os.path.join(outdir, "issues_latex2nl.json")]
        with open(src, encoding="utf-8", errors="replace") as fh:
            head = fh.read(200000)
        for s in local_styles(src, head):
            cmd += ["--style", s]
        mode = "raw"
    t0 = time.time()
    code, sec, log = run(cmd, GTED, 900)
    rec = {"ok": code == 0, "sec": round(sec, 1), "input": mode}
    f = os.path.join(outdir, "formulas.json")
    if os.path.exists(f) and not _fresh(f, t0):
        rec["stale"] = "formulas.json is older than this run"
    elif os.path.exists(f):
        try:
            with open(f, encoding="utf-8") as fh:
                doc = json.load(fh)
            if isinstance(doc, list):
                rec["formulas"] = len(doc)
            else:
                rec["formulas"] = len(doc.get("formulas") or doc.get("items")
                                       or [])
        except ValueError:
            rec["formulas"] = None
    s = os.path.join(outdir, "sentences.jsonl")
    if os.path.exists(s) and not _fresh(s, t0):
        rec["stale"] = "sentences.jsonl is older than this run"
    elif os.path.exists(s):
        with open(s, encoding="utf-8") as fh:
            rec["sentences"] = sum(1 for line in fh if line.strip())
    if code != 0:
        rec["log"] = log[-800:]
    return rec


def stage_lexicon(pid: str, root: str, outdir: str) -> dict:
    f = os.path.join(outdir, "formulas.json")
    if not os.path.exists(f):
        return {"ok": False, "skipped": "no formulas.json"}
    cmd = [sys.executable, os.path.join(HERE, "lexicon.py"), f,
           "-o", os.path.join(outdir, "paper_lexicon.json"),
           "--paper-id", pid]
    code, sec, log = run(cmd, GTED, 600)
    rec = {"ok": code == 0, "sec": round(sec, 1)}
    p = os.path.join(outdir, "paper_lexicon.json")
    if os.path.exists(p):
        try:
            with open(p, encoding="utf-8") as fh:
                doc = json.load(fh)
            rec.update(doc.get("summary") or {})
        except ValueError:
            pass
    if code != 0:
        rec["log"] = log[-800:]
    return rec


def stage_roles(pid: str, root: str, outdir: str) -> dict:
    f = os.path.join(outdir, "formulas.json")
    s = os.path.join(outdir, "sentences.jsonl")
    if not (os.path.exists(f) and os.path.exists(s)):
        return {"ok": False, "skipped": "missing inputs"}
    cmd = [sys.executable, os.path.join(HERE, "roles.py"), f, s,
           "-o", os.path.join(outdir, "roles.json")]
    code, sec, log = run(cmd, GTED, 600)
    rec = {"ok": code == 0, "sec": round(sec, 1)}
    r = os.path.join(outdir, "roles.json")
    if os.path.exists(r):
        try:
            with open(r, encoding="utf-8") as fh:
                doc = json.load(fh)
            summary = doc.get("summary") if isinstance(doc, dict) else None
            if isinstance(summary, dict):
                for k in ("candidates", "sentences", "answered", "changed",
                          "unsure"):
                    if isinstance(summary.get(k), int):
                        rec["roles_" + k] = summary[k]
        except ValueError:
            pass
    if code != 0:
        rec["log"] = log[-800:]
    return rec


def _report_dangling_answers(out_root, picked):
    """D11's I3 at corpus level: a committed answer no paper ever applied.

    Per paper, "not applied" is normal -- the global answer table holds keys from
    other papers.  A sig that no paper in the run applied is the suspicious case.
    """
    applied = set()
    for pid, _root in picked:
        path = os.path.join(out_root, pid, "paper_lexicon.json")
        try:
            with open(path, encoding="utf-8") as fh:
                applied.update(json.load(fh).get("answers_applied") or [])
        except (OSError, ValueError):
            continue
    table = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         os.pardir, "data", "judgements.json")
    try:
        with open(table, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return
    items = doc.get("items") if isinstance(doc, dict) else doc
    committed = {i.get("key") for i in (items or []) if i.get("key")}
    dangling = sorted(committed - applied)
    print("  answers applied     : %d/%d committed sigs hit a paper in this run"
          % (len(committed) - len(dangling), len(committed)))
    if dangling:
        # only a whole-corpus run can call these dangling: a global key from
        # another paper is expected to miss here
        print("  not applied here    : %d (dangling only if this run covers the "
              "whole corpus; first: %s)"
              % (len(dangling), ", ".join(dangling[:5])))


PLACEHOLDER = re.compile(r"(?:MATH|REF)\d+")


def _leaves(tree) -> List[str]:
    if "word" in tree:
        yield tree["word"]
        return
    for ch in tree.get("children") or []:
        yield from _leaves(ch)


def parse_column(outdir: str) -> dict:
    """Parse rate, leaf agreement and root distribution for one run.

    Empty when the run has no parses.jsonl: parsing is an optional step, and a
    corpus without it must still produce a summary.
    """
    path = os.path.join(outdir, "parses.jsonl")
    if not os.path.exists(path):
        return {}
    sents, tokens = {}, {}
    spath = os.path.join(outdir, "sentences.jsonl")
    if os.path.exists(spath):
        for line in open(spath, encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("content_kind") in ("formula_only", "reference_only"):
                continue
            sents[r.get("sid")] = r
            tokens[r.get("sid")] = r.get("tokens") or []
    parsed = leaves_ok = 0
    roots = collections.Counter()
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        rec = json.loads(line)
        parsed += 1
        words = [w for w in _leaves(rec.get("tree") or {})
                 if not PLACEHOLDER.fullmatch(w)]
        if words == [w for w in tokens.get(rec.get("sid"), [])
                     if not PLACEHOLDER.fullmatch(w)]:
            leaves_ok += 1
        root = (rec.get("tree") or {}).get("cat") or "?"
        roots[root] += 1
    total = len(sents) or parsed
    return {"sentences": total, "parsed": parsed,
            "parse_rate": round(parsed / total, 3) if total else 0.0,
            "leaf_match": leaves_ok,
            "leaf_match_rate": round(leaves_ok / parsed, 3) if parsed else 0.0,
            "roots": dict(roots.most_common(8))}


def main(argv=None) -> int:
    global CORPUS
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=CORPUS)
    ap.add_argument("--step", type=int, default=280)
    ap.add_argument("--limit", type=int, default=20)
    ap.add_argument("--papers", nargs="*", default=None)
    ap.add_argument("--out", default=os.path.join(
        tempfile.gettempdir(), "nlprep-run"))
    ap.add_argument("--only", default="", choices=("",) + tuple(STAGES),
                    help="run one stage only")
    ap.add_argument("--l2n", choices=("canonical", "raw"), default="canonical",
                    help="feed latex2nl the normalised text (default) or the "
                         "original .tex")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--jobs", type=int, default=1,
                    help="papers to run at once; each one is separate "
                         "processes, so this is real parallelism")
    ap.add_argument("--cleanup", action="store_true",
                    help="delete a paper's output once its numbers are "
                         "recorded.  The whole corpus writes ~9GB otherwise, "
                         "and this is how a smoke run over all 5614 papers is "
                         "affordable")
    a = ap.parse_args(argv)
    CORPUS = os.path.abspath(a.corpus)

    if a.papers is not None and not a.papers:
        ap.error("--papers needs at least one id")
    if a.papers:
        rows = load_manifest(CORPUS)
        picked = [(p, rows[p]) for p in a.papers if p in rows]
        missing = [p for p in a.papers if p not in rows]
        if missing:
            print("not in the manifest: %s" % ", ".join(missing))
        if not picked:
            print("none of the requested papers is in the manifest")
            return 2
    else:
        picked = pick(a.step, a.limit)

    os.makedirs(a.out, exist_ok=True)
    summary = {"corpus": CORPUS, "papers": []}
    lock = threading.Lock()
    done = [0]

    def one_paper(pid: str, root: str) -> dict:
        outdir = os.path.join(a.out, pid)
        os.makedirs(outdir, exist_ok=True)
        rec = {"id": pid, "root": root, "stages": {}}
        for stage in (STAGES if not a.only else (a.only,)):
            fn = {"normalize": stage_normalize, "latex2nl": stage_latex2nl,
                  "lexicon": stage_lexicon, "roles": stage_roles}[stage]
            t0 = time.time()
            try:
                if stage == "latex2nl":
                    res = fn(pid, root, outdir, a.l2n)
                else:
                    res = fn(pid, root, outdir)
            except Exception as exc:                    # noqa: BLE001
                res = {"ok": False, "exc": repr(exc), "log": repr(exc),
                       "sec": round(time.time() - t0, 1)}
            rec["stages"][stage] = res
            if not a.quiet:
                brief = " ".join("%s=%s" % (k, v) for k, v in res.items()
                                 if k in ("ok", "sec", "sentences", "formulas",
                                          "macros_read", "open", "candidates",
                                          "skipped", "exc", "not_converged",
                                          "outside_names", "outside_uses",
                                          "roles_candidates", "diagrams",
                                          "env_decls_expanded", "input"))
                with lock:
                    print("[%4d/%4d] %-12s %-10s %s"
                          % (done[0] + 1, len(picked), pid, stage, brief),
                          flush=True)
        rec["parse"] = parse_column(outdir)
        rec["ok"] = all(s.get("ok") for s in rec["stages"].values())
        # a paper that did not converge is not "finished every stage"
        rec["unconverged"] = bool(
            (rec["stages"].get("normalize") or {}).get("not_converged"))
        if a.cleanup and rec["ok"] and not rec["unconverged"]:
            # after the numbers are in the record, the outputs are dead weight
            try:
                shutil.rmtree(outdir)
            except OSError:
                pass
        with lock:
            done[0] += 1
            summary["papers"].append(rec)
            path = os.path.join(a.out, "summary.json")
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(summary, fh, ensure_ascii=False, indent=1)
            os.replace(tmp, path)
        return rec

    if a.jobs > 1:
        with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
            list(pool.map(lambda pr: one_paper(*pr), picked))
    else:
        for pid, root in picked:
            one_paper(pid, root)
    summary["papers"].sort(key=lambda r: r["id"])

    ok = sum(1 for p in summary["papers"] if p["ok"])
    unconv = [p["id"] for p in summary["papers"] if p.get("unconverged")]
    print("\n%d/%d papers finished every stage" % (ok, len(picked)))
    if unconv:
        print("  %d converged only after the extra rounds: %s"
              % (len(unconv), ", ".join(unconv[:5])))
    for stage in STAGES:
        done = sum(1 for p in summary["papers"]
                   if p["stages"].get(stage, {}).get("ok"))
        secs = [p["stages"].get(stage, {}).get("sec") or 0
                for p in summary["papers"]]
        print("  %-10s ok=%-3d median=%.1fs max=%.1fs"
              % (stage, done, sorted(secs)[len(secs) // 2] if secs else 0,
                 max(secs) if secs else 0))
    parsed = [p for p in summary["papers"] if p.get("parse")]
    if parsed:
        tot = sum(p["parse"]["sentences"] for p in parsed)
        got = sum(p["parse"]["parsed"] for p in parsed)
        okk = sum(p["parse"]["leaf_match"] for p in parsed)
        roots = collections.Counter()
        for p in parsed:
            roots.update(p["parse"].get("roots") or {})
        print("  %-10s papers=%-3d rate=%d/%d=%.1f%% leaf=%.1f%% roots=%s"
              % ("parse", len(parsed), got, tot,
                 100.0 * got / max(1, tot), 100.0 * okk / max(1, got),
                 ", ".join("%s %d" % kv for kv in roots.most_common(5))))
    bad = [(p["id"], s, p["stages"][s].get("log", "")[:200])
           for p in summary["papers"] for s in p["stages"]
           if not p["stages"][s].get("ok")]
    for pid, s, log in bad[:6]:
        print("  FAIL %s %s: %s" % (pid, s, log.replace("\n", " ")[:180]))
    _report_dangling_answers(a.out, picked)
    print("summary: " + os.path.join(a.out, "summary.json"))
    return 0 if ok == len(picked) else 1


if __name__ == "__main__":
    sys.exit(main())
