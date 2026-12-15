#!/usr/bin/env python3
"""Judge one paper item against every declaration group that claims it.

The unit is the item, not the pair.  A sentence split across two declarations
looks weaker than the whole when each half is judged alone, which is the error
this is here to remove.  So one call gets one item, all its groups, and answers
the four dimensions plus the joint verdict:

    structure        whole / nl_embedded_in_fl / fl_embedded_in_nl / overlap / none
    location         parameter / hypothesis / quantifier / definition / conclusion /
                     proof_step / notation (n/a unless the content is embedded)
    semantic         equivalent / fl_stronger / fl_weaker / mismatch / unknown, or
                     consistent for content that asserts nothing
    joint_coverage   complete / partial / uncovered / unknown, for the groups together
    joint_semantic   the same vocabulary, for the groups together

Cache one validated reply per complete input, not per group or shard. A change
in the candidate set invalidates even the unchanged pairs' joint verdict.
The legacy CLI writes a current snapshot per shard; no failed answer goes in
that snapshot or the shared cache.

    python3 judge_embed.py --dry-run
    python3 judge_embed.py --shard 0/3
"""
import argparse
import glob
import gzip
import hashlib
import json
import os
import re
import sys
import tempfile
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import candidates as C  # noqa: E402

ROOT = "out/prose-roles"
RUN = os.environ.get("NL_PREP_RUN", "")
PROTOCOL_VERSION = 5

SYSTEM = """A sentence from a mathematics paper is set against one or more groups of
Lean declarations. Clustering is only a retrieval heuristic; members need not be equivalent. Together the groups may cover the sentence, or only part of it.

Answer per group, then answer for the groups together.

Per group:
- "structure": "whole" (the group states what the sentence states),
  "nl_embedded_in_fl" (the sentence's content sits inside this declaration: as a
  parameter, hypothesis, definition body, part of the conclusion, or a step inside
  its proof), "fl_embedded_in_nl" (the group covers part of the sentence),
  "overlap" (shared content, neither contains the other), "none" (unrelated).
- "location": "parameter", "hypothesis", "quantifier", "definition",
  "conclusion", "proof_step", "notation", or "n/a" when structure is "whole" or
  "none". For either embedding direction and overlap give a real location.
- "semantic": "equivalent", "fl_stronger", "fl_weaker", "mismatch", "unknown".
  If the matched content is not a proposition (a parameter, a notation, a
  definition), answer "consistent", "mismatch", or "unknown" instead -- do not
  assign strength to something that asserts nothing.
- "nl_span": words copied from the sentence. "fl_span": words copied from that
  group's statements. Both at most 30 words, nonempty and verbatim, except that
  for "none" give empty spans, location "n/a" and semantic "unknown".
  For parameter, notation or definition use only consistent, mismatch or unknown.

For the groups together:
- "joint_coverage": do they express everything the sentence expresses?
  "complete", "partial", "uncovered", "unknown".
- "joint_semantic": "equivalent", "fl_stronger", "fl_weaker", "mismatch", "unknown".
  For non-propositions "consistent" is also allowed. For no relevant groups
  give joint_coverage "uncovered" and joint_semantic "unknown". Do not report
  uncovered when a relevant group exists. A whole equivalent match covers the item.
- "missing_content": what the sentence says that no group expresses. Empty when
  complete.
- "differences": what any group says differently -- an added hypothesis, a dropped
  condition, a changed domain.

Notation, and what a statement is really about:
- The same symbol can mean different things in different places, and even twice in
  one formula. Papers identify an object with its coordinates, invoke natural
  isomorphisms, and reuse notation for a restriction or a coercion without saying
  so. Read what the words mean here, not what the letters spell.
- NL and FL may represent the same object differently (a manifold point against its
  coordinates, a set against its image, a function against its composition with a
  chart). That is not a difference in content. But a change of representation is
  not free either: check that whatever the transformation needs -- a chart that
  covers the point, an isomorphism that exists, a Jacobian or density factor --
  holds on both sides.
- Where the two sides say the same thing in different words, judge the
  mathematics and not the spelling: a claim stated after a reparametrisation, an
  inequality written the other way round, or a hypothesis folded into the type is
  still the same claim. Reserve "unknown" for the case where two readings both fit
  the text, they would lead to different verdicts, and what you were given cannot
  separate them.

Rules:
- Covering jointly is not a union of clauses: "exists x, P and Q" is not
  "exists x, P" together with "exists y, Q", because the witness may differ. When
  a shared object or quantifier scope cannot be matched, say "partial".
- Judge only from the text given. If a definition is missing and the answer
  depends on it, say "unknown" rather than guessing.
- Return every group id from the input, exactly once.
- "required_context" says what would make a judgement firmer. Fill it whenever you
  know what is missing, but still give the judgement the evidence supports. It is
  not a way to decline: answer "unknown" only under the condition above.

Answer as JSON:
{"matches": [{"id": "...", "structure": "...", "location": "...",
"semantic": "...", "nl_span": "...", "fl_span": "...", "why": "..."}],
 "joint_coverage": "...", "joint_semantic": "...",
 "missing_content": ["..."], "differences": ["..."]}"""


