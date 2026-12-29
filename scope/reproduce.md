# 复核与重放

## 从公开存档复算

在仓库根目录运行，使用 Python 3.12 标准库并保留断言。

```bash
python3 -E -B scope/check.py
python3 -E -B tools/paper_inventory.py --check
```

[检查器](check.py)沿用[上一轮](../placement/check.py)的摘要依赖，运行 12 项测试，核对时间、输入来源、四次选例与版本结果。然后从位图恢复初筛，从事后补查记录复算资格，从政策输入及参考值重建 32 种配置和扰动。所有 CSV 都按字节核对。第二条命令检查[跨轮索引](../docs/chain-inventory.csv)。

## 从真实版本重放

沿用[上轮构建环境](../placement/reproduce.md)，其中 WORK 为绝对路径。按该说明准备历史 Git 仓库、cmark、MD4C 和 Python 包，另需获取 Mistune 的四个正式版标签及各项目公开 PR 引用。使用已有固定窗口，不运行重新选窗。以下命令在本仓库的 scope 目录执行。输出目录必须尚不存在。

```bash
cd scope
for a in mistune markdown marko markdown-it-py
do
  git -C "$WORK/$a" fetch --no-tags origin '+refs/pull/*/head:refs/screen/pr/*'
done
git -C "$WORK/mistune" fetch origin tag v3.2.0 tag v3.2.1 tag v3.3.2 tag v3.3.3
bash rebuild.sh "$WORK" "$WORK/scope-replay"
```

默认复用首批位图和旧行号，重建补查、版本区间、历史资格、源代码特征、真实选择与事后重放，再与存档逐文件比较。加第三参数 `--rescreen` 可重跑初筛。使用 Linux 及仓库的隔离启动器。首次筛查及默认重放已实际执行并核对。未在空环境第二次构建全部依赖。历史公开对象若过期，请记录缺失。首次获取覆盖时在新的结果副本中使用 `python3 -B evidence_scope.py "$WORK" "$COPY" new --online`，只为缺少本地历史文件的新链查询原始 SHA。

## 数据阅读

- [窗口](results/windows.json)按入口分组，位图从最低位开始。提案共享主线前缀，表格只计提案新增的末步。首批中不可比较的输入不计作失败。[补查](results/followup.csv)与[正式版本](results/release.json)独立。
- [证据](results/history/)为修改前的套件成员、原始覆盖行号及静态对应关系。0 和 2 代表命中和部分命中。Marko 只支持整篇相对断言。`chains.csv` 包含排除记录，其余计分表不含排除链。
- [选例](results/primary.csv)的编号按链关联 [inputs.csv](results/inputs.csv)。可读文本有缩短，完整输入输出见压缩 JSON。`audit` 来源可包含其他消融配置的候选。`extra_ref` 仅供事后核查。
- 五位清单依次对应 E、R、G、K、S。[逐链](results/stages.csv)记录首次丢失，[互换](results/factorial.csv)中每个开关每链有 16 组配对，包括无作用的组合。`common_queries` 统计公共准备，`extra_queries` 是增量去重口径。共享准备和多策略共用缓存没有算成候选额外执行收益。
- `explore` 为三类新链的描述性汇总，`absolute` 去除相对断言，`omit-` 逐一移除项目。只有 `main` 用于主线门槛。`margin` 为相对最强人工、静态或上轮对照的净命中。
