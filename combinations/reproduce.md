# 复核条件组合实验

[结果](README.md) · [执行前方案及范围变动](design.md) · [逐链证据](cases.md) · [来源与许可](results/NOTICE.md)

## 用已保存的原始输出重算

在仓库根目录使用 Python 3.11 或更高版本，保留断言。只需标准库。请保留仓库中先前实验的代码和输入，多个对照直接复用它们。

```bash
cd combinations
python3 -B check.py
```

程序按 [SHA-256 清单](evidence.sha256)核对原始 JSON、策略及上轮依赖，运行 8 项测试，从历史通过位图重选代表链。再从参考输出重建输入与候选，校验四个快照、主策略单独执行的四个请求以及派生表。提交层应得到 13 条链，筛选 direct 后为 10 条，正式版本层应得到 8 条。该步骤不会联网或调用上游解析器。只想看单个配置时，在 [primary.csv](results/primary.csv) 过滤 direct=1 和 method=111，按 chain 和 steps 里的 id 联结 [inputs.csv](results/inputs.csv)。

## 从源码回放

另备一个空工作目录。此步骤会下载、构建和运行历史版本，建议使用无凭据的隔离环境。需要 Linux、Git、Bash、curl、sha256sum、CMake、Make、C 编译器以及下列工具。预留数 GB 的构建和缓存空间。历史 HTML 只按字符串比较。

| 工具 | 运行环境与用途 |
| --- | --- |
| Python 3.12.14 | 归档解包使用 tarfile 的 data 过滤器，另执行历史 markdown2 |
| CMake 3.31.6、GCC | cmark 0.30.2 参考渲染与 MD4C |
| Go 1.23.6 | Goldmark、gomarkdown。请让 go 在 PATH 中可用 |
| Java 21 | 运行 ECJ 3.37.0 与 Java 快照。脚本下载并核对编译器校验和 |
| Node 24.22.3、npm 11.19.1 | Marked、Showdown。两个锁文件分别固定 jsdom 19.0.0 与 9.12.0，禁用安装脚本 |

从仓库根目录开始执行。

```bash
cd combinations
work=$(mktemp -d)
bash rebuild.sh "$work"
```

[脚本](rebuild.sh)把分步实验串起，写入 `$work/out` 和其下的 `releases`，不会替换已提交结果。末尾比较两套 history、cases、summary、stages 和 stability 表，差异会打印出来，请核对后再引用。也可在同一终端对照各项目的原始输出。

```bash
for f in results/runs-*.json results/releases/runs-*.json; do
  cmp "$f" "$work/out/${f#results/}" || break
done
```

1. [builds.py](builds.py) 固定仓库、首尾提交、路径和标题排除规则。按第一父链提取核心实现。Go 构建禁用自动下载工具链，gomarkdown 的依赖从 Goldmark 本地历史提取。实验分批构建，起初 44 个 Goldmark 快照后曾在工作目录的 Go 配置增加 `-trimpath -gcflags=github.com/...=-l` 以节省构建时间。整批脚本沿用共同的 `-buildvcs=false -ldflags="-s -w"`，不依赖该本地配置。以渲染结果比较，不比较二进制文件。
2. [screen.py](screen.py) 和 [refilter.py](refilter.py) 先筛历史，独立于 [策略](strategy_combo.py)。初批 5,221 例含 73 个附加项目断言，因部分批次未返回，弃用该批。最终原四项目运行 569 条规范作者例和 4,579 条归档变体。后加三个项目只查作者例。未完成的批次重试作者例，只比较双方都有记录的部分。早期 Showdown 需要两代 jsdom，补齐依赖后重跑。Java、Showdown、markdown2 的单批超时为 20 秒，其余为 4 秒。
3. [历史汇总](results/history.csv) 中 short 是重试后获得作者记录的快照数，26 个中有 3 个 markdown2 快照本来就只查作者例。1 个 MD4C 快照未编成，18 个 MD4C 和 2 个 Marked 快照未得到可用输出。共有 22 项改动无法比较，计为缺失。硬件和运行时会改变超时情况，重跑时先检查缺失及代表链差异。
4. [replay.py](replay.py) 执行每条代表链的全部输入和独立见证，按 O、B、F0、F 顺序保存原始渲染，再仅带新方法选中的四条重跑 O 和 B。[releases.py](releases.py) 对六个有合适标签的项目重做版本筛查和回放，并用提交记录追溯来源。gomarkdown 没有符合规则的标签。运行 [evaluate.py](evaluate.py) 重算两套统计，切勿合并两套分母。

本次实际按阶段执行，另用已有构建重新回放全部入选链，两层的 runs 文件与存档逐字节相同。整批脚本做过语法检查，未另从空目录完整重建。仓库不分发上游构建物。

## 读原始记录和表格

- [fixtures.json](results/fixtures.json) 的数组下标从 0 开始，m 加编号表示规范例，旧版例按标签与行号标识。各项目 JSON 中 passed 的十六进制数第 i 位为 1 表示第 i 个输入符合规范化预期。author_only 记录重试成功的子集。history 里的 up 和 down 是改善和退步的下标。
- runs 文件以引入版本的短提交号为键，event 给出版本与输入下标，ref 为参考渲染，data 以输入全文为键，live 为两组各四个输出，selected 记录顺序。正式版本的 links 文件给出追溯到的提交列表。空列表表示没有定位到对应提交。
- [cases.csv](results/cases.csv) 中 direct 为主样本，interval 表示进一步合并重叠区间后的代表，target_F 表示目标在恢复版仍成立。requests 与 reference 报告每条链候选与参考查询的规模。inputs 中 text 为 JSON 编码，stage 0、1、2 依次表示目标或背景、一次编辑、两类编辑。来源可能重叠。match 按时间排列，1001 表示保护行为先对、后错、恢复前仍错、最后正确。same 还要求症状相符，exact 要求和指定见证文本相同。K10 表示 G1 配 K0 后保留。
- [stages.csv](results/stages.csv) 的三位编号依次是生成、截断、选择，0 表示旧规则，1 表示新规则。读取时保留前导零。[coverage.csv](results/coverage.csv) 显示各链的组合覆盖。[trials.csv](results/trials.csv) 记录每批的四步选择，hit 是主判据，two 只看前两版，possible 表示截断后存在有效反例。[summary.csv](results/summary.csv) 只报主种子。[stability.csv](results/stability.csv) 按整批命中数比较胜平负。
- [matched.csv](results/matched.csv) 等量抽样，[uniform.csv](results/uniform.csv) 均匀保留 24 条，[rescue.csv](results/rescue.csv) 逐个放回已知有效例。放回实验用了事后标签，只用来定位选择失败。各项重复共享修复链。
