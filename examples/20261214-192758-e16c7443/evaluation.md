# 对照已有分析候选

[查看匹配运行](report.md)　20261214-192758-e16c7443

每轮每组计一次。先核对原文、块边界、角色、关系和位置路径，再取各块实际目标的并集。跨出参考块组单列。“位置相同”要求原子、整树、头、外层键完全相同。“范围相同”允许将整树列成头与下级。“仅外层范围有别”要求有交集且仅外层组件不同。状态与位置分开统计。

这是与有限分析候选的重合情况，不是保真度或语义准确率。在旧材料中带问号的组单列。没有参考的块不纳入分母。

## A 轮

对照 50 组，旧候选位置含问号 4 组。其余 46 组中，位置相同 41，局部交集 1，仅外层范围有别 2，越过区间 1，范围相同，分组有别 1。位置相同且所有块均报已定位 36 组。

| 题目与块 | 旧候选 | 实际位置 | 位置对照 | 实际状态 |
|---|---|---|---|---|
| [p01 b6](A/p01/report.md) | P, Q, R, ^O | P, Q, R, ^O | 位置相同 | matched |
| [p01 b7](A/p01/report.md) | S | S | 位置相同 | matched |
| [p01 b4](A/p01/report.md) | E, F, G, ^D | E, F, G, ^D | 位置相同 | matched |
| [p01 b5](A/p01/report.md) | J | J | 位置相同 | matched |
| [p01 b3](A/p01/report.md) | A | A | 位置相同 | matched |
| [p01 b1](A/p01/report.md) | parameter.0, parameter.1, parameter.2, parameter.3 | parameter.0, parameter.1, parameter.2, parameter.3 | 位置相同 | matched |
| [p01 b2](A/p01/report.md) | parameter.4 | parameter.4 | 位置相同 | matched |
| [p02 b4](A/p02/report.md) | parameter.12 | parameter.12 | 位置相同 | matched |
| [p02 b5](A/p02/report.md) | parameter.13 | parameter.13 | 位置相同 | matched |
| [p02 b6](A/p02/report.md) | A | A | 位置相同 | matched |
| [p02 b1](A/p02/report.md) | parameter.0, parameter.1, parameter.2, parameter.3 | parameter.0, parameter.1, parameter.2, parameter.3 | 位置相同 | matched |
| [p02 b2](A/p02/report.md) | parameter.4, parameter.5, parameter.8, parameter.9 | parameter.4, parameter.5, parameter.8, parameter.9 | 位置相同 | matched |
| [p02 b3](A/p02/report.md) | parameter.10, parameter.11, parameter.6, parameter.7 | parameter.10, parameter.11, parameter.6, parameter.7 | 位置相同 | matched |
| [p03 b3+b4+b5](A/p03/report.md) | C, ^A | ^A | 局部交集 | matched |
| [p03 b6+b7+b8](A/p03/report.md) | D | D | 位置相同 | partial |
| [p03 b2](A/p03/report.md) | B | B | 位置相同 | matched |
| [p04 b6](A/p04/report.md) | C | C | 位置相同 | matched |
| [p04 b5](A/p04/report.md) | F, ^B | F, ^B | 位置相同 | matched |
| [p05 b2](A/p05/report.md) | D | D | 位置相同 | matched |
| [p05 b1](A/p05/report.md) | B, ^A | B, ^A | 位置相同 | matched |
| [p05 b3](A/p05/report.md) | F | F | 位置相同 | matched |
| [p06 b1](A/p06/report.md) | parameter.0, parameter.1, parameter.2, parameter.3, parameter.4, parameter.5 | parameter.0, parameter.1, parameter.2, parameter.3, parameter.4, parameter.5 | 位置相同 | partial |
| [p06 b2](A/p06/report.md) | A | A | 位置相同 | matched |
| [p06 b4](A/p06/report.md) | D, parameter.3, parameter.5 | D, parameter.5 | 待定参考 · 仅外层范围有别 | partial |
| [p07 b3+b4+b5](A/p07/report.md) | B | B | 位置相同 | partial |
| [p07 b2](A/p07/report.md) | A | A | 位置相同 | matched |
| [p07 b6](A/p07/report.md) | C | C | 位置相同 | matched |
| [p07 b1](A/p07/report.md) | parameter.0 | parameter.0 | 位置相同 | partial |
| [p08 b4](A/p08/report.md) | C | C | 位置相同 | matched |
| [p08 b3](A/p08/report.md) | ^A, ^B | ^A, ^B | 待定参考 · 位置相同 | partial |
| [p09 b1](A/p09/report.md) | A | A | 位置相同 | matched |
| [p10 b5](A/p10/report.md) | F | F | 位置相同 | matched |
| [p10 b4](A/p10/report.md) | C, ^B | C, ^B | 位置相同 | matched |
| [p10 b3](A/p10/report.md) | A | A | 位置相同 | matched |
| [p11 b1](A/p11/report.md) | A | A, parameter.1, parameter.3, parameter.4 | 仅外层范围有别 | matched |
| [p11 b2](A/p11/report.md) | B | B | 位置相同 | matched |
| [p11 b3](A/p11/report.md) | C | C | 位置相同 | matched |
| [p12 b3+b4](A/p12/report.md) | ^A | ^A | 越过区间 | matched |
| [p12 b5+b6](A/p12/report.md) | B | C, ^B | 范围相同，分组有别 | matched |
| [p12 b7](A/p12/report.md) | E | E | 待定参考 · 位置相同 | partial |
| [p13 b10+b11](A/p13/report.md) | Z | Z | 位置相同 | matched |
| [p13 b3](A/p13/report.md) | ^K | ^K | 位置相同 | partial |
| [p13 b5](A/p13/report.md) | AC | AC | 位置相同 | matched |
| [p13 b4](A/p13/report.md) | M, O, Q, S | M | 待定参考 · 局部交集 | partial |
| [p14 b1](A/p14/report.md) | A, parameter.0, parameter.1, parameter.2, parameter.3 | A, parameter.0, parameter.1, parameter.2, parameter.3 | 位置相同 | matched |
| [p14 b2](A/p14/report.md) | B | B | 位置相同 | matched |
| [p15 b4](A/p15/report.md) | B | B | 位置相同 | matched |
| [p15 b3](A/p15/report.md) | A | A | 位置相同 | matched |
| [p15 b1](A/p15/report.md) | parameter.0, parameter.1, parameter.2, parameter.3, parameter.4, parameter.5 | parameter.1, parameter.3, parameter.4, parameter.5 | 仅外层范围有别 | matched |
| [p15 b2](A/p15/report.md) | parameter.6 | parameter.6 | 位置相同 | matched |

