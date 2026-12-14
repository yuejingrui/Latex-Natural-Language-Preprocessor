"""Surface cues for retrieval. No domain ontology or implicit binding inference."""
import re
import unicodedata

GREEK = dict(zip(
    "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma tau upsilon phi chi psi omega".split(),
    "αβγδεζηθικλμνξοπρστυφχψω"))
GREEK.update({name.title(): val.upper() for name, val in GREEK.copy().items()})
GREEK.update({"varphi": "φ", "varepsilon": "ε", "vartheta": "θ", "varrho": "ρ"})
COMMANDS = {**GREEK, "in": "∈", "notin": "∉", "neq": "≠", "leq": "≤", "geq": "≥",
            "le": "≤", "ge": "≥", "to": "→", "mapsto": "↦", "subseteq": "⊆",
            "subset": "⊂", "supset": "⊃", "times": "×", "cdot": "·", "circ": "∘",
            "otimes": "⊗", "cap": "∩", "cup": "∪", "sum": "∑", "prod": "∏",
            "forall": "∀", "exists": "∃", "infty": "∞", "partial": "∂", "neg": "¬"}
SUBSCRIPT = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
SYMBOL = r"[A-Za-zΑ-Ωα-ωℕℤℚℝℂ𝕜ℓ](?:\d+|_(?:\{[^{}\s]+\}|[A-Za-zΑ-Ωα-ω0-9]+))?['′]*"
TOKEN = re.compile(r"\\[A-Za-z]+|[A-Za-z]{2,}(?:_\w+)?|" + SYMBOL + r"|\d+|[^\s]")
OPERATORS = set("=≠≤≥><⊂⊆∈∉∩∪∑∏∘×⊗·∂+−*/^→↦∞¬")
STOP = set("""if then when whenever provided the that this there and for let any some every each
of on from to with whose such is are be has have it its an as iff or only also in these
which where all one by assume following equivalent into at over hence indeed moreover
such that whenever for thus then so of does do given concerning say we can""".split())
CUES = {
    'forall': r'\b(?:for (?:all|every|each)|any|every|each)\b|∀|任意|每个|所有',
    'exists': r'\b(?:there (?:is|are|exist|exists)|exists?)\b|∃|存在',
    'unique': r'\bunique(?:ly)?\b|∃!|唯一',
    'condition': r'\b(?:if|whenever|assuming|provided|suppose|assume)\b|若|如果',
    'result': r'\b(?:then|hence|therefore)\b|则|那么',
    'negative': r'\b(?:no|not|never|without)\b|¬|不成立',
}


def surface(text):
    text = unicodedata.normalize('NFC', text).translate(SUBSCRIPT).replace('′', "'")
    text = re.sub(r'\\to(?=[A-Z](?![A-Za-z]))', ' → ', text)
    text = re.sub(r'\\(?:mathcal|mathrm|mathbf|mathit)\{([^{}]+)\}', r' \1 ', text)
    text = re.sub(r'\\mathbb\{([NZQRC])\}', lambda m: ' ' + dict(zip("NZQRC", "ℕℤℚℝℂ"))[m[1]] + ' ', text)
    text = re.sub(r'\\([A-Za-z]+)', lambda m: ' ' + COMMANDS.get(m[1], m[0]) + ' ', text)
    text = re.sub(r'(?<=[A-Za-zΑ-Ωα-ω])_(?:\{(\d+)\}|(\d+))', lambda m: m[1] or m[2], text)
    return text.replace('>=', '≥').replace('<=', '≤').replace('!=', '≠').replace('->', '→')


def terms(text):
    # Split Lean names at identifier/case boundaries, retaining mathematical content words.
    text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
    text = re.sub(r'([A-Z])([A-Z][a-z])', r'\1 \2', text)
    words = re.findall(r'[A-Za-z]{2,}|[\u4e00-\u9fff]{2,}', text.lower())
    return sorted({w for w in words if w not in STOP})


def fragments_of(text):
    start = depth = 0
    for match in re.finditer(r'[()\[\]{},;，。；]|\s+(?:and|or|then|if|where)\s+', text):
        mark = match.group()
        if mark in '([{':
            depth += 1
        elif mark in ')]}':
            depth = max(0, depth - 1)
        elif not depth:
            yield text[start:match.start()].strip()
            start = match.end()
    yield text[start:].strip()


def extract(text, declared=()):
    normalized = re.sub(r'^\s*\((?:[A-Za-z]|\d+|[ivx]+)\)\s+', '', surface(text))
    tokens = TOKEN.findall(normalized)
    declared_names = {s for fragment in declared for s in TOKEN.findall(surface(fragment))
                      if re.fullmatch(SYMBOL, s) and (s not in {'a', 'A', 'I'} or fragment.strip() == s)}
    names = []
    for token in tokens:
        if re.fullmatch(SYMBOL, token):
            if token in {'a', 'A', 'I'} and token not in declared_names:
                continue
            names.append(token)
        elif len(token) == 2 and token[0] in declared_names and token[1] in declared_names:
            names.extend(token)
    # Formula fragments are copied with punctuation boundaries. Only exact full clauses
    # can use the separate deterministic decision path.
    fragments = [v for v in fragments_of(text) if set(surface(v)) & OPERATORS]
    clause = re.sub(r'\bif and only if\b', '', normalized, flags=re.I)
    cues = [name for name, pattern in CUES.items() if re.search(pattern, clause, re.I)]
    bases = {s[0] for s in names if re.fullmatch(r"[A-Za-zΑ-Ωα-ω]_(?:[A-Za-zΑ-Ωα-ω]|\{[A-Za-zΑ-Ωα-ω]\})",s)}
    return dict(symbols=sorted(set(names)), index_bases=sorted(bases), declared=sorted(declared_names), terms=terms(normalized),
                operators=sorted(set(normalized) & OPERATORS), formulas=fragments, cues=cues)


def bare_clause(text):
    """Remove discourse separators, keeping mathematical modifiers and negation intact."""
    text = re.sub(r'^(?:(?:and |or )?(?:if and only if|then|if|and|or|such that)\s+)+',
                  '', text.strip(), flags=re.I)
    return surface(text.rstrip('.,;:。；，')).strip()


def small_formula(text):
    text = bare_clause(text)
    if re.fullmatch(rf'(?:{SYMBOL}|\d+)\s*[=≠<>≤≥∈∉⊆⊂]\s*(?:{SYMBOL}|\d+)', text):
        return ''.join(text.split())
    return None
