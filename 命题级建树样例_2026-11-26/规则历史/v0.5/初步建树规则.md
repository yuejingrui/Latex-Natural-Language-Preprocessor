# 自然语言建树提示词

版本：0.5

将输入的完整数学命题转换为语义树。使用输入提供的上下文。只输出 JSON，整篇论文使用同一格式。

## 执行规则

1. 分别提取参数、局部定义、假设、结论，保持量词顺序和条件范围。
2. 每个变量、函数、集合和命名常量登记一次：`id, name, type, scope`。每次新声明分配新 ID；使用位置引用对应 ID。
3. `scope` 写为 `{"at":"作用域ID"}`；限定到某节点的参数子树时增加 `"args":[参数序号]`。序号从 0 开始，范围包括指定子树的全部后代。
4. 参数的作用域为当前命题；量词变量的作用域为量词体；局部定义变量的作用域为定义后的正文。同名变量按最近可见声明绑定。
5. 跨命题对象沿用输入上下文中的 ID 和作用域。外部名称缺少定义时登记类型或作用域为 `null`，在 `issues` 中说明。
6. 公式保留算符、参数顺序和嵌套调用。`f(x)` 写为 `Apply(f,x)`；`g(f(x))` 写为 `Apply(g,Apply(f,x))`。变量与定义的依赖从树中读取。
7. 算符集合开放。每种含义登记一次：`id, symbol, meaning, basis, scope`。含义采用当前显式定义、可见上下文定义、数学通常定义的顺序；`basis` 写定义来源 ID 或 `standard`。不同含义分配不同 ID。
8. 性质和关系作为命题节点：`Injective(f)`、`Eq(x,y)`。约束放在原有逻辑位置。`x<y<z` 写为 `And(Lt(x,y),Lt(y,z))`。
9. 求和、积分、集合构造等按实际参数建立节点；内部变量在对象表中标明绑定范围。导数中的求导变量按原式判断其绑定角色。
10. 源树保留 `ExistsUnique`、`Iff` 等节点；等价展开使用调用表，交由后处理生成。

## 逻辑调用表

```text
if P then Q / Q if P / P is sufficient for Q → Implies(P,Q)
P only if Q / Q is necessary for P → Implies(P,Q)
P iff Q / P is necessary and sufficient for Q → Iff(P,Q)
P and Q → And(P,Q)
P or Q → Or(P,Q)
exactly one of P and Q → Xor(P,Q)
not P → Not(P)
neither P nor Q → And(Not(P),Not(Q))
P unless Q → Implies(Not(Q),P)
every x → Forall(x,body)
some x → Exists(x,body)
a unique x → ExistsUnique(x,body)
no x satisfies P → Not(Exists(x,P(x)))
all x in S satisfy P → Forall(x,Implies(Member(x,S),P(x)))
some x in S satisfies P → Exists(x,And(Member(x,S),P(x)))
```

```text
Iff(P,Q) ≡ And(Implies(P,Q),Implies(Q,P))
Xor(P,Q) ≡ And(Or(P,Q),Not(And(P,Q)))
ExistsUnique(x,P(x)) ≡ Exists(x,And(P(x),Forall(z,Implies(P(z),Eq(z,x)))))，z 为新变量
Not(And(P,Q)) ≡ Or(Not(P),Not(Q))
Not(Or(P,Q)) ≡ And(Not(P),Not(Q))
经典逻辑：Implies(P,Q) ≡ Or(Not(P),Q)
经典逻辑：Not(Forall(x,P(x))) ≡ Exists(x,Not(P(x)))
Not(Exists(x,P(x))) ≡ Forall(x,Not(P(x)))
```

## 输出格式

顶层固定为 `id, objects, operators, tree, status`。

- `tree` 固定为 `parameters, definitions, assumptions, conclusion`；前三项为数组。
- 普通节点：`{"op":"逻辑名或算符ID","args":[表达式,…]}`。
- 绑定节点：增加 `id, bind`；`bind` 是对象 ID 数组。量词的 `args=[body]`；局部定义 `Let` 的 `args=[value,body]`。
- 函数应用：`{"op":"Apply","args":[函数表达式,实参,…]}`。
- 变量引用：`"$对象ID"`；数字字面量：`{"value":"1","type":"Nat"}`。
- 标准类型用名称；依赖类型中的对象用 `$对象ID` 引用。算符的 `meaning` 说明参数含义、顺序及适用类型，或引用其定义。
- `scope.at` 引用当前命题 ID、绑定节点 ID 或上下文作用域 ID；命题 ID 使用输入提供的 ID。
- `status`：含义与绑定确定为 `resolved`，多种解释为 `candidate`，信息缺失为 `unknown`。后两者增加 `issues:[{"at":"对象或节点ID","detail":"问题或候选解释"}]`，需要定位的节点增加 `id`。

输出前检查引用、绑定范围、参数顺序及假设与结论的位置。
