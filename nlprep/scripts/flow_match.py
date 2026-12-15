"""Search both sides of one frozen residual set, then audit the new residuals."""
from collections import defaultdict
from functools import partial
import math
import re

import candidates as C
import judge_embed as J
from flow_io import batch, chunks, lines

SCAN = '''Stage: scan. For each paper target propose all plausible Lean group ids in context.
Include partial and embedded mathematical content, not merely shared vocabulary.
Return JSON {"items":[{"id":"target id","groups":[],"why":"reason"}]}. Return each target exactly once.'''
NL = '''Stage: reverse. Locate each paper target in the Lean context, including definitions,
parameters, hypotheses, reparametrisations, parts of results and possible weakenings.
Return JSON {"items":[{"id":"target id","groups":[],"why":"reason"}]}. Only use context ids.
Include every target exactly once. Empty is valid. Do not infer unseen proof steps.'''
FL = '''Stage: reverse_fl. Locate each Lean group in this paper fragment. Include plausible
partial or embedded correspondences. For each hit quote a contiguous substring of that
particular paper entry. Use only context ids. Return each target exactly once as JSON
{"items":[{"id":"group id","hits":[{"sid":"paper id","quote":"verbatim"}],"why":"reason"}]}.
Use [] for no hits.'''

STOP_WORDS = {
    'the', 'and', 'for', 'with', 'that', 'this', 'from', 'have', 'has', 'are',
    'is', 'be', 'of', 'in', 'to', 'a', 'an', 'on', 'by', 'or', 'as', 'at',
    'we', 'our', 'it', 'its', 'all', 'any', 'not', 'if', 'then', 'let',
    'there', 'exists', 'such', 'where', 'which', 'can', 'will', 'also',
}


def lexical_terms(text):
    words = re.findall(r"[A-Za-z][A-Za-z0-9_]{2,}", text or "")
    return {w.lower() for w in words if w.lower() not in STOP_WORDS}

LABELS = {
    'nl': ('not_mathematical', 'duplicate', 'out_of_scope', 'possible_omission',
           'unresolved_match', 'unknown'),
    'fl': ('technical', 'variant', 'library_support', 'possible_addition',
           'unresolved_match', 'unknown'),
}


def audit_prompt(side):
    return f'''Stage: audit_{side}. Review each remaining {side} target after both searches.
Use its text and latest judgements. Explain what remains unaccounted for. Lack of a match
is not evidence of an error, implicit coverage, or exclusion from scope. Use unresolved_match
for plausible missed links, unknown for insufficient information. Only suggest possible_omission
or possible_addition with positive evidence. For duplicate or variant give the exact related
node id in where. Use only {LABELS[side]}. Return each target once as JSON
{{"items":[{{"id":"target id","label":"...","why":"reason","where":""}}]}}.'''


def valid_groups(r, context):
    ids = r.get('groups')
    return isinstance(ids, list) and all(isinstance(g, str) and g in context for g in ids)


def valid_hits(r, context):
    hits = r.get('hits')
    return isinstance(hits, list) and all(
        isinstance(h, dict) and h.get('sid') in context and isinstance(h.get('quote'), str)
        and J.flat(h['quote']) and J.flat(h['quote']) in J.flat(context[h['sid']]) for h in hits)


def residual(nl, fl, pairs):
    """An unidentified group or a local match is not a fully resolved paper item."""
    left, right = set(nl), set(fl)
    for row in pairs:
        j = row['judgement']
        if row['status'] != 'success' or j.get('structure') in (None, 'none'):
            continue
        if j.get('joint_coverage') == 'complete' and j.get('joint_semantic') not in (None, 'unknown'):
            left.discard(row['nl_id'])
        if (j['structure'] in ('whole', 'fl_embedded_in_nl')
                and j['semantic'] not in (None, 'unknown')):
            right.discard(row['fl_id'])
    return left, right


