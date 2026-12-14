# 两轮原文区间对照

[对应表](report.md)　[机器明细](stability.json)

按同一原文去空白后的字符区间取共同边界。句前缀单列，不用块号对齐。比较一个区间内的全部位置，范围按头、叶子及外层位置计算。跨段合并行无法单独分配，单列并显示涉及整行的目标。

定位状态也可能不同。部分定位只比已经列出的范围。空目标不算一致。相同原文及模型产生的两轮结果有相关性，此处只衡量本批输出的变化。

## 两轮请求与模型输出

两轮完整请求相同且都有有效模型回复的共 2 题，其中分组与位置均相同的 2 题，状态也相同的 2 题。

仅比较模型部分，忽略位置排列与理由措辞。调用重放沿用同一份回复，不能当作重新取样。请求不同的题目仍可比较原文区间，分歧也可能来自输入变化。

| 题目 | 有差异的请求字段 | 模型分组及位置相同 | 连同状态也相同 |
|---|---|---|---|
| p01 | blocks, pending, prefixes, relations, shortlist | 否 | 否 |
| p02 | 相同请求 | 是 | 是 |
| p03 | prefixes | 否 | 否 |
| p04 | blocks, pending, prefixes, relations, shortlist | 否 | 否 |
| p05 | blocks, pending, relations, shortlist, warnings | 否 | 否 |
| p06 | blocks, pending, relations, shortlist | 否 | 否 |
| p07 | blocks, pending, prefixes, relations, shortlist, warnings | 否 | 否 |
| p08 | prefixes | 否 | 否 |
| p09 | blocks | 是 | 是 |
| p10 | prefixes | 否 | 否 |
| p11 | blocks, pending, prefixes, relations, shortlist | 否 | 否 |
| p12 | prefixes | 否 | 否 |
| p13 | blocks, pending, prefixes, relations, shortlist | 否 | 否 |
| p14 | 相同请求 | 是 | 是 |
| p15 | prefixes | 是 | 是 |

## 1:1　共 73 段

位置相同 52，范围不同 5，合并行越界 15，至少一侧无位置 1。两轮状态集合不同 4 段。