def expand(text, fmap):
    def sub(m):
        f = fmap.get(m.group(0))
        if not f:
            return m.group(0)
        if m.group(0).startswith("REF"):
            tgt = f.get("ref_target") or f.get("label")
            return "[%s]" % (tgt or f.get("raw") or m.group(0))
        return "$%s$" % (f.get("expanded") or f.get("raw") or m.group(0))
    return re.sub(r"\b(?:MATH|REF)\d+\b", sub, text or "")


def load_jsonl(path):
    with open(path, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def item_files(root):
    current = os.path.join(root, "items-current.jsonl")
    if os.path.isfile(current):
        return [current]
    return sorted(glob.glob(os.path.join(root, "items-*.jsonl")))


def texts_of_items(root=None, run=None):
    root, run = root or ROOT, run or RUN
    out = {}
    fmap = {}
    p = os.path.join(run, "formulas.json.gz")
    if os.path.exists(p):
        fmap = {f["id"]: f for f in json.load(gzip.open(p, "rt", encoding="utf-8"))
                if f.get("id")}
    sp = os.path.join(run, "sentences.jsonl.gz")
    if os.path.exists(sp):
        for line in gzip.open(sp, "rt", encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                out[r["sid"]] = expand(r.get("text"), fmap)
    paths = item_files(root)
    if not os.path.exists(os.path.join(root, "items-current.jsonl")):
        paths.extend(sorted(glob.glob(os.path.join(root, "proofs-*.jsonl"))))
    for path in paths:
        for r in load_jsonl(path):
            out[r["sid"]] = expand(r.get("text"), fmap)
    return out


def groups_of_decls(root=None):
    """Group id to full member statements -- no truncation."""
    root = root or ROOT
    decls = json.load(open(os.path.join(root, "lean-statements.json"),
                           encoding="utf-8"))
    by = {}
    for d in decls:
        by.setdefault(d.get("full_name") or d["name"], []).append(d)
    plan = json.load(open(os.path.join(root, "align-plan.json"), encoding="utf-8"))
    out = {}
    for g in plan.get("groups") or []:
        body = []
        for m in g["members"]:
            if m not in by:
                raise ValueError("missing group member: " + m)
            for d in by[m]:
                body.append("%s : %s" % (d.get("name") or m,
                                         d.get("statement") or ""))
        out[g["group"]] = "\n".join(body)
    return out


DEF_FILES = ("lean-defs.json",)


def defs_index(root=None):
    """Definition bodies from the sources, keyed by qualified name.

    lean-statements.json records a definition's type only -- `HasQuadSolution ...
    : Prop` -- which cannot tell a judge what the predicate means.  The bodies come
    from lean-defs.json, which reads them out of the .lean files.
    """
    out = {}
    root = root or ROOT
    for name in DEF_FILES:
        p = os.path.join(root, name)
        if not os.path.exists(p):
            continue
        for full, d in json.load(open(p, encoding="utf-8")).items():
            out[full] = d
    return out


def group_members(root=None):
    """Group id -> declaration names, as the clustering plan recorded them."""
    root = root or ROOT
    p = os.path.join(root, "align-plan.json")
    if not os.path.exists(p):
        return {}
    plan = json.load(open(p, encoding="utf-8"))
    return {g["group"]: list(g.get("members") or [])
            for g in (plan.get("groups") or [])}


def _short_env_name(full, prefix):
    if prefix and full.startswith(prefix + "."):
        return full[len(prefix) + 1:]
    marker = prefix + "."
    pos = full.rfind(marker) if prefix else -1
    return full[pos + len(marker):] if pos >= 0 else full


def _env_definitions(root, members):
    """Follow the real type/definition edges from the compiled environment."""
    backend_path = os.path.join(root, "lean-backend.json")
    if os.path.exists(backend_path):
        try:
            chosen = json.load(open(backend_path, encoding="utf-8")).get("backend")
        except (OSError, ValueError):
            chosen = None
        if chosen not in (None, "env"):
            return None
    p = os.path.join(root, "lean-env.json")
    if not os.path.exists(p):
        return None
    try:
        doc = json.load(open(p, encoding="utf-8"))
        rows = doc.get("declarations") or []
        by_full = {r["full_name"]: r for r in rows}
        prefix = doc.get("prefix") or ""
        stmts = json.load(open(os.path.join(root, "lean-statements.json"),
                               encoding="utf-8"))
        full_of = {}
        for d in stmts:
            full = d.get("full_name") or d["name"]
            full_of[full] = full
            # Old/offline callers may still pass the display name; do not use
            # it to override an exact full-name entry.
            if d.get("name"):
                full_of.setdefault(d["name"], full)
    except (OSError, ValueError, KeyError):
        return None
    queue = []
    for m in members:
        full = full_of.get(m) or (m if m in by_full else None)
        if not full:
            continue
        e = by_full.get(full)
        if not e:
            continue
        queue.extend(e.get("type_deps") or [])
        if e.get("kind") in ("defn", "opaque", "inductive"):
            queue.extend(e.get("value_deps") or [])
    seen, out = set(), []
    while queue:
        dep = queue.pop(0)
        if dep in seen:
            continue
        seen.add(dep)
        node = by_full.get(dep)
        if not node:
            continue
        if node.get("kind") in ("defn", "opaque", "inductive"):
            name = _short_env_name(node["full_name"], prefix)
            body = "%s : %s" % (name, node.get("type") or "")
            if node.get("value"):
                body += " := " + node["value"]
            out.append(body)
            # Definitions used by a definition are useful context too.  Bodies
            # are never cut: the judge must be able to read a whole definition.
            queue.extend(node.get("type_deps") or [])
            queue.extend(node.get("value_deps") or [])
    return out


def definitions_for(groups, index, root=None, members=None):
    """Definitions used by the groups, from environment edges when available.

    The old fallback matched short names in the statement text; it is kept only
    for source-only work directories that predate `lean-env.json`.
    """
    if root and members and os.path.exists(os.path.join(root, "lean-env.json")):
        got = _env_definitions(root, [m for ms in members.values() for m in ms])
        if got is not None:
            return got
    names = set(re.findall(r"[\w']+", "\n".join(body for _, body in groups)))
    return [d["body"] for full, d in sorted(index.items())
            if full.rsplit(".", 1)[-1] in names]


def bindings_index(root=None):
    """Paper-side definitions, assumptions and conventions, in order."""
    root = root or ROOT
    p = os.path.join(root, "bindings.jsonl")
    if not os.path.exists(p):
        return []
    return load_jsonl(p)


def meta_of_items(root=None, run=None):
    """Section and position of each sentence, for scope selection."""
    root, run = root or ROOT, run or RUN
    out = {}
    p = os.path.join(run, "sentences.jsonl.gz")
    if not os.path.exists(p):
        return out
    for i, line in enumerate(gzip.open(p, "rt", encoding="utf-8")):
        if not line.strip():
            continue
        r = json.loads(line)
        out[r["sid"]] = {"section": r.get("section") or "", "index": i,
                         "env": r.get("env") or "", "unit": r.get("unit")}
    # prop: 条目由若干句子组成，借第一句的章节与位置
    for p in item_files(root):
        if not os.path.exists(p):
            continue
        for it in load_jsonl(p):
            first = (it.get("sids") or [None])[0]
            if first and first in out:
                out[it["sid"]] = dict(out[first])
    return out


def bindings_for(item, binds, meta, limit=6):
    """Material visible at this item: its own section first, then the whole paper.

    Papers reuse symbols and switch between an object and its coordinates without
    saying so, so this does not try to work out which one a symbol means -- it puts
    every plausible definition in front of the judge and lets it read them.
    """
    me = meta.get(item["nl_id"]) or {}
    section = me.get("section") or ""
    here, anywhere = [], []
    for b in binds:
        if b["source_id"] == item["nl_id"]:
            continue
        if b.get("index", -1) >= me.get("index", 0):
            continue
        if b.get("scope") == "environment" and b.get("unit") != me.get("unit"):
            continue
        if b.get("scope") == "document":
            anywhere.append(b)
        elif section and b.get("section") == section:
            here.append(b)
    picked = anywhere + here[-limit:]
    return ["%s [%s] %s" % (b["source_id"], b["kind"],
                            b.get("text") or "")
            for b in picked]



def work_items(root=None, run=None):
    root, run = root or ROOT, run or RUN
    rows = load_jsonl(os.path.join(root, "candidates.jsonl"))
    texts = texts_of_items(root, run)
    gbody = groups_of_decls(root)
    index = defs_index(root)
    gmembers = group_members(root)
    binds = bindings_index(root)
    for b in binds:
        b["text"] = texts.get(b["source_id"]) or b.get("text", "")
    meta = meta_of_items(root, run)
    buckets = {}
    for r in rows:
        if r.get("kind") != "pair":
            continue
        buckets.setdefault(r["nl_id"], []).append(r["fl_id"])
    items = []
    for nl, fls in sorted(buckets.items()):
        text = texts.get(nl) or ""
        if not text or set(fls) - gbody.keys():
            raise ValueError("missing text or candidate group for %s" % nl)
        groups = [(fl, gbody[fl]) for fl in sorted(set(fls))]
        members = {fl: gmembers.get(fl, []) for fl in sorted(set(fls))}
        items.append({"nl_id": nl, "text": text, "groups": groups,
                      "defs": definitions_for(groups, index, root, members),
                      "binds": bindings_for({"nl_id": nl}, binds, meta)})
    return items


def build_prompt(item, with_defs=True):
    groups = "\n\n".join("[%s]\n%s" % (gid, body) for gid, body in item["groups"])
    head = "SENTENCE [%s]:\n%s\n\nGROUPS:\n%s" % (item["nl_id"], item["text"],
                                                    groups)
    defs = item.get("defs") or []
    if with_defs and defs:
        head += "\n\nDEFINITIONS USED ABOVE:\n%s" % "\n".join(defs)
    binds = item.get("binds") or []
    if binds:
        head += ("\n\nFROM THE PAPER, EARLIER OR NEARBY:\n%s"
                 % "\n".join(binds))
    return head


def call(cfg, user, timeout=600, attempts=3, max_tokens=2000):
    url = cfg["base"].rstrip("/") + "/chat/completions"
    payload = {"model": cfg["model"], "temperature": 0, "max_tokens": max_tokens,
               "messages": [{"role": "system", "content": SYSTEM},
                            {"role": "user", "content": user}]}
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": "Bearer " + cfg["key"]})
    text = ""
    for i in range(attempts):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                out = json.loads(r.read().decode())
            text = (out.get("choices") or [{}])[0].get("message", {}).get(
                "content", "")
            break
        except Exception as exc:  # noqa: BLE001
            print("   请求失败 %s（%d/%d）" % (type(exc).__name__, i + 1, attempts),
                  flush=True)
    else:
        return None, "request_failed"
    if not isinstance(text, str):
        return None, "parse_failed"
    try:
        return json.loads(re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())), "ok"
    except ValueError:
        return None, "parse_failed"


def flat(text):
    """Collapse whitespace for substring checks."""
    return re.sub(r"\s+", " ", text or "").strip()


def norm(value, allowed):
    """Keep a value the schema allows; drop filler.

    "none" is a real structure value -- the pair is unrelated -- so it must not be
    treated as filler here.  Earlier this returned None for it, which turned every
    unrelated pair into a parse failure and hid them from every count.
    """
    if not isinstance(value, str):
        return None
    v = value.strip().lower().replace("-", "_")
    if v in ("", "na", "n/a"):
        return None
    return v if v in allowed else None


def _canonical(item):
    if not isinstance(item, dict) or not all(
            isinstance(item.get(k), str) and item[k].strip() for k in ('nl_id', 'text')):
        raise ValueError('missing nl_id or text')
    groups = item.get('groups')
    if not isinstance(groups, (list, tuple)) or not groups:
        raise ValueError('empty candidate set')
    seen = set()
    for pair in groups:
        if (not isinstance(pair, (tuple, list)) or len(pair) != 2 or
                not all(isinstance(x, str) and x.strip() for x in pair) or pair[0] in seen):
            raise ValueError('invalid or duplicate group')
        seen.add(pair[0])
    for field in ('defs', 'binds'):
        seq = item.get(field, [])
        if not isinstance(seq, (tuple, list)) or not all(isinstance(x, str) for x in seq):
            raise ValueError('invalid ' + field)
    return dict(item, groups=sorted(groups, key=lambda p: p[0]))


def input_hash(item, cfg):
    """Include the data and the effective prompt, never credentials or shard names."""
    item = _canonical(item)
    if not isinstance(cfg.get('model'), str) or not cfg['model'].strip():
        raise ValueError('missing model')
    payload = [PROTOCOL_VERSION, SYSTEM, cfg['model'], item, build_prompt(item)]
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True,
                                     separators=(',', ':')).encode()).hexdigest()