class Matching:
    def __init__(self, root, run, progress, cfg, invoke, judge_call, nodes, groups):
        self.root, self.run, self.progress = root, run, progress
        self.cfg, self.judge_call = cfg, judge_call
        self.ask = partial(batch, cfg, root / '.cache' / 'lookup', invoke)
        self.nl = {n['sid']: n['expanded'] for n in nodes}
        self.fl = J.groups_of_decls(str(root))
        self.names = {g['group']: g['members'] for g in groups}
        if set(self.fl) != set(self.names):
            raise ValueError('group index mismatch')
        self.proposals = defaultdict(list)
        self.results = {}
        self.history = {}
        self.audits = []
        self.seed_used = False
        self.full_scan_done = False

    def add(self, record):
        key = C.key(record)
        if key[0] not in self.nl or key[1] not in self.fl:
            raise ValueError('unknown candidate: %s' % (key,))
        if record not in self.proposals[key]:
            self.proposals[key].append(record)


    def seed(self, top=5, min_score=0.08):
        """Cheap lexical seed for high-level proposition/definition nodes.

        This replaces the full NL x FL model scan as the normal starting point.
        It proposes a small number of pairs from an item's own words; the judge
        still has to confirm them and dependency propagation does the expansion.
        If it returns no links the caller falls back to the full scan.
        """
        items = sorted(s for s in self.nl if s.startswith("prop:"))
        if not items:
            items = sorted(self.nl)
        gterms = {gid: lexical_terms(body) for gid, body in self.fl.items()}
        records = []
        for sid in items:
            ts = lexical_terms(self.nl.get(sid, ""))
            if not ts:
                continue
            scored = []
            for gid, gs in gterms.items():
                if not gs:
                    continue
                common = len(ts & gs)
                if not common:
                    continue
                score = common / math.sqrt(len(ts) * len(gs))
                if score >= min_score:
                    scored.append((score, gid))
            for score, gid in sorted(scored, reverse=True)[:top]:
                rec = C.record(sid, gid, 'seed',
                               evidence={'score': round(score, 4),
                                         'why': 'lexical overlap'})
                self.add(rec)
                records.append(rec)
        lines(self.root / 'seed.jsonl', records)
        return {'targets': len(items), 'links': len(records)}

    def search(self, stage, remaining):
        left, right = remaining
        if stage == 'reverse_fl':
            queries = {g: self.fl[g] for g in sorted(right)}
            context, system, valid = self.nl, FL, valid_hits
        else:
            queries = {s: self.nl[s] for s in self.nl if s in left}
            context = self.fl
            system, valid = (SCAN if stage == 'scan' else NL), valid_groups
        tasks = [(system, q, chunk, valid) for chunk in chunks(context, 100, 5000)
                 for q in chunks(queries, 5, 3000)]
        records = []
        for replies in self.progress.parallel(self.ask, tasks):
            for r in replies:
                if stage == 'reverse_fl':
                    links = [(h['sid'], r['id'], h['quote']) for h in r['hits']]
                else:
                    links = [(r['id'], g, '') for g in dict.fromkeys(r['groups'])]
                for sid, gid, quote in links:
                    rec = C.record(sid, gid, stage, evidence={'quote': quote, 'why': r.get('why', '')})
                    self.add(rec)
                    records.append(rec)
        lines(self.root / (stage + '.jsonl'), records)
        return {'targets': len(queries), 'links': len(records)}

    def merge(self):
        rows, hist = [], []
        for key, sources in sorted(self.proposals.items()):
            row = dict(self.results.get(key, sources[0]), kind='pair',
                       sources=sorted({s['source'] for s in sources}), fl_members=self.names[key[1]])
            rows.append(row)
            hist.extend(sources)
        hist.extend(self.history.values())
        lines(self.root / 'candidates.jsonl', rows + self.audits)
        lines(self.root / 'candidates-history.jsonl', hist + self.audits)
        return rows

    def judge(self):
        self.merge()
        items = J.work_items(str(self.root), str(self.run))
        expected = {(it['nl_id'], g) for it in items for g, _ in it['groups']}
        if expected != self.proposals.keys():
            raise ValueError('missing judgement input: %s' % (self.proposals.keys() - expected,))

        def evaluate(item):
            return J.evaluate(item, self.cfg, str(self.root / '.cache' / 'judge'), self.judge_call)

        results = {}
        for recs in self.progress.parallel(evaluate, items):
            for r in recs:
                key = C.key(r)
                if r['status'] != 'success' or key in results:
                    raise ValueError('invalid judgement: %s' % (key,))
                results[key] = r
                self.history[key, r['provenance']['input_hash']] = r
        if results.keys() != expected:
            raise ValueError('incomplete judgement')
        self.results = results
        return self.merge()

    def audit(self):
        left, right = residual(self.nl, self.fl, self.results.values())
        for side, ids, corpus in [('nl', left, self.nl), ('fl', right, self.fl)]:
            context = defaultdict(list)
            field = side + '_id'
            for row in self.results.values():
                context[row[field]].append(row)
            targets = {k: {'text': corpus[k], 'judgements': context[k]} for k in sorted(ids)}

            def valid(r, _, side=side, corpus=corpus):
                if r.get('label') not in LABELS[side] or not isinstance(r.get('why'), str) or not r['why'].strip():
                    return False
                if r['label'] in ('duplicate', 'variant'):
                    return r.get('where') in corpus and r['where'] != r['id']
                return True

            tasks = [(audit_prompt(side), q, {}, valid) for q in chunks(targets, 4, 6000)]
            for replies in self.progress.parallel(self.ask, tasks):
                for r in replies:
                    key = (r['id'], '') if side == 'nl' else ('', r['id'])
                    rec = C.record(*key, 'audit-' + side, judgement={'label': r['label']},
                                   evidence={'why': r['why'], 'where': r.get('where', '')})
                    self.audits.append(dict(rec, kind=C.kind(rec)))
        lines(self.root / 'unmatched.jsonl', self.audits)
        return {'nl': len(left), 'fl': len(right)}
