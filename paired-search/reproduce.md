# 复核历史版本上的需求与回归测试

[实验结论](README.md) · [上游提交](cases.md) · [冻结方案](plan.md) · [数据归属](results/NOTICE.md)

## 离线核查

在仓库根目录运行 `python3 tools/verify.py` 可复核全库。本节只查此次实验。使用 CPython 3.12，离线脚本只需要标准库，请保留默认断言检查。

```bash
cd paired-search
python3 -B evaluate.py --check --full
python3 -B audit.py --check
python3 -B tags.py --check
python3 -B stable.py --check
python3 -B test_pairs.py
```

`--full` 重新选择 67 项 × 8 策略 × 32 个种子的 17,152 条轨迹。省略时重新选主种子的 536 条轨迹，其他种子从哈希校验过的选例序列重新计分。两种方式都会对照主方法 268 对逐次实际调用，检查选择顺序、方向和所有非共同通过的原始输出。`stable.py --check` 独立重放 8 项 × 8 策略 × 32 种子的稳定版轨迹。

`evaluate.py` 不带 `--check` 时按存档生成评分表。`audit.py` 生成案例索引、局部分析和敏感性表。`tags.py`、`stable.py` 不带参数时从存档重算稳定版表。输出采用固定排序。`evidence.sha256` 记录生成与评分依赖的关键输入，需在本目录核验。二元组的位集合加速实现与事前提交 `6f84f06` 的集合实现逐项比对过，主种子的 536 条选择序列全部相同。

## 直接查看一条证据

在 `paired-search` 目录运行下列命令。表格中的七位版本号是改动提交的前缀，`i` 为输入编号。使用 `repr` 保留空格和制表符。

```bash
python3 -B - <<'PY'
from domains import load
from replay import status
inputs = load("corpus.json")["inputs"]
observed = load("observations.json")
tags = load("tags.json")
for c, i in [("018bb6c", "m233.tab"), ("e5696e5", "m5.outside"),
             ("b2aee1a", "m10"), ("739476e", "sep195")]:
    doc = inputs[i]
    old, new = observed[c][i]
    print(c, i, repr(doc["text"]), doc["config"])
    print("want", repr(doc["want"]))
    print("commit", status(doc, old, new), repr(old), repr(new))
    before, after = tags[c]
    x, y = before["out"][i], after["out"][i]
    print(before["tag"], after["tag"], status(doc, x, y), repr(x), repr(y))
PY
```

## 从上游源码重新运行

以下命令从仓库根目录开始。需要网络、Git、Linux、C 编译工具与 make。实测 Debian 13、CPython 3.12.14、Node 24.22.3、npm 11.19.1、CMake 3.31.6。建议使用不含私密信息的临时环境。工作目录下下载公开源码和工具，不修改归档。

```bash
set -eu
WORK=$(mktemp -d)
OUT="$WORK/out"
git clone -q --no-checkout https://github.com/mholt/PapaParse.git "$WORK/PapaParse"
git clone -q --no-checkout https://github.com/markdown-it/markdown-it.git "$WORK/markdown-it"
git clone -q --no-checkout https://github.com/commonmark/commonmark.js.git "$WORK/commonmark.js"
git clone -q --depth 1 -b 0.30.2 https://github.com/commonmark/cmark.git "$WORK/cmark"
test "$(git -C "$WORK/cmark" rev-parse HEAD)" = a8da5a2f252b96eca60ae8bada1a9ba059a38401

python3 -m venv "$WORK/env"
python3 -E -S tools/dependency_sandbox.py install --python "$WORK/env/bin/python" --no-deps cmake==3.31.6
mkdir "$WORK/build"
python3 -E -S tools/dependency_sandbox.py run --readable "$WORK/env" --readable "$WORK/cmark" \
  --writable "$WORK/build" -- \
  "$WORK/env/bin/cmake" -S "$WORK/cmark" -B "$WORK/build" -DCMARK_TESTS=OFF -DCMAKE_BUILD_TYPE=Release
python3 -E -S tools/dependency_sandbox.py run --readable "$WORK/env" --readable "$WORK/cmark" \
  --writable "$WORK/build" -- \
  "$WORK/env/bin/cmake" --build "$WORK/build" --parallel 3

cd paired-search
bash deps.sh "$WORK"
python3 -B domains.py "$WORK" "$OUT"
cmp "$OUT/corpus.json" results/corpus.json
cmp "$OUT/selection.json" results/selection.json

python3 -B replay.py "$WORK" "$OUT/observations.json"
cmp "$OUT/observations.json" results/observations.json
python3 -B replay.py "$WORK" "$OUT/live.json" --live
cmp "$OUT/live.json" results/live.json
python3 -B tags.py --run "$WORK" --out "$OUT/tags.json"
cmp "$OUT/tags.json" results/tags.json
python3 -B stable.py --run "$WORK" --out "$OUT/stable.json"
cmp "$OUT/stable.json" results/stable.json
```