| 命题 | A 轮块与位置 | B 轮块与位置 | 范围 | 两轮状态 |
|---|---|---|---|---|
| p01 | [b1](A/p01/report.md)　parameter.0, parameter.1, parameter.2, parameter.3 | [b1](B/p01/report.md)　parameter.0, parameter.1, parameter.2, parameter.3 | 位置相同 | 已定位 / 已定位 |
| p01 | [b2](A/p01/report.md)　parameter.4 | [b2](B/p01/report.md)　parameter.4 | 位置相同 | 已定位 / 已定位 |
| p01 | [b3](A/p01/report.md)　A | [b3](B/p01/report.md)　A | 位置相同 | 已定位 / 已定位 |
| p01 | [b4](A/p01/report.md)　E, F, G, ^D | [b4](B/p01/report.md)　E, F, G, ^D | 位置相同 | 已定位 / 已定位 |
| p01 | [b5](A/p01/report.md)　J | [b5](B/p01/report.md)　J | 位置相同 | 已定位 / 已定位 |
| p01 | [b7](A/p01/report.md)　S | [b8](B/p01/report.md)　S | 位置相同 | 已定位 / 已定位 |
| p02 | [b1](A/p02/report.md)　parameter.0, parameter.1, parameter.2, parameter.3 | [b1](B/p02/report.md)　parameter.0, parameter.1, parameter.2, parameter.3 | 位置相同 | 已定位 / 已定位 |
| p02 | [b2](A/p02/report.md)　parameter.4, parameter.5, parameter.8, parameter.9 | [b2](B/p02/report.md)　parameter.4, parameter.5, parameter.8, parameter.9 | 位置相同 | 已定位 / 已定位 |
| p02 | [b3](A/p02/report.md)　parameter.10, parameter.11, parameter.6, parameter.7 | [b3](B/p02/report.md)　parameter.10, parameter.11, parameter.6, parameter.7 | 位置相同 | 已定位 / 已定位 |
| p02 | [b4](A/p02/report.md)　parameter.12 | [b4](B/p02/report.md)　parameter.12 | 位置相同 | 已定位 / 已定位 |
| p02 | [b5](A/p02/report.md)　parameter.13 | [b5](B/p02/report.md)　parameter.13 | 位置相同 | 已定位 / 已定位 |
| p02 | [b6](A/p02/report.md)　A | [b6](B/p02/report.md)　A | 位置相同 | 已定位 / 已定位 |
| p03 | [b1](A/p03/report.md)　parameter.1 | [b1](B/p03/report.md)　parameter.0, parameter.1 | 范围不同 | 已定位 / 已定位 |
| p03 | [b2](A/p03/report.md)　B | [b2](B/p03/report.md)　B | 位置相同 | 已定位 / 部分定位 |
| p03 | [b3](A/p03/report.md)　^A（含相邻块） | [b3](B/p03/report.md)　C, ^A（含相邻块） | 合并行越界 | 已定位 / 已定位 |
| p03 | [b4](A/p03/report.md)　^A（含相邻块） | [b4](B/p03/report.md)　C, ^A（含相邻块） | 合并行越界 | 已定位 / 已定位 |
| p03 | [b5](A/p03/report.md)　^A（含相邻块） | [b5](B/p03/report.md)　C, ^A（含相邻块） | 合并行越界 | 已定位 / 已定位 |
| p03 | [b6](A/p03/report.md)　D（含相邻块） | [b6](B/p03/report.md)　D（含相邻块） | 合并行越界 | 部分定位 / 部分定位 |
| p03 | [b7](A/p03/report.md)　D（含相邻块） | [b7](B/p03/report.md)　D（含相邻块） | 合并行越界 | 部分定位 / 部分定位 |
| p03 | [b8](A/p03/report.md)　D（含相邻块） | [b8](B/p03/report.md)　D（含相邻块） | 合并行越界 | 部分定位 / 部分定位 |
| p04 | [b1](A/p04/report.md)　parameter.0, parameter.1, parameter.2, parameter.3 | [b1](B/p04/report.md)　parameter.0, parameter.1, parameter.2, parameter.3 | 位置相同 | 已定位 / 已定位 |
| p04 | [b2](A/p04/report.md)　parameter.4 | [b2](B/p04/report.md)　parameter.4 | 位置相同 | 已定位 / 已定位 |
| p04 | [b3](A/p04/report.md)　^A, parameter.5 | [b3](B/p04/report.md)　^A, parameter.5 | 位置相同 | 已定位 / 已定位 |
| p04 | [b4](A/p04/report.md)　parameter.6 | [b4](B/p04/report.md)　parameter.6 | 位置相同 | 已定位 / 已定位 |
| p04 | [b5](A/p04/report.md)　F, ^B | [b5](B/p04/report.md)　F, ^B | 位置相同 | 已定位 / 已定位 |
| p04 | [b7](A/p04/report.md)　D | [b8](B/p04/report.md)　D | 位置相同 | 已定位 / 已定位 |
| p04 | [b8](A/p04/report.md)　E | [b9](B/p04/report.md)　E | 位置相同 | 已定位 / 已定位 |
| p05 | [b1](A/p05/report.md)　B, ^A | [b1](B/p05/report.md)　B, ^A | 位置相同 | 已定位 / 已定位 |
| p05 | [b2](A/p05/report.md)　D | [b2](B/p05/report.md)　D | 位置相同 | 已定位 / 已定位 |
| p06 | [b2](A/p06/report.md)　A | [b3](B/p06/report.md)　A | 位置相同 | 已定位 / 已定位 |
| p06 | [b3](A/p06/report.md)　D | [b4](B/p06/report.md)　D | 位置相同 | 已定位 / 已定位 |
| p06 | [b4](A/p06/report.md)　D, parameter.5 | [b5](B/p06/report.md)　D, parameter.3, parameter.5 | 范围不同 | 部分定位 / 部分定位 |
| p07 | [b1](A/p07/report.md)　parameter.0 | [b1](B/p07/report.md)　parameter.0 | 位置相同 | 部分定位 / 部分定位 |
| p07 | [b2](A/p07/report.md)　A | [b2](B/p07/report.md)　A | 位置相同 | 已定位 / 已定位 |
| p07 | [b3](A/p07/report.md)　B | [b3](B/p07/report.md)　B（含相邻块） | 合并行越界 | 部分定位 / 部分定位 |
| p07 | [b4](A/p07/report.md)　B | [b4](B/p07/report.md)　B（含相邻块） | 合并行越界 | 部分定位 / 部分定位 |
| p07 | [b6](A/p07/report.md)　C | [b7](B/p07/report.md)　C | 位置相同 | 已定位 / 已定位 |
| p08 | [b1](A/p08/report.md)　parameter.0 | [b1](B/p08/report.md)　parameter.0 | 位置相同 | 部分定位 / 部分定位 |
| p08 | [b2](A/p08/report.md)　空 | [b2](B/p08/report.md)　^A, ^B（含相邻块） | 合并行越界 | 未判定 / 部分定位 |
| p08 | [b3](A/p08/report.md)　^A, ^B | [b3](B/p08/report.md)　^A, ^B（含相邻块） | 合并行越界 | 部分定位 / 部分定位 |
| p08 | [b4](A/p08/report.md)　C | [b4](B/p08/report.md)　C | 位置相同 | 已定位 / 已定位 |
| p09 | [b1](A/p09/report.md)　A | [b1](B/p09/report.md)　A | 位置相同 | 已定位 / 已定位 |
| p10 | [b1](A/p10/report.md)　parameter.0, parameter.2, parameter.3 | [b1](B/p10/report.md)　parameter.0, parameter.2, parameter.3 | 位置相同 | 已定位 / 已定位 |
| p10 | [b2](A/p10/report.md)　parameter.1, parameter.5, parameter.6, parameter.7 | [b2](B/p10/report.md)　parameter.1, parameter.4, parameter.5, parameter.6, parameter.7 | 范围不同 | 已定位 / 已定位 |
| p10 | [b3](A/p10/report.md)　A | [b3](B/p10/report.md)　A | 位置相同 | 已定位 / 已定位 |
| p10 | [b4](A/p10/report.md)　C, ^B | [b4](B/p10/report.md)　C, ^B | 位置相同 | 已定位 / 已定位 |
| p10 | [b5](A/p10/report.md)　F | [b5](B/p10/report.md)　F | 位置相同 | 已定位 / 已定位 |
| p11 | [b2](A/p11/report.md)　B | [b3](B/p11/report.md)　B | 位置相同 | 已定位 / 已定位 |
| p11 | [b3](A/p11/report.md)　C | [b4](B/p11/report.md)　C | 位置相同 | 已定位 / 已定位 |
| p12 | [b1](A/p12/report.md)　parameter.0, parameter.1, parameter.2, parameter.3, parameter.4, parameter.5 | [b1](B/p12/report.md)　parameter.0, parameter.1, parameter.4, parameter.5 | 范围不同 | 已定位 / 已定位 |
| p12 | [b2](A/p12/report.md)　^A（含相邻块） | [b2](B/p12/report.md)　^A（含相邻块） | 合并行越界 | 已定位 / 已定位 |
| p12 | [b3](A/p12/report.md)　^A（含相邻块） | [b3](B/p12/report.md)　^A（含相邻块） | 合并行越界 | 已定位 / 已定位 |
| p12 | [b4](A/p12/report.md)　^A（含相邻块） | [b4](B/p12/report.md)　^A（含相邻块） | 合并行越界 | 已定位 / 已定位 |
| p12 | [b5](A/p12/report.md)　^B | [b5](B/p12/report.md)　^B | 位置相同 | 已定位 / 已定位 |
| p12 | [b6](A/p12/report.md)　C | [b6](B/p12/report.md)　C | 位置相同 | 已定位 / 已定位 |
| p12 | [b7](A/p12/report.md)　E | [b7](B/p12/report.md)　空 | 至少一侧无位置 | 部分定位 / 未判定 |
| p12 | [b8](A/p12/report.md)　F | [b8](B/p12/report.md)　F | 位置相同 | 已定位 / 已定位 |
| p13 | [b1](A/p13/report.md)　parameter.0, parameter.2 | [b1](B/p13/report.md)　parameter.0, parameter.1, parameter.2 | 范围不同 | 已定位 / 已定位 |
| p13 | [b2](A/p13/report.md)　B, D, G, ^A | [b2](B/p13/report.md)　B, D, G, ^A | 位置相同 | 已定位 / 已定位 |
| p13 | [b3](A/p13/report.md)　^K | [b3](B/p13/report.md)　^K | 位置相同 | 部分定位 / 已定位 |
| p13 | [b5](A/p13/report.md)　AC | [b6](B/p13/report.md)　AC | 位置相同 | 已定位 / 已定位 |
| p13 | [b6](A/p13/report.md)　O | [b7](B/p13/report.md)　O | 位置相同 | 已定位 / 已定位 |
| p13 | [b7](A/p13/report.md)　Q, S, ^L | [b8](B/p13/report.md)　Q, S, ^L | 位置相同 | 已定位 / 已定位 |
| p13 | [b8](A/p13/report.md)　W | [b9](B/p13/report.md)　W | 位置相同 | 已定位 / 已定位 |
| p13 | [b9](A/p13/report.md)　X | [b10](B/p13/report.md)　X | 位置相同 | 已定位 / 已定位 |
| p13 | [b10](A/p13/report.md)　Z（含相邻块） | [b11](B/p13/report.md)　Z（含相邻块） | 合并行越界 | 已定位 / 已定位 |
| p13 | [b11](A/p13/report.md)　Z（含相邻块） | [b12](B/p13/report.md)　Z（含相邻块） | 合并行越界 | 已定位 / 已定位 |
| p14 | [b1](A/p14/report.md)　A, parameter.0, parameter.1, parameter.2, parameter.3 | [b1](B/p14/report.md)　A, parameter.0, parameter.1, parameter.2, parameter.3 | 位置相同 | 已定位 / 已定位 |
| p14 | [b2](A/p14/report.md)　B | [b2](B/p14/report.md)　B | 位置相同 | 已定位 / 已定位 |
| p15 | [b1](A/p15/report.md)　parameter.1, parameter.3, parameter.4, parameter.5 | [b1](B/p15/report.md)　parameter.1, parameter.3, parameter.4, parameter.5 | 位置相同 | 已定位 / 已定位 |
| p15 | [b2](A/p15/report.md)　parameter.6 | [b2](B/p15/report.md)　parameter.6 | 位置相同 | 已定位 / 已定位 |
| p15 | [b3](A/p15/report.md)　A | [b3](B/p15/report.md)　A | 位置相同 | 已定位 / 已定位 |
| p15 | [b4](A/p15/report.md)　B | [b4](B/p15/report.md)　B | 位置相同 | 已定位 / 已定位 |

