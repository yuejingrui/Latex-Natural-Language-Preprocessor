# Lean 形式树提取

在仓库根目录执行。用 [Elan](https://github.com/leanprover/elan) 安装 `leanprover/lean4:v4.36.0`，Python 测试版本为 3.13。无需模型即可运行以下检查。

```powershell
python -B -X utf8 formal_pipeline/test_pipeline.py
python -B -X utf8 formal_pipeline/test_end_to_end.py
```

第二条在临时目录生成一个有证明的 Lean 命题和对应分块，编译、建树、核验并匹配到子树 A。它只需要 Lean 标准库，结束后自动清理。

## 实际工程

默认使用同级 `nl logic tree/reference_dataset_15`。工程源码见 [feat/logical-blocks](https://github.com/yuejingrui/Latex-Natural-Language-Preprocessor/tree/feat/logical-blocks/reference_dataset_15)，按该工程说明准备依赖并运行 `verify.ps1` 和数据导出。自然语言分块目录在根目录 [inputs.json](../inputs.json) 的 `rounds` 中配置。历史 A/B 分块、Mathlib 编译缓存和模型服务配置需另行准备。

```powershell
python -B -X utf8 run.py --build-formal --project "../nl logic tree/reference_dataset_15" --mode program
python -B -X utf8 formal_pipeline/test_conclusion_split.py
```

第一条通过 [FormalExport.lean](FormalExport.lean) 提取语法和逻辑结构，由 [conclusion_split.py](conclusion_split.py) 导出原树及可选展开视图。程序验证源码、绑定和算子树后，直接将本次目录交给匹配器。建树失败会停止，不回退到旧结果。可用 `--ids` 选择部分命题，用 `--unfold` 指定定义全名，后面不跟名称时禁用展开。只建树可运行 `python formal_pipeline/run_pipeline.py --project 工程目录`。

换用同格式工程时可在配置中用 `project` 替代 `formal` 并传入 `--build-formal`。配置路径相对于配置文件，命令行 `--project` 相对当前目录且优先。工程应包含 `lean-toolchain`、已编译模块、`validation/source_hashes.json`（含 file、sha256 的记录数组）以及 `data/dataset.jsonl`。每行含 id、title_zh、source_text、lean_file、lean_declaration 和 lean_statement。声明使用全限定名，陈述使用在源文件中唯一出现的 theorem 签名，不含证明。输入和编译上下文须来自可信工程。

形式树在 `formal_pipeline/runs/<批次>/`，入口为 `conclusions.md`。匹配结果在根目录 `runs/<批次>/review.html`。独立检查可运行 `python formal_pipeline/validate_run.py`。源码位置使用 UTF-8 字节偏移，无法精确定位时保留包围范围。提取过程检查陈述结构，不补全证明。

算子树适配器使用 [ASSESS 的 OPTBuilder](https://github.com/XiaoyangLiu-sjtu/ASSESS/blob/62697490911ebddc83fe1ed8dbfb4db1d0d38f27/src/opter.py)，随附[代码节选](third_party/assess/opter.py)与 [Apache-2.0 许可证](third_party/assess/LICENSE)。输入来自 Lean.Syntax 的源码范围，省略上游可视化和相似度组件。
