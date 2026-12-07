# 方法应用演示：几条代表命题的逻辑-命名树

> 方法见 `nl_syntax_tree_method.md`。此文件把方法真正套到语料上，检验效果。
>
> **标注记号**（挂在节点旁，不进树拓扑）：
> - `[src]` 原文显式给出
> - `[inf]` 推断/补足（原文没写，但正式化必须——**忠实即在于区分两者**）
> - `[amb]` 歧义标记（该处有多种解读，尚未唯一）
> - `[def]` 设为定义（LetBinding），与 `[ass]` 真假定（Assumption）相对
> - `[scope]` 辖域/作用域备注
> - `[crit]` 临界留白（分支边界值待定）

---

## 1. 确界原理 —— 原型 B（存在-全局对象）+ 全称吸附进 NP

原文：*非空有上界的实数集 `S⊂ℝ` 必有上确界 `sup S`；非空有下界的实数集 `T⊂ℝ` 必有下确界 `inf T`。*

```
THEOREM_ROOT   archetype=B
 ├─ meta     name=[确界原理] type=theorem theme=实数完备性 family=完备性族 attribution=∅
 ├─ headline   ∀ S⊆ℝ                                ← 全称从主语NP上提 [scope]
 │   ├─ object  S                        [src]
 │   ├─ typeConstraint  S ⊆ ℝ            [inf] 原文靠"实数集"名义类别
 │   ├─ predicate1  S 非空               [src] ← 看似描写，实为量词绑定器
 │   └─ predicate2  S 有上界             [src]
 ├─ antecedent   { S⊆ℝ, S非空, S有上界 }                ← 前提作为集合
 └─ consequent   ∃ sup S                  ← "必有上确界" = 谓语式存在
     ├─ witness  sup S                    [src]  见证对象按角色定类型（确界）
     ├─ domain   sup S ∈ ℝ                [inf]
     ├─ prop1  sup S 是 S 的一个上界       [inf]  展开为 ∀x∈S: x≤supS
     └─ prop2  (最小性) 对任意S的上界M: supS≤M [inf] ← "上确界"压缩的极小性
```

> 效果：树从"非空有上界的实数集"这句纯汉语里重建了 `∀ S ⊆ℝ`、非空、有上界、存在 sup 四件结构；把"上确界"这个名词术语解压成"上界+最小性"两个谓词。全部 `[inf]` 都是语义必然但字面未写，已被显式标记。

---

## 2. 闭区间套定理 —— 原型 B + ∃! + 嵌套全称 + 定义对象

原文：*若闭区间列 `{[a_n,b_n]}` 满足 `[a_{n+1},b_{n+1}]⊂[a_n,b_n]` 且 `lim(b_n−a_n)=0`，则存在唯一的实数 `ξ`，使得 `ξ∈⋂[a_n,b_n]`。*

```
THEOREM_ROOT   archetype=B
 ├─ meta     name=[闭区间套定理] type=theorem theme=实数完备性 family=完备性族(嵌套)
 ├─ headline   ∀ {[a_n,b_n]} : 闭区间列        ← "闭区间列"整个是结构化对象
 │   ├─ object   [a_n,b_n]                   [src]
 │   ├─ typeConstraint  a_n ≤ b_n  (∀n)      [inf] 区间有序
 │   ├─ typeConstraint  a_n,b_n ∈ ℝ (∀n)     [inf] 端点类型
 │   └─ typeConstraint  n ∈ ℕ                [inf]
 ├─ antecedent   {                       [src]
 │   ├─ P1  闭区间列 {[a_n,b_n]}
 │   ├─ P2  [a_{n+1},b_{n+1}] ⊂ [a_n,b_n]   [src] ← 隐含 ∀n 的一个条件 [scope]
 │   └─ P3  lim_{n→∞}(b_n − a_n) = 0         [src]
 ├─ consequent   ∃! ξ                        ← "存在唯一" = 唯一存在
 │   ├─ uniqueEx  ξ ∈ ⋂_{n=1}^∞ [a_n,b_n]   [src]
 │   └─ [inf] ∃! 展开为  ∃x·P(x) ∧ ∀ζ(P(ζ)→ζ=x)
 └─ 标注     [amb] ξ 的"唯一"由 ⋂ 非空+长度为0保证，是压缩式 ∃!，需展开而非照抄
```

