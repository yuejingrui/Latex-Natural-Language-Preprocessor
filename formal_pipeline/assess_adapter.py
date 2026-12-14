"""Use the ASSESS OPTBuilder excerpt with Lean Syntax source ranges.

This is an explicit alternative input adapter, NOT the upstream hover pipeline.
It retains parentheses and source maps. No GPU/LLM packages are imported.
The Apache-2.0 OPTBuilder excerpt and license are in third_party/assess.
"""
import hashlib
import json
from pathlib import Path

if __package__:
    from .third_party.assess.opter import OPTBuilder
else:
    from third_party.assess.opter import OPTBuilder

SOURCE = Path(__file__).resolve().parent / "third_party/assess/opter.py"


def reconstruct(node):
    pieces = node["formal_content"].split("<SLOT>")
    children = node.get("children", [])
    if len(pieces) != len(children) + 1:
        raise ValueError("Slot/child count mismatch")
    out = pieces[0]
    for child, rest in zip(children, pieces[1:]):
        out += reconstruct(child) + rest
    return out


def build(syntax, source_tail, original_start):
    # Only collapse whitespace, maintaining a byte-offset -> code-point index map.
    normalized = ""
    positions = {0: 0}
    byte = 0
    for c in source_tail:
        if c.isspace():
            if normalized and not normalized.endswith(" "):
                normalized += " "
        else:
            normalized += c
        byte += len(c.encode("utf-8"))
        positions[byte] = len(normalized)
    seen = {}

    def visit(node):
        src = node.get("source")
        if src:
            a = src.get("normalized_start_byte", src["start_byte"]) - original_start
            b = src.get("normalized_end_byte", src["end_byte"]) - original_start
            if a in positions and b in positions:
                x, y = positions[a], positions[b]
                # Exclude standalone punctuation; keep syntax operators and terms.
                text = normalized[x:y]
                token = node.get("is_atom", node["kind"].startswith("«"))
                if text.strip() and not token and node["kind"] not in ("atom", "null"):
                    seen[(x, y)] = {"source": src, "syntax_kind": node["kind"]}
        for c in node.get("children", []):
            visit(c)
    visit(syntax)
    seen[(0, len(normalized))] = {"source": None, "syntax_kind": "statement_signature"}
    processed = [json.dumps({normalized[a:b]: [[0, a], [0, b]],
                            "hover_information": "Lean.Syntax range adapter; " + v["syntax_kind"]}, ensure_ascii=False)
                 for (a, b), v in sorted(seen.items(), key=lambda t: (t[0][0], -t[0][1]))]
    builder = OPTBuilder()
    result = builder.build(processed, None, "", "", normalized)
    if result.get("formal_content") == "error":
        raise ValueError("ASSESS OPTBuilder returned an error tree")
    rebuilt = reconstruct(result)
    # Upstream binder splicing can alter redundant parentheses. Whitespace and
    # parentheses are ignored ONLY for this structural roundtrip check, not in
    # the preserved source or the main Lean logic extraction.
    canonical = lambda s: "".join(c for c in s if not c.isspace() and c not in "()")
    if canonical(rebuilt) != canonical(normalized):
        raise ValueError("ASSESS adapted tree failed token-order roundtrip")
    metadata = {"backend": "ASSESS OPTBuilder excerpt + Lean.Syntax range adapter",
                "official_hover_pipeline": False, "builder_source": str(SOURCE),
                "builder_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                "normalized_input": normalized, "reconstructed": rebuilt,
                "token_order_roundtrip": True, "exact_text_roundtrip": rebuilt == normalized,
                "source_map": [{"normalized_range": [a, b], **v} for (a, b), v in seen.items()]}
    return result, metadata, processed
