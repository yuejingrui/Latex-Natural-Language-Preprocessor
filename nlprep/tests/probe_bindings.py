#!/usr/bin/env python3
"""Probe lean_defs.py and bindings.py."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))
import bindings as B  # noqa: E402
import lean_defs as L  # noqa: E402

FAILED = []


def check(label, ok, detail=""):
    print("%-56s %s" % (label, "green" if ok else "RED"))
    if not ok:
        FAILED.append(label)
        if detail:
            print("   ", detail)


LEAN = '''import Mathlib

namespace Foo

/-- doc for bar -/
def bar (n : ℕ) : ℕ := n + 1

private abbrev Baz (m : ℕ) : Type := Fin m

theorem bar_pos (n : ℕ) : 0 < bar n := by
  simp [bar]

end Foo

def qux : ℕ := 0
'''


def main():
    # Lean 定义体
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "T.lean")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(LEAN)
        got = L.parse_file(p, "T.lean")
        check("抓到命名空间内的 def", "Foo.bar" in got, sorted(got))
        check("抓到 abbrev", "Foo.Baz" in got, sorted(got))
        check("命名空间外也抓到", "qux" in got, sorted(got))
        check("定义体含 body 而不只是签名",
              ":=" in got["Foo.bar"]["body"], got["Foo.bar"]["body"])
        check("文档注释不混进定义体",
              "doc for bar" not in got["Foo.bar"]["body"],
              got["Foo.bar"]["body"])
        check("theorem 不算定义", "Foo.bar_pos" not in got, sorted(got))
        check("记录文件和行号", got["Foo.bar"]["file"] == "T.lean"
              and got["Foo.bar"]["line"] > 0)

    # 绑定分类
    check("识别定义", B.classify("We define the matrix A(w) = sum_i w_i A_i.")
          == "definition")
    check("识别假设", B.classify("Suppose that the system has no solutions.")
          == "assumption")
    check("识别记号约定",
          B.classify("By abuse of notation we identify U with its image.")
          == "convention")
    check("约定优先于定义",
          B.classify("We identify A with B, and define C = A.") == "convention")
    check("普通句子不算绑定",
          B.classify("The proof is short and we omit it.") is None)

    # 作用域
    check("全文作用域",
          B.scope_of("Throughout this paper, let G be a group.", "prose")
          == "document")
    check("本节作用域",
          B.scope_of("In this section we assume m <= n.", "prose") == "section")
    check("环境内作用域",
          B.scope_of("Let x be a point.", "theorem") == "environment")
    check("默认按节", B.scope_of("Let x be a point.", "prose") == "section")

    # 公式占位符
    check("抽出公式占位符",
          B.expand_formulas("a MATH3 and MATH12") == ["MATH3", "MATH12"])

    print()
    if FAILED:
        print("RED: %d %s" % (len(FAILED), FAILED))
        return 1
    print("全部 green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
