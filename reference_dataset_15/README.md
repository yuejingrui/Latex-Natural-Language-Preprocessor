# 高级数学参考数据集：15 条命题与 Lean 形式化

交付标准：准确陈述、Lean 类型检查、逐条语义核对。用户允许显式 `sorry`；本数据集不是已完成证明的定理库。

优先阅读 [命题与 Lean 形式化（15 条）](命题与Lean形式化_15条.md)。机器可读版本为 [data/dataset.jsonl](data/dataset.jsonl)，保留来源文本、声明、源文件位置、语义说明及验证状态。

## 文件

| 文件 | 内容 |
| --- | --- |
| `ReferenceDataset15/Geometry.lean` | p01、p02、p03、p04、p06；流形、分布、坐标及子流形定义 |
| `ReferenceDataset15/Forms.lean` | p05、p07、p08；微分形式、外积、可定向性、单位球链同伦 |
| `ReferenceDataset15/Quantum.lean` | p09；Clifford 振幅与有限状态图灵机、统一多项式时间界 |
| `ReferenceDataset15/Algebra.lean` | p10、p12、p13 |
| `ReferenceDataset15/Tor.lean` | p11；一般环的平衡张量积、自由消解及 Tor 同调 |
| `ReferenceDataset15/Analysis.lean` | p14、p15；Riemann 和、相对连续性、弱收敛 |
| `ReferenceDataset15.lean` | 导入全部 15 条命题的总入口 |
| `审校约定.md` | 用户确认的术语、校正和范围 |
| `semantic_notes.json` | 逐条语义核对记录 |
| `validation/` | 编译日志、退出码、源文件及下载归档 SHA256 |

## 本机复现

本目录已有可用依赖，使用 PowerShell：

```powershell
Set-Location -LiteralPath 'D:\FuDan\fdurop\nl logic tree\reference_dataset_15'
.\verify.ps1
python export_dataset.py
lake env lean ReferenceDataset15.lean
```

VS Code 应打开本目录，而不是只打开单个 Lean 文件。`lean-toolchain` 固定 Lean 4.36.0，Mathlib 固定 v4.36.0。

由于本机 GitHub Git 代理不可连接，依赖从官方 GitHub codeload 归档下载，放在 `vendor/`。其余依赖的提交来自 Mathlib 自带的 `lake-manifest.json`，下载归档哈希记于 `validation/archive_hashes.json`。`vendor/`、`downloads/`、`.lake/` 不应当作为参考数据样本提交或分发。初始化过程未修改全局 Git 代理。

在另一台已安装 Lean/Elan 的 Windows 电脑上，可先运行 `.\bootstrap.ps1` 下载并核对相同版本的依赖，再运行上述检查命令。脚本已做 PowerShell 语法检查；下载、缓存构建和复制步骤与本次实际安装采用的步骤相同，尚未在第二台空白环境另行测试。

## 验证含义与边界

- 15 条主命题、6 个源文件及总入口均通过实际 Lean 类型检查，结果见 `validation/results.json`。
- 主命题证明保留 `sorry`；形式空间的封闭性、外积光滑性、张量映射良定义以及自由消解存在性等辅助证明也有显式 `sorry`。它们必须一起计入未完成证明，不能只数主命题。
- `validation/Axioms.lean` 和对应日志通过 `#print axioms` 展示各声明的公理依赖，明确暴露 `sorryAx`，不将其包装成无占位的证明。
- 数学对象和运算已给出定义；没有用未解释的 `Frobenius`、`Tor`、`StrongSimulation` 等谓词代替定理内容。
- `ManifoldOn` 的结构唯一性按数学含义表达：同一底集上的恒等映射为微分同胚。不同但相容的图册无需在 Lean 中逐字段相等。
- p11 自行实现一般环上的平衡张量积，是为保留用户确认的非交换环范围；不是把一般环擅自改为交换环。
- 语义保真由原文、确认约定、定义及逐条说明共同支持；类型检查本身不会证明自然语言与 Lean 完全对应。
- 15 条均已作主 agent 语义核对；额外的 DeepSeek 独立审核仅 p09/p11 完成（验证码 `CKQ7-JA9`），其余分组因服务输出上限失败。详细结果和限制见 [验证报告](验证报告.md)，没有将失败审核计为通过。

数据集中每条 Lean 声明的定义上下文以实际源文件为准。抽取单条作评测时，应同时提供这些定义，不能只保留定理名称。
