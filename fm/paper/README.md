# When Can a Verifier Afford to Skip a Test?

[英文初稿 PDF](paper.pdf) · [LaTeX 入口](main.tex) · [中文审稿备忘录](REVIEW.zh.md) · [复现说明](REPLICATION.md)

当每种需求解释都允许这次修改时，批准它可以不问用户。要保证省掉不必要的昂贵检查，最坏情况下却可能需要问完所有人。论文用两个可区分的询问门槛解释这个现象，并讨论多项测试复用同一份构建产物时，能提前承诺执行多少检查。

本版按 [FM 2027 Regular Papers](https://conf.researchr.org/track/fm-2027/fm-2027-event-track-fm2027) 的英文 LNCS 版式整理。编译后正文第 1 至 14 页，参考文献第 15 页，详细证明、机械化范围和补充实验第 16 至 21 页。正文末尾包含 AI 使用说明。

## 阅读顺序

| 位置 | 核心内容 | 证据或实现 |
| --- | --- | --- |
| [第 1 至 2 节](main.tex) | 条件需求与两份逐输入最低证据 | [七次真实评审](../replay-lab/CASES.md) |
| [第 3 节](bounds.tex) | 从成功路径恢复启用规则、两个门槛、投票算法 | [Lean 双测试定理](../slack/proof/Gate.lean) · [算法](../slack/threshold.py) |
| [第 4 节](shared.tex) | 共享工作按价位求下界、限制先测集合 | [反例族](gap.tex) · [Lean 迁移证明](../shared-cost/proof/Reuse.lean) |
| [第 5 节](study.tex) | 小模型、评审回放与构建对照 | [构建记录](../shared-cost/CASES.md) · [新增分析](review_checks.py) |
| [第 6 至 8 节](context.tex) | 相关工作、适用范围、结论 | [文献](references.bib) |
| [附录](appendix.tex) | 递推证明、紧例、证明范围和完整数值 | [审计脚本](reproduce.sh) |

### 这版新增的检验

- [成功路径下界](evidence/trace.csv) 与价位下界取大值，在 [22,112 个可行设置](evidence/grid.csv) 中有 19,124 个恰好等于最优值。[独立必测项反例](evidence/gap.csv) 说明两者合起来仍可能任意低估成本。
- [固定顺序对照](evidence/orders.csv) 穷举 420 次比较。在三个项目的 21 个设置中，固定冷启动成本顺序，允许中间提问和提前停止，全部达到最优。现有构建实验证明不了动态改序的额外价值。
- [结果集合敏感性](evidence/support.csv) 在两个已观察结果上逐一补入第三种结果。每个后端有 9 种补入会提高首次可行的询问门槛，另有 8 种会提高达到最优成本所需的门槛。
- 这些增量实验基于已有样本和模型。三项构建来自同一标准，需求激活规则由研究者给定。用户互动、真实等待时间和新项目外推依然缺少直接证据。

## 编译和复核

在本目录使用 TeX Live、LaTeXmk、BibTeX 和 Python 3。所需 LaTeX 宏包包括 Latin Modern、AMS、TikZ、booktabs、microtype 和 hyperref。[模板归属](THIRD-PARTY.md) 随源文件提供。

```bash
bash build.sh
python3 validate.py
```

第一条命令在临时目录编译，检查未解析引用、越界及正文页数后写入 `paper.pdf`。第二条在完整仓库或复现包内核对正文的汇总数值。完整复核使用 Python 3.12、Lean 4.15.0，并保留相邻的四个研究目录。

```bash
bash reproduce.sh
python3 artifact.py
```

最后一条命令需在 Git 仓库内运行。它从跟踪文件和本目录的复核脚本生成 `replication.zip`，保留原始实验对象的标识并去除仓库历史。完整复核从已存记录重算表格，重新计时是独立流程。

## 匿名评审前

这份公开工作稿和离线包不能替代匿名托管。投稿前须审查复现包、将其放在匿名仓库、从无登录环境验证访问。在本地新建 `artifact-link.tex` 写入指向真实匿名地址的一句英文和 `\url{...}`，正文会在复现说明处自动引入。重新编译并检查匿名稿的标题、身份信息、页数和 AI 使用说明。内部评审备忘录不属于论文。