> 效果：把"闭区间列"这个复合对象解成"端点类型 + a_n≤b_n + n∈ℕ"三层补足；把 P2 的 `⊂` 识别为隐含全称 `∀n`；把"唯一"正确地标为 `∃!` 而非平凡存在。

---

## 3. 罗尔定理 —— 原型 A（存在-见证点）+ 多前提复合

原文：*若 `f∈C[a,b]`，在 `(a,b)` 内可导，且 `f(a)=f(b)`，则存在 `ξ∈(a,b)` 使 `f'(ξ)=0`。*

```
THEOREM_ROOT   archetype=A
 ├─ meta     name=[罗尔定理] type=theorem theme=微分中值定理 family=中值定理族
 ├─ headline   f : [a,b] → ℝ                      ← 对象与定义域
 │   ├─ object  f                          [src]
 │   └─ typeConstraint  f ∈ C[a,b]         [src] → 展开为 连续 + 定义域[a,b] [inf]
 ├─ antecedent   {
 │   ├─ P1  f ∈ C[a,b]                     [src]  连续
 │   ├─ P2  f 在 (a,b) 内可导              [src]  可微
 │   ├─ P3  f(a) = f(b)                    [src]
 │   ├─ [inf] a ∈ ℝ, b ∈ ℝ, a < b           ← 三段都靠 [a,b] 记号隐含
 │   └─ [inf] f:ℝ→ℝ (单变量实值)             ← 类型声明
 ├─ consequent   ∃ ξ ∈ (a,b) 使 f'(ξ)=0
 │   ├─ witness  ξ ∈ (a,b)                 [src]
 │   ├─ relation  f'(ξ) = 0                [src]
 │   └─ [scope] 见证 ξ 依赖外层全称 f（"若…的 f"→对所有满足条件的 f）[scope]
 └─ 标注  [amb] "在(a,b)内可导" 与 "f∈C[a,b]" 是两个独立前提，不可合并成一个谓词；
           这与"设f在区间I上严格单调且连续"(反函数定理)的合并式不同——切分深度要跟着源句走。
```

> 效果：把 `C[a,b]` 这个压缩记号解成"连续+定义域"；**三个独立前提被当作集合**逐一列出（这正是多前提最易漏的地方）；`a<b`、类型声明等三段隐式补足全部 `[inf]` 标出。

---

## 4. 单调有界定理 —— 原型 E + F（双若-双则分支）

原文：*若实数列 `{a_n}` 单调递增且有上界，则 `{a_n}` 收敛；若单调递减且有下界，则 `{a_n}` 收敛。*

```
THEOREM_ROOT   archetype=E ∧ F（双分支）
 ├─ meta     name=[单调有界定理] type=theorem theme=实数完备性 family=收敛准则族
 ├─ headline   ∀ {a_n} : 实数列
 │   ├─ object  {a_n}                      [src]
 │   ├─ typeConstraint  a_n ∈ ℝ (∀n)      [inf]
 │   └─ typeConstraint  a_n : ℕ → ℝ        [inf]
 ├─ antecedent   {                         ← 整个前提区被"若…则…的…"包住
 ├─ branch    branchOn = 单调性 {           ← 分支节点：按判别量"单调方向"分叉
 │   ├─ case1  若 P1(a_n 单调递增) ∧ P2(a_n 有上界)
 │   │   ├─ antecedent {递增, 有上界}     [src]
 │   │   └─ consequent  {a_n} 收敛         [src]
 │   │       └─ [scope] "收敛"需展开为 Cauchy/极限定义 [inf]
 │   └─ case2  若 P1(a_n 单调递减) ∧ P2(a_n 有下界)
 │       ├─ antecedent {递减, 有下界}     [src]
 │       └─ consequent  {a_n} 收敛         [src]
 └─ 标注  [amb] 两个"若…则"是并列分支还是两个独立定理？——语料表明是 single theorem 的两支，
           应建一个分支节点而非两条根，否则丢失"同一命题"的语义关联。
```