## 1:2　共 7 段

位置相同 5，范围不同 1，合并行越界 1。两轮状态集合不同 3 段。

| 命题 | A 轮块与位置 | B 轮块与位置 | 范围 | 两轮状态 |
|---|---|---|---|---|
| p01 | [b6](A/p01/report.md)　P, Q, R, ^O | [b6+b7](B/p01/report.md)　P, Q, R, ^O | 位置相同 | 已定位 / 已定位 |
| p04 | [b6](A/p04/report.md)　C | [b6+b7](B/p04/report.md)　C, D | 范围不同 | 已定位 / 已定位、部分定位 |
| p05 | [b3](A/p05/report.md)　F | [b3+b4](B/p05/report.md)　F | 位置相同 | 已定位 / 已定位 |
| p06 | [b1](A/p06/report.md)　parameter.0, parameter.1, parameter.2, parameter.3, parameter.4, parameter.5 | [b1+b2](B/p06/report.md)　parameter.0, parameter.1, parameter.2, parameter.3, parameter.4, parameter.5 | 位置相同 | 部分定位 / 已定位 |
| p07 | [b5](A/p07/report.md)　B | [b5+b6](B/p07/report.md)　B（含相邻块） | 合并行越界 | 部分定位 / 部分定位 |
| p11 | [b1](A/p11/report.md)　A, parameter.1, parameter.3, parameter.4 | [b1+b2](B/p11/report.md)　A, parameter.1, parameter.3, parameter.4 | 位置相同 | 已定位 / 已定位 |
| p13 | [b4](A/p13/report.md)　M | [b4+b5](B/p13/report.md)　M | 位置相同 | 部分定位 / 已定位、未判定 |
