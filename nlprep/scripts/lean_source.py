"""Lexical fallback for ordinary Lean declarations, usable without Lean installed.

Preserve offsets when skipping comments and literals. The compiler remains the
authority for elaborated types and dependencies.
"""
from pathlib import Path
import re

from lean_project import in_namespace, module_sources

DEFINITIONS = ("def", "abbrev", "structure", "class", "inductive", "opaque", "instance")
KINDS = DEFINITIONS + ("theorem", "lemma", "axiom", "constant")
MODIFIERS = ("private", "public", "protected", "noncomputable", "partial", "unsafe",
             "scoped", "local", "nonrec", "meta", "nonexhaustive")
COMMANDS = set(KINDS) | {
    "namespace", "end", "section", "mutual", "variable", "variables", "universe",
    "universes", "open", "attribute", "notation", "macro", "syntax", "set_option",
    "import", "omit", "include", "example", "export", "initialize", "alias", "infix",
    "prefix", "postfix", "elab", "deriving", "run_cmd", "macro_rules", "elab_rules",
    "infixl", "infixr", "register_option", "unif_hint", "module",
}
IDENT = r"(?:«[^»\n]+»|[^\W\d][\w'!?₀-₉]*)"
NAME = re.compile(IDENT + r"(?:\." + IDENT + r")*")
TOKEN = re.compile(NAME.pattern + r"|:=|=>|[^\s]")
OPEN = dict(zip("([{⟨⦃⟪⟦", ")]}⟩⦄⟫⟧"))
CLOSE = set(OPEN.values())
_LITERAL = re.compile(
    r"«[^»\n]*»|(?<![\w'])'(?:\\(?:u[0-9A-Fa-f]{4}|x[0-9A-Fa-f]{2}|.)|[^'\\\n])'"
    r'|(?<!\w)r(#+)".*?"\1|"(?:\\.|[^"\\])*"', re.S)


def mask(text, *, literals=True):
    """Mask nested comments and, optionally, literals. Preserve physical lines."""
    chars = list(text)
    i = 0
    while i < len(text):
        start = i
        if text.startswith("--", i):
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
        elif text.startswith("/-", i):
            depth = 1
            i += 2
            while depth and i < len(text):
                if text.startswith("/-", i):
                    depth += 1
                    i += 2
                elif text.startswith("-/", i):
                    depth -= 1
                    i += 2
                else:
                    i += 1
            if depth:
                raise ValueError("unterminated Lean block comment")
        else:
            match = _LITERAL.match(text, i)
            if not match:
                i += 1
                continue
            i = match.end()
            if not literals or text[start] == "«":
                continue
        for j in range(start, i):
            if chars[j] != "\n":
                chars[j] = " "
    return "".join(chars)


def signature_end(body):
    """Find the declaration value, skipping binders, named arguments and local lets."""
    masked = mask(body)
    stack = []
    bindings = 0
    in_match = False
    for match in TOKEN.finditer(masked):
        tok = match[0]
        if tok in OPEN:
            stack.append(OPEN[tok])
        elif tok in CLOSE:
            if not stack or stack.pop() != tok:
                raise ValueError(f"unbalanced {tok} in Lean declaration")
        elif not stack:
            if tok in {"let", "letI", "let_fun", "letI'", "have", "haveI", "suffices"}:
                bindings += 1
            elif tok == "match":
                in_match = True
            elif tok == ":=":
                if bindings:
                    bindings -= 1
                else:
                    return match.start()
            elif tok == "where":
                return match.start()
            elif tok == "|" and not in_match and not masked[masked.rfind("\n", 0, match.start()) + 1:match.start()].strip():
                # Equation-style definitions, excluding absolute values on a new line.
                line = masked[match.end():].partition("\n")[0]
                if "=>" in line and "|" not in line.partition("=>")[0]:
                    return match.start()
    if stack:
        raise ValueError("unclosed delimiter in Lean declaration")
    return len(body)