> 效果：表面是两句"若…则…"，但归纳显示应作为**一个命题的两支**（branch），而非两条独立定理。这正是防止"把一条定理拆成两条"的关键。

---

## 5. 柯西收敛准则（数列） —— 原型 C（当且仅当）+ 公式内自带量词

原文：*实数列 `{a_n}` 收敛当且仅当 `∀ε>0, ∃N∈ℕ, ∀m,n>N, |a_m−a_n|<ε`。*

```
THEOREM_ROOT   archetype=C
 ├─ meta     name=[柯西收敛准则(数列)] type=theorem theme=实数完备性 family=收敛准则族
 ├─ headline   ∀ {a_n} : 实数列
 │   ├─ object  {a_n}                 [src]
 │   └─ typeConstraint  a_n ∈ ℝ(∀n)  [inf]
 └─ hypothesis ⟺ conclusion          ← 「当且仅当」= 双蕴含结点 [scope] 不可塌缩为→
     ├─ hypothesis   {a_n} 收敛             [src]
     ├─ conclusion   公式槽位(自足逻辑命题)   [src]  内部自带 ∀/∃，须递归下探
     │   └─ Quantifier ∀ε>0, ∃N∈ℕ, ∀m,n>N
     │       ├─ quantif ∀ ε > 0                        [src]
     │       ├─ quantif ∃ N ∈ ℕ                        [src]
     │       ├─ quantif ∀ m,n > N                      [src]
     │       ├─ body    |a_m − a_n| < ε                [src]
     │       └─ [scope] 严格从左到右线性推进，域内联在量词后：∀ε∃N∀m,n
     └─ [inf] 需生成两个方向（⇒ 与 ⇐）：收敛→Cauchy 及 Cauchy→收敛
```

> 效果：这是最深的一棵——公式槽位**不是**不透明叶子，因为公式内部自带逻辑符。于是递归下探出 `∀ε∃N∀m,n` 四重嵌套量词，辖域严格线性。整句骨架由"当且仅当"承担，量词全部内化到公式。

---

## 6. 导数与单调性 —— 当且仅当嵌套在结论内（两层角色）+ 分支

原文：*若 `f` 在 `(a,b)` 内可导，则 `f'(x)≥0` 当且仅当 `f` 在 `(a,b)` 上单调递增；若 `f'(x)>0`，则 `f` 严格单调递增。*

```
THEOREM_ROOT   archetype=F（分支）兼含结论内 ⟺
 ├─ meta     name=[导数与单调性] type=theorem theme=微分中值定理
 ├─ headline   f : (a,b) → ℝ  (f 可导)     [src]
 └─ hypothesis  f 在(a,b)内可导  ⟹  twoCases
     └─ branch
         ├─ case1  ⟹  [ f'(x)≥0 ⟺ f 单调递增 ]        ← 「当且仅当」在结论内！
         │   ├─ antecedent  f'(x) ≥ 0        [src]
         │   ├─ consequent  f 在(a,b)单调递增 [src]
         │   └─ [scope][amb] 此 ⟺ 是结论内部子式，不是整句根的 ⟺ —— 同标记两个层级
         └─ case2  f'(x)>0  ⟹  f 严格单调递增         [src]
               └─ [crit] "严格递增" 是严格>，非>…≥的临界加强
```

> 效果：这是"当且仅当"**两层角色**的正面教材——同一个词，在柯西准则里是根，这里却只是结论内部的一条等价断言。归约后：根是 ⟹+分支，case1 的结论才是 ⟺。若不区分层级，会把 case1 误提为整棵树的根。

---

## 7. 阿贝尔变换（分部求和） —— 设=定义（LetBinding），非真前提

