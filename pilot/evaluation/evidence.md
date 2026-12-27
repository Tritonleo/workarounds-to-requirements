# 证据与评测边界

评估对象是对十二条中文摘要的需求恢复。每条只有一个历史帖子作为目标参考，合理的其他目标可能同样与动作相符。P03、P05、P09、P12 含假设或讨论中的路径。P12 的发帖者还明示使用了 AI 辅助写作。没有原发帖者验收，所有模型输出都是待检验的建议。

## 在查看模型回答前划分的精简对照

精简版 C 是第二次中文改写，保留顺序、对象和路径的假设语气。它并非真实日志，除了删除信息也改变了表述。B 组附加的是根据帖子写出的提示，有的几乎直接给出了目标。因此 B 只能评估“有人额外说了一句”的场景，不能当成自然操作中的隐藏线索。以下分组用于探索误差来源。

| 从 A 到 C 去掉的主要信息 | 题号 | 例子 |
|---|---|---|
| 可辨认的障碍、结果或代价 | P02、P06、P08、P09、P10、P11、P12 | 不再提到末列标题截断、切回后恢复、整数行报错、重复提示、尺寸调整失败、找不到工具、命令丢失和拖慢手动操作 |
| 主要保留操作中的目标相关线索 | P01、P03、P04、P05、P07 | 仍能看到独立链接例外、两个目录、外部旋转、路径转义、等宽字体与背景矩形 |

两组均由同一人依据原帖构造，第一组含全部三条故障恢复题。组间比较受案例难度和问题类别混杂。没有严格随机化，不能作因果推断。A 和 C 相同得分也不保证两个回答采取了相同建议。

## 额外核实的版本证据

这些信息在评分和误差解释阶段使用，从未传给被测模型。静态代码只说明该版本中存在某个路径，不能证明报告人的配置、症状或实际偏好。

### P03 · 跨目录归组

[VS Code 1.107.0 的文件树逻辑](https://github.com/microsoft/vscode/blob/1.107.0/src/vs/workbench/contrib/files/common/explorerModel.ts#L337-L359) 将当前目录的子项拆成目录和文件，只把子文件的名称传给嵌套算法。用户在 [#285391](https://github.com/microsoft/vscode/issues/285391) 希望保持构建布局又能把两个目录内的同名文件配对显示。移动文件、创建符号链接、改编译搜索路径是不同动作，不能替代这一显示需求。

### P04 · 旋转图片

[Excalidraw v0.18.0](https://github.com/excalidraw/excalidraw/releases/tag/v0.18.0) 在发帖前已有[变换手柄](https://github.com/excalidraw/excalidraw/blob/v0.18.0/packages/excalidraw/element/transformHandles.ts#L263-L319)和[带角度的图像测试](https://github.com/excalidraw/excalidraw/blob/v0.18.0/packages/excalidraw/tests/flip.test.tsx#L774-L808)。[用户诉求](https://github.com/excalidraw/excalidraw/issues/9970)包含直接旋转和固定角度快捷操作。不能从通用旋转逻辑推断某设备必有可见入口或特定角度按钮。

### P12 · 超时设置与自动命令何时发送

[VS Code 1.107.0](https://github.com/microsoft/vscode/releases/tag/1.107.0) 在发帖前已经发布。其[设置说明](https://github.com/microsoft/vscode/blob/1.107.0/src/vs/workbench/contrib/terminal/common/terminalConfiguration.ts#L597-L604) 将该值定义为判断 shell 集成是否可用前的等待时间。[工具终端创建器](https://github.com/microsoft/vscode/blob/1.107.0/src/vs/workbench/contrib/terminalContrib/chatAgentTools/browser/toolTerminalCreator.ts#L74-L100) 使用这项设置，[实际策略选择](https://github.com/microsoft/vscode/blob/1.107.0/src/vs/workbench/contrib/terminalContrib/chatAgentTools/browser/tools/runInTerminalTool.ts#L639-L661) 还取决于集成程度。
完整集成路径调用 [runCommand](https://github.com/microsoft/vscode/blob/1.107.0/src/vs/workbench/contrib/terminalContrib/chatAgentTools/browser/executeStrategy/richExecuteStrategy.ts#L72-L83)，其[实现](https://github.com/microsoft/vscode/blob/1.107.0/src/vs/workbench/contrib/terminal/browser/terminalInstance.ts#L925-L955) 等待输入就绪信号或超时。另一路径可直接调用 [sendText](https://github.com/microsoft/vscode/blob/1.107.0/src/vs/workbench/contrib/terminalContrib/chatAgentTools/browser/executeStrategy/basicExecuteStrategy.ts#L116-L128)。这些证据可以解释为什么要复核设置适用范围，无法证明该设置能满足“只影响自动命令”的全部要求。帖子提供的配置延迟是实现提案，评分关注的是用户目标。

### P02 与 P05 · 后续改动只能作事后核实

[PR #7168](https://github.com/OpenRefine/OpenRefine/pull/7168) 通过列宽和留白处理末列显示问题。[PR #6715](https://github.com/OpenRefine/OpenRefine/pull/6715) 引入对 URL 不同部分的转义支持。P05 的 2 分标准只要求恢复路径空格的关键处理，不能将 2 分等同于完整复现多种 URL 转义选项。

## 相关工作范围

仅核对题录和摘要，没有完成系统性文献查新。

- [RE 2019, Can a Conversation Paint a Picture?](https://doi.org/10.1109/RE.2019.00014) 研究产品论坛中的多种需求相关信息和自动分类。
- [ICSE 2020, When APIs are Intentionally Bypassed](https://doi.org/10.1145/3377811.3380433) 已将 API 变通做法与潜在请求联系，并观察开发者对由此产生的请求的反应。
- [CASCON 2025, Studying Workarounds in Form-Based Applications](https://doi.org/10.1109/CASCON66301.2025.00109) 通过用户研究考察表单约束与变通策略。