def statement_of(body):
    sig = mask(body[:signature_end(body)], literals=False)
    # Do not collapse significant spaces inside string literals.
    parts = []
    start = 0
    for lit in _LITERAL.finditer(sig):
        parts.extend((re.sub(r"\s+", " ", sig[start:lit.start()]), lit[0]))
        start = lit.end()
    parts.append(re.sub(r"\s+", " ", sig[start:]))
    return "".join(parts).strip()


def _command(line):
    rest = line.strip()
    while rest.startswith("@["):
        depth = 1
        for i in range(2, len(rest)):
            depth += (rest[i] == "[") - (rest[i] == "]")
            if not depth:
                rest = rest[i+1:].lstrip()
                break
        else:
            return "@", "", False
    private = False
    while rest:
        words = rest.split(None, 1)
        head, rest = words[0], words[1] if len(words) > 1 else ""
        if head not in MODIFIERS:
            return head, rest, private
        private |= head == "private"
    return "@", "", private


def _qualify(namespace, name):
    if name.startswith("_root_."):
        return name[len("_root_."):]
    return ".".join(s for s in (namespace, name) if s)


def parse_file(path, rel, kinds=KINDS):
    raw = Path(path).read_text(encoding="utf-8-sig")
    visible = mask(raw).split("\n")
    uncommented = mask(raw, literals=False).split("\n")
    originals = raw.split("\n")
    scopes, result = [], {}
    namespace = ""
    i = 0
    while i < len(visible):
        start = i
        line = visible[i]
        i += 1
        if not line.strip():
            continue
        head, tail, private = _command(line)
        if head in ("namespace", "section", "mutual"):
            if head == "namespace" and tail:
                for part in tail.split()[0].split("."):
                    scopes.append(namespace)
                    namespace = _qualify(namespace, part)
            else:
                scopes.append(namespace)
            continue
        if head == "end":
            levels = len(tail.split()[0].split(".")) if tail else 1
            for _ in range(min(levels, len(scopes))):
                namespace = scopes.pop()
            continue
        if head not in (*KINDS, "example"):
            continue
        indent = len(line) - len(line.lstrip())
        while i < len(visible):
            following = visible[i]
            if following.strip() and len(following) - len(following.lstrip()) <= indent:
                cmd = _command(following)[0]
                if cmd in COMMANDS or cmd == "@" or cmd.startswith("#"):
                    break
            i += 1
        if head not in kinds:
            continue
        last = i
        while last > start + 1 and not uncommented[last - 1].strip():
            last -= 1
        # The next doc comment may start on the same line as the preceding body.
        end_column = len(uncommented[last - 1].rstrip())
        body = "\n".join(originals[start:last-1] + [originals[last-1][:end_column]]).rstrip()
        rest = (tail + "\n" + "\n".join(visible[start+1:last])).lstrip()
        if head == "instance":
            rest = re.sub(r"^\(\s*priority\s*:=\s*[^)]*\)\s*", "", rest)
        if head == "class" and rest.startswith("inductive "):
            rest = rest[len("inductive "):].lstrip()
        m = NAME.match(rest)
        if m and m[0] not in ("where", "extends"):
            name = m[0]
            anonymous = False
        elif head == "instance":
            # Source-only instances have no stable Lean name until elaboration.
            name = f"«instance@{rel}#{start+1}»"
            anonymous = True
        else:
            raise ValueError(f"{rel}:{start+1}: cannot read {head} name")
        full = _qualify(namespace, name)
        if full in result:
            raise ValueError(f"duplicate declaration {full} in {rel}")
        result[full] = dict(kind=head, file=rel, line=start+1, body=body, private=private,
                            namespace=namespace, anonymous=anonymous)
    return result


def collect(lean, modules_dir=None, namespace=None):
    project, modules = module_sources(lean, modules_dir, required=False)
    found = {}
    for module, path in sorted(modules.items()):
        rel = path.relative_to(project).as_posix()
        for name, item in parse_file(path, rel).items():
            if not in_namespace(name, namespace):
                continue
            key = f"_private.{module}.0.{name}" if item["private"] else name
            if key in found:
                raise ValueError(f"duplicate declaration {key}: {found[key]['file']} and {rel}")
            found[key] = dict(item, module=module, user_name=name)
    if not found:
        raise ValueError("no supported Lean declarations in the selected source scope")
    return found
