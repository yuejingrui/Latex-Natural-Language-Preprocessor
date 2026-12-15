"""Regression tests for Lean input scope, signatures, locations and references."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import lean_deps
import lean_env
import lean_project
import lean_source
from lean_statements import statement_of


class Source(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_signatures(self):
        for sig in [
                "theorem a : let x := 5; let y := x; x = y",
                "theorem b (x : Nat := 0) : p (v := x) → True",
                "theorem c : (let p := True; p) ∧ (fun x => x) True",
                "theorem d : (by exact True) ∧ True",
                'theorem q : "-- := by  where" = "-- := by  where"',
                "lemma h {α : Type} (f : α → α) : ∀ a, let b := f a; f a = b",
                "theorem t : { a := 2, b := 3 } = pair",
                "def «where» (n : Nat) : Nat",
                "theorem compact : P (α:=Nat)"]:
            with self.subTest(sig=sig):
                self.assertEqual(statement_of(sig + ":=by\n  exact proof"), sig)
        self.assertEqual(statement_of("theorem h : /- main /- := -/ -/ True := trivial"),
                         "theorem h : True")
        self.assertEqual(statement_of("def classify : Nat → Nat\n | 0 => 1\n | _ => 0"),
                         "def classify : Nat → Nat")
        self.assertEqual(statement_of("def obj : S where\n  val := 1"), "def obj : S")
        self.assertEqual(statement_of("theorem t : match n with\n | 0 => True\n | _ => False := by simp"),
                         "theorem t : match n with | 0 => True | _ => False")
        with self.assertRaises(ValueError):
            statement_of("theorem broken : (let x := 0")
        with self.assertRaises(ValueError):
            statement_of("theorem broken : /- unfinished")

    def test_scopes(self):
        self.write("A.lean", """namespace Foo
section Stuff
  @[simp] private lemma q (x : Nat) : x = x := by
    rfl
end Stuff
def t : Nat :=
  /- middle -/
  4
/-- next -/
instance : Inhabited Nat := ⟨0⟩
instance : Inhabited Bool := ⟨true⟩
end Foo
axiom Z : Prop
""")
        found = lean_source.collect(self.root)
        self.assertEqual(len(found), 5)
        self.assertIn("Z", found)
        self.assertIn("_private.A.0.Foo.q", found)
        self.assertTrue(found["Foo.t"]["body"].endswith("4"))
        self.assertEqual(sum(r["anonymous"] for r in found.values()), 2)
        self.assertEqual(len(lean_source.collect(self.root, namespace="Foo")), 4)

    def test_qualified_namespace_and_literals(self):
        self.write("A.lean", '''namespace Outer.Inner
def str : String :=
  r#"a := /- --  b"#
end Inner
def y := 0
end Outer
namespace Root.Child
def other := 0
end Root.Child
def outer := 1
''')
        found = lean_source.collect(self.root)
        self.assertEqual(set(found), {"Outer.Inner.str", "Outer.y", "Root.Child.other", "outer"})
        self.assertTrue(found["Outer.Inner.str"]["body"].endswith('b"#'))

    def test_dependencies(self):
        self.write("Types.lean", """namespace A
def same : Nat := 1
def x : Nat := 1
def tick' : Nat := x
def test (x : Nat) := same + x + B.same + tick'
def nothing := "same B.same x" -- same
/- B.same -/
end A
namespace B
def same := 0
def qualified := A.same
end B
def ambiguous := same
def application := (A.same + B.same)
""")
        edges, _ = lean_deps.edges(self.root)
        actual = {(e["from"],e["to"]) for e in edges}
        self.assertEqual(actual, {("A.test", "A.same"), ("A.test", "B.same"),
                                  ("A.test", "A.tick'"), ("A.tick'", "A.x"),
                                  ("B.qualified", "A.same"), ("application", "A.same"),
                                  ("application", "B.same")})
        self.assertTrue(all(e["kind"] == "source_candidate" for e in edges))

    def test_discovery(self):
        self.write("lakefile.toml", 'name="p"\nsrcDir="Src"\n[[lean_lib]]\nname="Book"\n')
        for name in ("Book/T", "Book/More/T", "Book/vendor/V", "Book/.lake/L",
                     "Book/build/B", "Test/Checks", "BookX/Wrong", "Book/.cache/X"):
            self.write("Src/" + name + ".lean", "def a := 1")
        project, modules = lean_project.module_sources(self.root)
        self.assertEqual(sorted(modules), ["Book.More.T","Book.T"])
        self.assertEqual(lean_env._modules(project, "Src/Book/More"), ["Book.More.T"])
        self.assertEqual(lean_env._modules(project, "Src/Test"), ["Test.Checks"])
        with self.assertRaises(FileNotFoundError):
            lean_project.module_sources(self.root, "missing")
        with self.assertRaises(ValueError):
            lean_project.module_sources(self.root, "..")
        with self.assertRaises(ValueError):
            lean_source.collect(self.root)

    def test_env_targets_and_field_edges(self):
        def decl(name, kind="defn", line=1, **kwargs):
            return dict(module="A", full_name=name, user_name=name, kind=kind, line=line,
                        file="A.lean", type="Prop", **kwargs)
        raw = dict(prefix="Foo", declarations=[
            decl("Foo.Item","inductive",constructors=["Foo.Item.mk"]),
            decl("Foo.Item.mk","ctor",type_deps=["Foo.Rel"]),
            decl("Foo.Item.field",projection=True),
            decl("Foo.Item.mk.inj","theorem",line=None),
            decl("Foo.Rel",line=8),
            decl("FooBar.extra"),decl("Other.Foo.n")])
        out = lean_env.build_outputs(raw)
        self.assertEqual({x["full_name"] for x in out["lean-statements.json"]},
                         {"Foo.Item", "Foo.Rel"})
        self.assertEqual(out["lean-defs.json"]["Foo.Rel"]["line"],8)
        self.assertIn("Foo.Item.mk",out["lean-defs.json"]["Foo.Item"]["body"])
        self.assertEqual(out["lean-deps.json"]["edges"], [
            {"from":"Foo.Item", "to":"Foo.Rel", "kind":"type", "scope":"paper"}])


if __name__ == "__main__":
    unittest.main(verbosity=2)
