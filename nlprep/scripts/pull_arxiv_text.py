#!/usr/bin/env python3
"""Download arXiv e-print (LaTeX source) for a list of ids.

Rate-limited and resumable.  Standard library only.

    python3 pull_arxiv_text.py --ids ids.txt --out ~/fp-tex --workers 6 --rate 1.7

Each paper lands in <out>/<id>/ (tar.gz extracted, or main.tex for a single
file).  A paper is skipped when its directory already holds a .tex file, so the
script can be re-run to resume.
"""

import argparse
import gzip
import json
import io
import os
import shutil
import sys
import tarfile
import threading
import time
import urllib.error
import urllib.request

STATUS = "_status.jsonl"

ENDPOINT = "https://export.arxiv.org/e-print/"

# the pipeline only reads text; figures are 90% of the payload
KEEP = {".tex", ".sty", ".cls", ".bbl", ".bib", ".bst", ".clo", ".cfg",
        ".def", ".fd", ".ldf", ".dtx", ".ins", ".tikz"}


class RateLimiter:
    """Global token bucket: at most `rate` requests per second."""

    def __init__(self, rate):
        self.interval = 1.0 / max(rate, 0.01)
        self.lock = threading.Lock()
        self.next_at = 0.0

    def wait(self):
        with self.lock:
            now = time.monotonic()
            wait = self.next_at - now
            if wait > 0:
                time.sleep(wait)
                now = time.monotonic()
            self.next_at = now + self.interval


def has_tex(folder):
    if not os.path.isdir(folder):
        return False
    for _, _, files in os.walk(folder):
        if any(f.endswith(".tex") for f in files):
            return True
    return False


def extract(payload, folder):
    os.makedirs(folder, exist_ok=True)
    if payload[:2] == b"\x1f\x8b":
        # arXiv serves either a .tar.gz or a single gzip-compressed .tex
        try:
            with tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz") as tar:
                for m in tar.getmembers():
                    if not m.isfile() or m.name.startswith("/"):
                        continue
                    if os.path.splitext(m.name)[1].lower() not in KEEP:
                        continue
                    if True:
                        target = os.path.join(folder, m.name)
                        os.makedirs(os.path.dirname(target), exist_ok=True)
                        with tar.extractfile(m) as src, open(target, "wb") as dst:
                            shutil.copyfileobj(src, dst)
            return True
        except tarfile.TarError:
            pass
        try:
            data = gzip.decompress(payload)
            with open(os.path.join(folder, "main.tex"), "wb") as fh:
                fh.write(data)
            return True
        except OSError:
            pass
    # fall back: treat the payload as a plain text file
    with open(os.path.join(folder, "main.tex"), "wb") as fh:
        fh.write(payload)
    return True


def fetch(pid, out, limiter, retries=5):
    folder = os.path.join(out, pid)
    if has_tex(folder):
        return "skip"
    url = ENDPOINT + pid
    for attempt in range(retries):
        limiter.wait()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "nlprep/1.0"})
            with urllib.request.urlopen(req, timeout=120) as resp:
                payload = resp.read()
            extract(payload, folder)
            return "ok"
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 503):
                time.sleep(min(60, 2 ** attempt * 5))
                continue
            if e.code == 404:
                return "missing"
            time.sleep(2 ** attempt)
        except Exception:
            time.sleep(2 ** attempt)
    return "failed"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--ids", required=True, help="file with one arXiv id per line")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--rate", type=float, default=1.7)
    ap.add_argument("--status", action="store_true",
                    help="only report the status ledger and exit")
    ap.add_argument("--clean", action="store_true",
                    help="remove non-text files from already-downloaded papers")
    a = ap.parse_args(argv)

    if a.clean:
        removed = kept = 0
        for dirpath, _, files in os.walk(a.out):
            for f in files:
                if os.path.splitext(f)[1].lower() in KEEP:
                    kept += 1
                    continue
                os.remove(os.path.join(dirpath, f))
                removed += 1
        print("clean: removed %d, kept %d" % (removed, kept))
        return 0

    if a.status:
        path = os.path.join(a.out, STATUS)
        if not os.path.exists(path):
            print("no status ledger at", path)
            return 0
        from collections import Counter
        c = Counter()
        for line in open(path, encoding="utf-8"):
            if line.strip():
                c[json.loads(line)["status"]] += 1
        print("status:", dict(c))
        return 0

    ids = [x.strip() for x in open(a.ids, encoding="utf-8") if x.strip()]
    ids = [x for x in ids if not x.startswith("#")]
    os.makedirs(a.out, exist_ok=True)
    print("ids: %d, workers: %d, rate: %.1f/s" % (len(ids), a.workers, a.rate))

    limiter = RateLimiter(a.rate)
    lock = threading.Lock()
    counts = {"ok": 0, "skip": 0, "missing": 0, "failed": 0}
    queue = list(ids)
    queue.reverse()

    def worker():
        while True:
            with lock:
                if not queue:
                    return
                pid = queue.pop()
            status = fetch(pid, a.out, limiter)
            with lock:
                counts[status] += 1
                with open(os.path.join(a.out, STATUS), "a",
                          encoding="utf-8") as fh:
                    fh.write(json.dumps({"id": pid, "status": status,
                                         "at": time.time()}) + "\n")
                done = sum(counts.values())
                if done % 200 == 0:
                    print("done %d/%d  %s" % (done, len(ids), counts), flush=True)

    threads = [threading.Thread(target=worker, daemon=True)
               for _ in range(a.workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("finished:", counts)
    return 0 if counts["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