## B 轮

对照 50 组，旧候选位置含问号 4 组。其余 46 组中，位置相同 42，局部交集 1，越过区间 1，范围相同，分组有别 1，仅外层范围有别 1。位置相同且所有块均报已定位 38 组。

| 题目与块 | 旧候选 | 实际位置 | 位置对照 | 实际状态 |
|---|---|---|---|---|
| [p01 b6+b7](B/p01/report.md) | P, Q, R, ^O | P, Q, R, ^O | 位置相同 | matched |
| [p01 b8](B/p01/report.md) | S | S | 位置相同 | matched |
| [p01 b4](B/p01/report.md) | E, F, G, ^D | E, F, G, ^D | 位置相同 | matched |
| [p01 b5](B/p01/report.md) | J | J | 位置相同 | matched |
| [p01 b3](B/p01/report.md) | A | A | 位置相同 | matched |
| [p01 b1](B/p01/report.md) | parameter.0, parameter.1, parameter.2, parameter.3 | parameter.0, parameter.1, parameter.2, parameter.3 | 位置相同 | matched |
| [p01 b2](B/p01/report.md) | parameter.4 | parameter.4 | 位置相同 | matched |
| [p02 b4](B/p02/report.md) | parameter.12 | parameter.12 | 位置相同 | matched |
| [p02 b5](B/p02/report.md) | parameter.13 | parameter.13 | 位置相同 | matched |
| [p02 b6](B/p02/report.md) | A | A | 位置相同 | matched |
| [p02 b1](B/p02/report.md) | parameter.0, parameter.1, parameter.2, parameter.3 | parameter.0, parameter.1, parameter.2, parameter.3 | 位置相同 | matched |
| [p02 b2](B/p02/report.md) | parameter.4, parameter.5, parameter.8, parameter.9 | parameter.4, parameter.5, parameter.8, parameter.9 | 位置相同 | matched |
| [p02 b3](B/p02/report.md) | parameter.10, parameter.11, parameter.6, parameter.7 | parameter.10, parameter.11, parameter.6, parameter.7 | 位置相同 | matched |
| [p03 b3+b4+b5](B/p03/report.md) | C, ^A | C, ^A | 位置相同 | matched |
| [p03 b6+b7+b8](B/p03/report.md) | D | D | 位置相同 | partial |
| [p03 b2](B/p03/report.md) | B | B | 位置相同 | partial |
| [p04 b6+b7](B/p04/report.md) | C | C, D | 局部交集 | matched / partial |
| [p04 b5](B/p04/report.md) | F, ^B | F, ^B | 位置相同 | matched |
| [p05 b2](B/p05/report.md) | D | D | 位置相同 | matched |
| [p05 b1](B/p05/report.md) | B, ^A | B, ^A | 位置相同 | matched |
| [p05 b3+b4](B/p05/report.md) | F | F | 位置相同 | matched |
| [p06 b1+b2](B/p06/report.md) | parameter.0, parameter.1, parameter.2, parameter.3, parameter.4, parameter.5 | parameter.0, parameter.1, parameter.2, parameter.3, parameter.4, parameter.5 | 位置相同 | matched |
| [p06 b3](B/p06/report.md) | A | A | 位置相同 | matched |
| [p06 b5](B/p06/report.md) | D, parameter.3, parameter.5 | D, parameter.3, parameter.5 | 待定参考 · 位置相同 | partial |
| [p07 b3+b4+b5+b6](B/p07/report.md) | B | B | 位置相同 | partial |
| [p07 b2](B/p07/report.md) | A | A | 位置相同 | matched |
| [p07 b7](B/p07/report.md) | C | C | 位置相同 | matched |
| [p07 b1](B/p07/report.md) | parameter.0 | parameter.0 | 位置相同 | partial |
| [p08 b4](B/p08/report.md) | C | C | 位置相同 | matched |
| [p08 b3](B/p08/report.md) | ^A, ^B | ^A, ^B | 待定参考 · 越过区间 | partial |
| [p09 b1](B/p09/report.md) | A | A | 位置相同 | matched |
| [p10 b5](B/p10/report.md) | F | F | 位置相同 | matched |
| [p10 b4](B/p10/report.md) | C, ^B | C, ^B | 位置相同 | matched |
| [p10 b3](B/p10/report.md) | A | A | 位置相同 | matched |
| [p11 b2](B/p11/report.md) | A | A | 位置相同 | matched |
| [p11 b3](B/p11/report.md) | B | B | 位置相同 | matched |
| [p11 b4](B/p11/report.md) | C | C | 位置相同 | matched |
| [p12 b3+b4](B/p12/report.md) | ^A | ^A | 越过区间 | matched |
| [p12 b5+b6](B/p12/report.md) | B | C, ^B | 范围相同，分组有别 | matched |
| [p12 b7](B/p12/report.md) | E | — | 待定参考 · 未定位 | undetermined |
| [p13 b11+b12](B/p13/report.md) | Z | Z | 位置相同 | matched |
| [p13 b3](B/p13/report.md) | ^K | ^K | 位置相同 | matched |
| [p13 b6](B/p13/report.md) | AC | AC | 位置相同 | matched |
| [p13 b4+b5](B/p13/report.md) | M, O, Q, S | M | 待定参考 · 局部交集 | matched / undetermined |
| [p14 b1](B/p14/report.md) | A, parameter.0, parameter.1, parameter.2, parameter.3 | A, parameter.0, parameter.1, parameter.2, parameter.3 | 位置相同 | matched |
| [p14 b2](B/p14/report.md) | B | B | 位置相同 | matched |
| [p15 b4](B/p15/report.md) | B | B | 位置相同 | matched |
| [p15 b3](B/p15/report.md) | A | A | 位置相同 | matched |
| [p15 b1](B/p15/report.md) | parameter.0, parameter.1, parameter.2, parameter.3, parameter.4, parameter.5 | parameter.1, parameter.3, parameter.4, parameter.5 | 仅外层范围有别 | matched |
| [p15 b2](B/p15/report.md) | parameter.6 | parameter.6 | 位置相同 | matched |

## 分块细查

仅对已有细分记录的组补查子区间。此处不重复计数。

- B/p01 b6　参考 P, Q, ^O，实际 P, Q, ^O，位置相同
- B/p01 b7　参考 R，实际 R，位置相同
