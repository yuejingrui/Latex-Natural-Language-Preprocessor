"""Run the real Lean frontend through the matching CLI with a tiny local dataset."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from run_pipeline import ROOT, runtime, save, sha


def main():
    lean, env = runtime(ROOT)
    signature = "theorem reflexive (x : Nat) : x = x"
    text = "Let x be a natural number. Then x = x."
    with tempfile.TemporaryDirectory(dir=ROOT, prefix="fixture-") as folder:
        project = Path(folder)
        shutil.copyfile(ROOT / "lean-toolchain", project / "lean-toolchain")
        source = project / "Demo.lean"
        source.write_text(f"namespace Demo\n{signature} := by rfl\nend Demo\n", encoding="utf-8")
        lib = project / ".lake/build/lib/lean"
        lib.mkdir(parents=True)
        subprocess.run([lean, "-j1", "-o", lib / "Demo.olean", source],
                       cwd=project, env=env, check=True, timeout=300)
        save(project / "validation/source_hashes.json", [{"file": source.name, "sha256": sha(source)}])
        row = dict(id="reflexive", title_zh="自然数的自反性", source_text=text, lean_file=source.name,
                   lean_statement=signature, lean_declaration="Demo.reflexive")
        (project / "data").mkdir()
        (project / "data/dataset.jsonl").write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
        save(project / "blocks/reflexive.json", dict(id="reflexive", relations=[], sentences=[
            dict(id="s1", blocks=[dict(id="decl", text="Let x be a natural number.", role="declaration",
                                       declaration_spans=["x"])]),
            dict(id="s2", prefix="Then ", blocks=[dict(id="result", text="x = x.", role="conclusion")])]))
        config = project / "inputs.json"
        save(config, dict(project=".", rounds={"trial": "blocks"}, baseline="demo"))
        # Isolate the test's output and latest pointers from the user's runs.
        sandbox = project / "module"
        for name in ("matching", "prompts", "formal_pipeline"):
            shutil.copytree(ROOT.parent / name, sandbox / name, ignore=shutil.ignore_patterns(
                "fixture-*", "runs", "test-runs", "latest.json", "__pycache__", "*.olean"))
        for name in ("run.py", "review.py", "review.template.html"):
            shutil.copyfile(ROOT.parent / name, sandbox / name)
        subprocess.run([sys.executable, "-B", "-X", "utf8", "run.py", "--config", config,
                        "--build-formal", "--unfold", "--mode", "program"], cwd=sandbox, check=True, timeout=900)
        latest = json.loads((sandbox / "latest.json").read_text(encoding="utf-8"))
        run = sandbox / "runs" / latest["run"]
        rows = json.loads((run / "correspondence.json").read_text(encoding="utf-8"))["entries"]
        assert len(rows) == 2
        assert rows[0]["status"] == "undetermined"
        assert rows[1]["by"] == "program" and rows[1]["targets"] == ["A"]
        assert (run / "review.html").is_file()
        print("PASS: Lean source -> validated subtree -> block match -> offline review")


if __name__ == "__main__":
    main()