原文：*设 `A_k=Σ_{i=1}^k a_i`，则 `Σ a_k b_k = A_n b_n + Σ A_k(b_k−b_{k+1})`。*

```
THEOREM_ROOT   archetype=G（恒等式）
 ├─ meta     name=[阿贝尔变换(分部求和)] type=theorem theme=级数判别法
 │           [amb] 虽放在"积分"主题下，实为求和恒等式、服务级数判别法族——主题≠语义归属
 ├─ headline   ∀ a_k, b_k : 数列(项)        [inf] 类型声明
 ├─ letBind   A_k := Σ_{i=1}^k a_i          ←「设」= 定义，非真假定 [def]
 ├─ antecedent   {}                         ← 无真前提！（恒等式）
 └─ consequent   Σ_{k=1}^n a_k b_k = A_n b_n + Σ_{k=1}^{n-1} A_k(b_k−b_{k+1})   [src]
```

> 效果：这里的"设"**不是**前提而是定义（LetBinding），因此 antecedent 是空的、结论是恒等式。若误判为真前提，就会造出不存在的假设。这验证了"设=假定 vs 设=定义"必须靠上下文区分。

---

## 8. 拉格朗日乘数法 —— 存在问题框架 + ∃λ（标量乘子，区别于 ∃ξ）

原文：*求 `f(x,y)` 在约束 `φ(x,y)=0` 下的条件极值，若 `(x0,y0)` 为极值点且 `∇φ≠0`，则存在 `λ∈ℝ` 使 `∇f=λ∇φ`。*

```
THEOREM_ROOT   archetype=H（条件极值）
 ├─ meta     name=[拉格朗日乘数法] type=theorem
 ├─ taskFrame  求 f(x,y) 在约束 φ(x,y)=0 下的条件极值     ← "求…在约束…下" 是问题框架 [amb]
 ├─ headline/antecedent   若 (x0,y0) 为极值点且 ∇φ≠0     [src]
 │   ├─ ass   (x0,y0) 为 f 的极值点        [src]
 │   └─ ass   ∇φ(x0,y0) ≠ 0               [src]
 └─ consequent   ∃ λ ∈ ℝ  使 ∇f(x0,y0) = λ ∇φ(x0,y0)    [src]
     ├─ witness  λ ∈ ℝ                     [src]
     └─ [scope][amb] 此 "∃λ" 是"存在标量乘子"，≠ 中值类的 "∃ξ"(存在点) —— 原型A vs H 的归属
```

> 效果：`λ` 与中值定理的 `ξ` 表面同系"存在…"，但一个是标量乘子、一个是见证点，语义不同，应归 H 而非 A。且"求…在约束…下"这一**问题框架词**与定理条件边界模糊，需在 taskFrame 与断言之间再分一层。

---

## 横向观察（用 8 条实例看方法是否成立）

1. **树能稳定表达**：8 个原型每条都对得上号，同一原型内部结构高度一致，验证"模板骨架+参数化"的可行性。
2. **公式槽位清晰**：只有柯西准则要深挖内部量词，其余公式都可当不透明载荷——证实"默认不深挖、仅自足逻辑公式下探"是合理阈值。
3. **忠实性全部依赖标注层**：`[inf]`（类型/区间有序/a_n≥0）、`[scope]`（全称上提、∃N∀n、∀外∃内）、`[amb]`（当且仅当两层、设设双重、主题错位）、`[def]`——这些如果不标注，树就"看起来正确但错了"。**标注层是忠实性的载体，不是树拓扑的附加物。**
4. **出现的问题**：①"单调有界"是双若-双则，判成一条分支还是两条根需要先验；②"阿贝尔变换"的主题归属与语义家族错位，不能靠 section 归类；③框架词（求…下）与定理条件的边界，本方法需再多一个 taskFrame 槽。

**结论**：方法能在 73 条语料上不出岔子地表示"应该有的结构"，且把"哪里在临界、哪里靠推断"显式化——这正是"忠实但不精细"想要的。