`cmake` wheel 只在宿主侧下载，不安装或执行；安装和两个可执行文件入口均在断网、无凭证的强制沙箱内运行。后续使用生成的 cmark 可执行文件时，[domains.py](domains.py) 继续通过同一沙箱边界调用。

每一步读取仓库内已归档的前置材料，因此先逐字节核对上一步再继续。重新运行时六项 `cmp` 均通过。复核固定的样本无需重新决定哪些标题应纳入。`history.py` 固定第一父链范围和排除模式，`cards.py` 另列说明及所选样本。选择包含研究判断，无法由标题筛选程序单独复原。

`replay.py` 从指定提交导出入口和库源码，用 esbuild 打包，以 Node 权限模式运行。每个输入重新解析，批量运行和逐步运行使用同一比较器。`deps.sh` 固定直接依赖组，依据历史 manifest 的版本范围选择兼容组，不保证还原每次发布的全部传递依赖或当时运行环境。Markdown 用 cmark 的 C 接口生成改写例的预期，HTML 只做结构比较。CSV 预期来自历史用例或构造前的单元格。

## 数据字典

下面路径均相对本目录。CSV 中的 `case` 请按字符串读取，例如 `018bb6c` 及 `000d15d`。

| 文件 | 阅读方法 |
| --- | --- |
| [selection.json](results/selection.json) 与 [cards.py](cards.py) | 项目、改动与父提交 SHA、日期、上游标题。每张卡含主范围、保护范围、代表例、来源和要求 |
| [corpus.json](results/corpus.json) | `inputs` 有 7,729 个命名候选，字段为 `text/config/want/family/edit`。`topics`、`anchors` 和 `domains.prepare` 共同决定每项的去重池。共享候选按任务计算，合计 58,900 对 |
| [observations.json](results/observations.json) | 按任务和输入保存 `[旧输出,新输出]`。只在该任务实际候选池内，缺少的键才表示两版均通过规范化比较。共同通过不保证原始字节相同 |
| [live.json](results/live.json) | D 主种子的逐次调用，每项四组 `[输入编号,旧输出,新输出]`，含共同通过 |
| [cases.csv](results/cases.csv) 与 [witnesses.csv](results/witnesses.csv) | 前者给出各任务的分母、代表例状态、主范围改善数、其他改善数、回归和主范围残留数。后者逐条列主范围改善及全部回归 |
| [primary.csv](results/primary.csv) 与 [trials.csv](results/trials.csv) | 主种子与全部种子的选例顺序、方向和各指标首次命中的步数，0 表示四步内没有命中。`target/loss/both` 对应主范围改善、回归与两者兼有。`exact/strict` 限定代表例改善及其与回归的组合。`neighbor/strict_neighbor` 限定保护范围回归及其与代表例改善的组合。`residual` 为首次主范围新版本失败 |
| [curves.csv](results/curves.csv) 与 [summary.csv](results/summary.csv) | 预算 1 至 4，按项目及总计。`D_wins/D_losses` 按任务比较联合命中，`different` 指选择序列不同。汇总的原始列为种子 0，`avg_` 为 32 个种子的均值 |
| [scope.csv](results/scope.csv)、[residuals.csv](results/residuals.csv)、[local_hits.csv](results/local_hits.csv)、[sensitivity.csv](results/sensitivity.csv) | 区分既有手写例与生成例、主范围与代表例直接变体。`anchor_passed` 表示代表例由错变对。`local_no_comma_space` 在原轨迹上排除显式分隔符为逗号加空格的直接变体 |
| [tags.json](results/tags.json) 与 [tags.csv](results/tags.csv) | 60 项有主范围改善或回归的前后标签、SHA 和原见证输出。`tag_` 要求同输入同方向，`same_` 另要求规范化前后输出均一致 |
| [stable.json](results/stable.json)、[stable_cases.csv](results/stable_cases.csv)、[stable_trials.csv](results/stable_trials.csv) | 8 项原有联合机会的正式版本全池输出、保留证据数及重新搜索的轨迹。稀疏存储规则同 `observations.json`。计分仅纳入原输入同方向的变化 |