def _span(x, field, source, optional):
    span = x.get(field, '')
    if not isinstance(span, str):
        raise ValueError('invalid_evidence: ' + field)
    span = flat(span)
    if (not span and not optional) or span not in flat(source) or len(span.split()) > 30:
        raise ValueError('invalid_evidence: %s for %s' % (field, x['id']))
    return span


def judge_item(item, data):
    """Validate a whole response. A partial response is not a joint judgement."""
    if not isinstance(data, dict) or data.get('nl_id', item['nl_id']) != item['nl_id']:
        raise ValueError('invalid response or nl_id')
    raw = data.get('matches', data.get('items'))
    if not isinstance(raw, list) or not all(isinstance(x, dict) and
                                            isinstance(x.get('id'), str) for x in raw):
        raise ValueError('invalid matches')
    by = {x['id']: x for x in raw}
    if len(by) != len(raw) or set(by) != set(dict(item['groups'])):
        raise ValueError('missing, extra or duplicate group ids')
    coverage = norm(data.get('joint_coverage'), C.COVERAGES)
    joint = norm(data.get('joint_semantic'), C.SEMANTICS)
    if not coverage or not joint:
        raise ValueError('invalid joint_coverage or joint_semantic')
    evidence = {}
    for field in ('missing_content', 'differences', 'required_context'):
        values = data.get(field, [])
        if not isinstance(values, list) or not all(isinstance(s, str) for s in values):
            raise ValueError('invalid ' + field)
        evidence[field] = values
    if coverage == 'complete' and evidence['missing_content']:
        raise ValueError('complete but missing content')
    recs = []
    relevant = False
    for gid, body in item['groups']:
        x = by[gid]
        structure = norm(x.get('structure'), C.STRUCTURES)
        location = norm(x.get('location'), C.LOCATIONS)
        semantic = norm(x.get('semantic'), C.SEMANTICS)
        why = x.get('why', '')
        if not structure or not semantic or not isinstance(why, str):
            raise ValueError('invalid local judgement: ' + gid)
        if structure in ('whole', 'none'):
            if x.get('location') not in (None, '', 'na', 'n/a', 'N/A'):
                raise ValueError('unexpected location: ' + gid)
        elif not location:
            raise ValueError('missing or invalid location: ' + gid)
        if location in ('parameter', 'notation', 'definition') and semantic not in (
                'consistent', 'mismatch', 'unknown'):
            raise ValueError('invalid non-propositional semantic: ' + gid)
        unrelated = structure == 'none'
        if unrelated and semantic != 'unknown':
            raise ValueError('unrelated group cannot have semantic alignment')
        if structure == 'whole' and semantic in ('equivalent', 'consistent') and coverage != 'complete':
            raise ValueError('whole equivalent match without complete coverage')
        relevant |= not unrelated
        recs.append(C.record(item['nl_id'], gid, 'judge-embed', judgement={
            'structure': structure, 'location': location, 'semantic': semantic,
            'joint_coverage': coverage, 'joint_semantic': joint,
        }, evidence=dict(evidence, nl_span=_span(x, 'nl_span', item['text'], unrelated),
                         fl_span=_span(x, 'fl_span', body, unrelated), why=why),
            provenance={'stage': 'judge-embed', 'version': PROTOCOL_VERSION}))
    if (relevant == (coverage == 'uncovered') or (not relevant and joint != 'unknown')):
        raise ValueError('joint verdict inconsistent with relevant group set')
    return recs


