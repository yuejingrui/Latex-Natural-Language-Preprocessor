"""Durable task results for the formal pipeline. Experimental outputs are not caches."""
import hashlib
import json
import os
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pending_names

STAGES = ('prepare', 'graphs', 'seed', 'judge', 'refine', 'reverse', 'reverse_fl',
          'rejudge', 'audit', 'merge', 'report')


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True)


def digest(data):
    return hashlib.sha256(encode(data).encode()).hexdigest()


def write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', encoding='utf-8', dir=path.parent,
                                     delete=False) as fh:
        fh.write(text)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(fh.name, path)


def dump(path, data):
    write(path, encode(data) + '\n')


def lines(path, data):
    write(path, ''.join(encode(row) + '\n' for row in data))


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def chunks(mapping, count, budget):
    """Bound calls by the serialized input size; never cut a declaration in half."""
    part = {}
    for key, value in mapping.items():
        if part and (len(part) >= count or len(encode({**part, key: value})) > budget):
            yield part
            part = {}
        part[key] = value
    if part:
        yield part


def request(cfg, system, payload):
    reply = pending_names.call_model(cfg, encode(payload), system=system, timeout=600)
    return pending_names._json_from(reply)


def batch(cfg, directory, invoke, question):
    """Commit only validated items. A retry requests exactly the missing ids."""
    system, targets, context, validate = question
    cache = directory / (digest([cfg['model'], cfg.get('base'), system, targets, context]) + '.json')
    saved = read(cache) if cache.exists() else {}
    missing = {k: v for k, v in targets.items() if k not in saved}
    if missing:
        data = invoke(cfg, system, {'targets': missing, 'context': context})
        items = data.get('items') if isinstance(data, dict) else None
        if not isinstance(items, list):
            raise ValueError('parse_failed: items')
        indexed = {}
        for x in items:
            if not isinstance(x, dict) or x.get('id') not in missing or x['id'] in indexed:
                raise ValueError('unexpected or duplicate response id')
            indexed[x['id']] = x
        for key, row in indexed.items():
            if validate(row, context):
                saved[key] = row
        dump(cache, saved)
    if set(saved) != set(targets):
        raise ValueError('missing_response or invalid_evidence: ' + str(sorted(set(targets)-set(saved))))
    return [saved[k] for k in targets]


class Progress:
    def __init__(self, root, paper, jobs):
        self.path = root / 'status.json'
        self.jobs = jobs
        self.state = {'paper': paper, 'pid': os.getpid(), 'stages': {}}
        self.stage = None

    def mark(self, status, **details):
        row = self.state['stages'].setdefault(self.stage, {})
        row.update(status=status, **details)
        dump(self.path, self.state)

    def parallel(self, function, tasks):
        tasks = list(tasks)
        results = [None] * len(tasks)
        self.mark('RUNNING', done=0, expected=len(tasks))
        with ThreadPoolExecutor(max_workers=self.jobs) as pool:
            running = {pool.submit(function, t): i for i, t in enumerate(tasks)}
            try:
                for n, future in enumerate(as_completed(running), 1):
                    results[running[future]] = future.result()
                    self.mark('RUNNING', done=n)
            except BaseException:
                for future in running:
                    future.cancel()
                raise
        return results
