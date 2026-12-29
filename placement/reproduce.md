# 复核四次预算实验

## 从存档复算

在仓库根目录用 CPython 3.12 和标准库运行。保留断言，无需上游代码或网络。

```bash
python3 -E -B placement/check.py
```

[检查器](check.py)校验本轮及依赖的文件摘要，运行 12 项测试。它从位图复算筛查，从历史成员、代码分析记录和存档参考值重建四个阶段、16 种配置、对照及两组各 32 次扰动。它还核对开发集上轮选例与原始存档相同，检查四个锁定输入的实测输出与全池记录一致。最后由 [validate.py](validate.py) 和 [reach.py](reach.py) 核查上游新增输入和扩展搜索。全库校验用 `python3 -B -u tools/verify.py`，另有原表单归档时可加 `--forms "$FORMS"`。

## 重放入选链

在隔离的 Linux 环境使用系统 Python、Git、GCC、CMake、curl、系统管理的 Bubblewrap 和允许创建用户命名空间的内核。实际执行上游历史代码须通过[隔离启动器](../tools/subject_sandbox.py)。不要把包含符号链接的构建树作为输入挂载。下列可选准备步骤复用[上轮脚本](../triggers/rebuild.sh)的下载和构建段，还会用到 pip、Node、npm 和 JDK 17。准备段在启动上轮筛查前停止。

```bash
set -euo pipefail
WORK=$(mktemp -d)
cd triggers
sed '/^python3 -B panel.py/,$d' rebuild.sh | bash -s -- "$WORK"
git -C "$WORK/mistune" fetch --no-tags origin refs/pull/533/head:refs/screen/pr/533
git -C "$WORK/markdown" fetch --no-tags origin refs/pull/1503/head:refs/screen/pr/1503
cd ../placement
```

已有构建时直接从 `placement` 目录执行下面的脚本。`WORK` 为绝对路径，包含 [项目](../rules/core.py) Git 仓库、`deps`、`build/src` 下的 cmark 和 `bin/md4c` 下的 [MD4C](../rules/oracle.py) 适配器。保留 [chains.csv](results/chains.csv) 中的四版和历史对象，尤其要能读取 Mistune 的 `ba7073d5f4` 及 Python-Markdown 的 `0cc9aa4faa`、`494f3217`。输出目录须尚不存在。

```bash
bash rebuild.sh "$WORK" "$WORK/replayed"
```

[脚本](rebuild.sh)默认复用主筛查、补查位图及旧覆盖，重跑定向面板，重新解析历史测试和生产变更，重建并执行选例，复查四版结果、上游证据和额外单步搜索，逐文件比对结果。没有用重跑结果补录历史通过或覆盖。开发集直接复用原记录。如需查询公开覆盖服务，只在结果副本中移开对应新链的 `history` 文件，再执行 `python3 -B cohort.py "$WORK" "$COPY" --online`。记录过期或旧 Git 对象不可用时，保留缺失状态，不代入最新提交的记录。

## 重新筛查全部窗口

如需连同最初的五个项目重新筛查，另需 commonmark-java 和 ECJ。下载公开 PR 引用以取得[登记窗口](results/windows.json)中的历史对象，运行时不重新选取窗口。

```bash
for a in mistune marko markdown markdown-it-py
do
  git -C "$WORK/$a" fetch --no-tags origin '+refs/pull/*/head:refs/screen/pr/*'
done
bash rebuild.sh "$WORK" "$WORK/rescreened" --rescreen
```

本轮初筛在合并上游执行隔离更新前完成。后续补查与入选链重放均使用隔离启动器。为适配系统 Bubblewrap，在可信启动进程中用 `resource.setrlimit` 设定硬限制。已用留存 Git 对象及编译产物重放默认流程，结果一致。没有从空目录再次下载、构建并复跑完整初筛和补查。

## 阅读数据

| 文件 | 核查要点 |
|---|---|
| [筛查](results/screen.csv) | [主筛查](challenge.py)的十六进制位图最低位为第一例。[补查](follow.py)在最初 12,452 例后追加 10,133 例。多个提议共用主线前缀，行数不能直接相加。[定向复核](focused.py)单列 |
| [链表](results/chains.csv) 和 [历史证据](results/history/) | `end` 必须早于整个引入分支的 `cutoff`。记录支持套件通过及行覆盖，无法证明某个输入经过某一行。`relative` 是整篇文档相对一致性断言 |
| [位置](results/positions.csv) 和 [选例](results/inputs.csv) | 父例触发区间与实际替换区间均用 Python 字符串从零开始、左闭右开的下标。`operation` 只标记新识别的隐式操作。位置关联由启发式推断。长文本在表中可能缩略 |
| [原始观测](results/observations/) 和 [额外搜索](results/ceiling.csv) | 每链压缩 JSON 保存选例和四版输出。`ceiling.json.gz` 后缀文件保存另付成本的诊断。`added_union` 和 `reference_union` 同一链内重复展示，只计一次 |
| [逐链结果](results/primary.csv)、[阶段](results/stages.csv)、[互换](results/factorial.csv)、[效应](results/effects.csv) | 四位依次控制隐式操作、定位生成、截断、分配。`0000` 是上轮，`1111` 是新方法。`prior` 是单独复核的上轮结果 |
| [汇总](results/summary.csv) 和 [稳定性](results/stability.csv) | `dev` 为开发集，`test` 为首批，`proposal` 与 `focused` 是补充。`explore` 仅供诊断。`absolute` 剔除相对断言。`margin` 记录相对最强对照的命中差 |

见[预先约定](design.md)、[案例限制](cases.md)及[数据许可](results/NOTICE.md)。