def _atomic_write(path, content):
    directory = os.path.dirname(path) or '.'
    os.makedirs(directory, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=directory,
                                     delete=False) as tmp:
        try:
            tmp.write(content)
            tmp.flush()
            os.fsync(tmp.fileno())
            tmp.close()
            os.replace(tmp.name, path)
        finally:
            if os.path.exists(tmp.name):
                os.unlink(tmp.name)


def evaluate(item, cfg, cache_dir, invoke=None):
    """Return all records or raise. Revalidate cached responses before use."""
    item = _canonical(item)
    digest = input_hash(item, cfg)
    path = os.path.join(cache_dir, digest + '.json')

    def parse(data):
        recs = judge_item(item, data)
        for rec in recs:
            rec['provenance'].update(input_hash=digest, model=cfg['model'])
        return recs

    try:
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
        if isinstance(doc, dict) and doc.get('input_hash') == digest:
            return parse(doc.get('response'))
    except (FileNotFoundError, ValueError):
        pass
    try:
        data, status = (invoke or call)(cfg, build_prompt(item))
    except Exception as exc:
        raise RuntimeError('request_failed: ' + type(exc).__name__) from exc
    if status != 'ok':
        raise RuntimeError('judge-embed: %s' % status)
    recs = parse(data)
    _atomic_write(path, json.dumps({'input_hash': digest, 'response': data}, ensure_ascii=False))
    return recs


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--root', default=ROOT)
    ap.add_argument('--run', default=RUN)
    ap.add_argument('--shard', default='0/1')
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--batch', type=int, default=1, help='兼容旧命令；每个条目独立判定')
    ap.add_argument('--model', default='')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--no-defs', action='store_true')
    ap.add_argument('--cache-dir')
    a = ap.parse_args(argv)
    if not re.fullmatch(r'[0-9]+/[1-9][0-9]*', a.shard):
        ap.error('invalid --shard')
    i, n = map(int, a.shard.split('/'))
    if i >= n or a.limit < 0 or a.batch < 1:
        ap.error('invalid shard, limit or batch')
    items = work_items(a.root, a.run)
    mine = items[i::n]
    if a.no_defs:
        mine = [dict(it, defs=[]) for it in mine]
    out = os.path.join(a.root, 'embed-%dof%d.jsonl' % (i, n))
    cache = a.cache_dir or os.path.join(a.root, '.cache', 'judge-embed')
    print('条目 %d，分片 %s 共 %d 条' % (len(items), a.shard, len(mine)))
    if a.dry_run:
        if mine:
            print(build_prompt(mine[0]))
        print('dry-run：会写 %s' % out)
        return 0
    import pending_names
    cfg = dict(pending_names.backend_config())
    if a.model:
        cfg['model'] = a.model
    failed, records = 0, []
    for k, it in enumerate(mine, 1):
        if a.limit and k > a.limit and not os.path.exists(
                os.path.join(cache, input_hash(it, cfg) + '.json')):
            continue
        try:
            records.extend(evaluate(it, cfg, cache))
        except (ValueError, RuntimeError) as exc:
            failed += 1
            print('%d/%d %s: %s' % (k, len(mine), it['nl_id'], exc), flush=True)
            continue
        print('%d/%d %s: ok' % (k, len(mine), it['nl_id']), flush=True)
    _atomic_write(out, ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records))
    print('写入 %s，失败条目 %d' % (out, failed))
    return int(bool(failed))


if __name__ == '__main__':
    sys.exit(main())
