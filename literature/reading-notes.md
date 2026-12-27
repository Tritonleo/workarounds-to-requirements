# Paper 2B · 逐篇文献笔记

每篇给出研究对象、可以支持的结论和对选题的限制。全文选读指查阅了论文中的有关章节，含会议稿、作者稿和预印本。摘要证据仅支持页面明确说明的内容。末段的实验启示是本调研的判断。文献年份优先使用卷期年份，arXiv 条目按所读版本标记。

## 变通与系统改进

### W01 · [Automated detection of workarounds for software improvement](https://doi.org/10.1016/j.cola.2026.101430)

MohammadAmin Zaheri, Oussama Ben Sghaier, Michalis Famelis, Eugene Syriani  ·  Journal of Computer Languages  ·  2027

**全文选读**　§3.3、§4.6 Listing 7、§5.1、§5.3.3–5、§6，稿页 12–13、19、22–24、31–37　[开放版本](https://michalis.famelis.info/wp-content/uploads/2026/12/cola26-paper-workaround-detection-1.pdf)

从表单交互特征和录入值识别异常，用 LLM 解释变通并生成特性请求或故障工单。按原任务的努力和成功排序，6 名开发者盲评 8 个模型在两类表单上的建议。

**对本研究的启示**　直接重叠。建议评分没有测量改动后的用户任务收益。用其工单生成环节做强对照，另测选错改动的概率。

### W02 · [Workarounds in Software Forms: A User Study](https://doi.org/10.1109/cascon66301.2025.00073)

MohammadAmin Zaheri, Michalis Famelis, Eugene Syriani  ·  CASCON  ·  2025

**全文选读**　预印本 §3–4，图 2，尤其 §4.1　[开放版本](https://arxiv.org/abs/2503.17624)

15 位完成者处理预设数据和表单约束的不匹配。一条任务记录可对应多个变通类型。

**对本研究的启示**　可以复用表单和输入，需单独构建验收条件。对应长文 439–447 页，同组两页短文不另算证据。

### W03 · [When APIs are intentionally bypassed: an exploratory study of API workarounds](https://doi.org/10.1145/3377811.3380433)

Maxime Lamothe, Weiyi Shang  ·  ICSE  ·  2020

**全文选读**　摘要和引言、§4、§5.1.3、§5.2　[开放版本](https://users.encs.concordia.ca/~shang/pubs/mlamothe_icse_2020.pdf)

从 Stack Overflow 归纳三种 API 变通实现模式，到开源代码查找实例，提交或跟踪 12 个特性请求并考察开发者回应。

**对本研究的启示**　已经把绕行变成产品反馈。区分开发者认可、修复是否有效、是否满足特定用户。

### W04 · [From Automatic Workaround Detection to Process Improvement: A Case Study](https://doi.org/10.1007/978-3-031-41623-1_22)

Nesi Outmazgin, Wouter van der Waal, Iris Beerepoot, Irit Hadar, Inge van de Weerd, Pnina Soffer  ·  BPM Forum  ·  2023

**摘要**　OpenAIRE 摘要

以 SWORD 的 22 种模式检测候选，用动机模型解释障碍，提出获组织接受的流程改进。

**对本研究的启示**　识别障碍和给出改进都已有先例。重点比较同一软件任务上的互斥解释和不同修复。

### W05 · [Putting the SWORD to the Test: Finding Workarounds with Process Mining](https://doi.org/10.1007/s12599-023-00846-3)

Wouter van der Waal, Inge van de Weerd, Iris Beerepoot, Xixi Lu, Teus Kappen, Saskia Haitjema, Hajo A. Reijers  ·  Business & Information Systems Engineering  ·  2025

**摘要**　摘要，在线 2024，卷期 2025

SWORD 在两个医院科室半自动分析事件轨迹，识别 11 种独特变通类型。

**对本研究的启示**　可借鉴候选筛选。检测得分与需求正确率要分开。

### W06 · [Digital Desire Paths: Exploring the Role of Computer Workarounds in Emergent Information Systems Design](https://doi.org/10.1080/0960085x.2024.2313537)

Manuel Wiesche, Nina Böhm, Michael Schermann  ·  European Journal of Information Systems  ·  2024

**全文选读**　§3–5，尤其 §5.1、§5.3　[开放版本](https://eldorado.tu-dortmund.de/bitstreams/d4dca756-7d3a-407b-a272-439b6a1fd396/download)

以两个组织中的六个变通案例说明用户绕行如何影响设计，考察多方目标之间的折中。

**对本研究的启示**　观察绕行来改善产品已有概念基础，应检查任务结果之外的约束。

### W07 · [Business Process Workarounds: What Can and Cannot Be Detected by Process Mining](https://doi.org/10.1007/978-3-642-38484-4_5)

Nesi Outmazgin, Pnina Soffer  ·  Enterprise, Business-Process and Information Systems Modeling  ·  2013

**摘要**　OpenAIRE 摘要

从实务中的类型出发，四类能在五个真实流程中研究，另两类未在日志体现。

**对本研究的启示**　证据有可观察边界。对缺失的外部操作应允许不判断。

### W08 · [Workarounds as a Cause of Mismatches in Business Processes—Insights from a Multiple Case Study](https://doi.org/10.1007/s12599-025-00943-5)

Christian Bartelheimer, Bernd Löhr, Malte Reineke, Agnes Aßbrock, Daniel Beverungen  ·  Business & Information Systems Engineering  ·  2025

**全文选读**　§4–5，表 2、图 2　[开放版本](https://www.econstor.eu/bitstream/10419/330721/1/12599_2025_Article_943.pdf)

四个组织的 13 个案例，区分虚像、可透视和线下三类日志与真实行为关系。

**对本研究的启示**　为输入不充分和虚构经过分别标注。不能把推断的结果当成事实。

### W09 · [Theory of Workarounds](https://doi.org/10.17705/1cais.03455)

Steven Alter  ·  Communications of the Association for Information Systems  ·  2014

**摘要**　摘要

从障碍、动机和执行条件解释变通成因，讨论变通引起系统改变的可能性。

**对本研究的启示**　重复、低效、异常本身都不足以定义变通。

### W10 · [User-Centered Mapping of Nurses’ Workarounds to Design Principles for Interactive Systems in Home Wound Care](https://doi.org/10.1109/ichi.2017.22)

Dawood Al-Masslawi, Shannon Handfield, Sidney S. Fels, Rodger Lea, Leanne M. Currie  ·  ICHI  ·  2017

**摘要**　摘要

跟访居家伤口护理人员 120 小时，结合调查将变通情境映射为交互设计原则。

**对本研究的启示**　变通到设计原则的映射已有经验工作。可借鉴访谈和独立验证。

### W11 · [Automatic Workarounds: Exploiting the Intrinsic Redundancy of Web Applications](https://doi.org/10.1145/2755970)

Antonio Carzaniga, Alessandra Gorla, Nicolò Perino, Mauro Pezzè  ·  ACM Transactions on Software Engineering and Methodology  ·  2015

**摘要**　摘要

从软件内在冗余找预期效果等价的替代操作，以绕过故障。

**对本研究的启示**　方向相反但很有用。替代流程也许无需添加功能，需把现有等价路径作为对照。

### W12 · [Leveraging Workarounds for a Problem-Focused Improvement of Business Processes](https://doi.org/10.1007/s12599-026-00985-3)

Nesi Outmazgin, Pnina Soffer, Irit Hadar  ·  Business & Information Systems Engineering  ·  2026

**摘要**　Crossref 摘要，卷 68 第 4 期

WDIC 把反复出现的绕行、目标和流程错配、根因解释与改进方向连起来，在三个组织中开发并用第四个案例示范。

**对本研究的启示**　连“根因到改进方向”的决策框架也已有先例。把比较单位收窄到可切换的具体功能和独立验收条件。

## 行为、目标与需求

### G01 · [Recovering software requirements from system-user interaction traces](https://doi.org/10.1145/568760.568837)

Mohammad El‐Ramly, Eleni Stroulia, Paul G. Sorenson  ·  SEKE  ·  2002

**摘要**　摘要

从旧系统运行期界面轨迹发现重复交互模式，恢复已有功能需求。

**对本研究的启示**　从交互恢复需求已有很长历史。要区分已有任务与尚未满足的约束。

### G02 · [Mining Users' Intents from Logs](https://doi.org/10.4018/ijismd.2015040102)

Ghazaleh Khodabandelou, Charlotte Hug, Camille Salinesi  ·  International Journal of Information System Modeling and Design  ·  2015

**摘要**　摘要

Map Miner Method 先估计策略，再由活动日志归纳多层意图并构建意图过程模型。

**对本研究的启示**　恢复意图已有成熟研究。找到目标后仍要证明现有软件为何不够。

### G03 · [Mining Context-Aware User Requirements from Crowd Contributed Mobile Data](https://doi.org/10.1145/2875913.2875933)

Wenjie Liang, Wenyi Qian, Yijian Wu, Xin Peng, Wenyun Zhao  ·  Internetware  ·  2015

**摘要**　摘要

从用户贡献的移动行为记录挖掘上下文模式，推断新兴需求或需求变化并推荐方案。

**对本研究的启示**　直接限制“首次从行为发现新需求”的表述。可转向验证具体能力是否足以满足约束。

### G04 · [FAME: Supporting Continuous Requirements Elicitation by Combining User Feedback and Monitoring](https://doi.org/10.1109/re.2018.00030)

Marc Oriol, Melanie Stade, Farnaz Fotrousi, Sergi Nadal, Jovan Varga, Norbert Seyff, Alberto Abello, Xavier Franch, Jordi Marco, Oleg Schmidt  ·  IEEE RE  ·  2018

**全文选读**　图 1、应用验证与结论　[开放版本](https://upcommons.upc.edu/bitstream/2117/173621/1/paperRE18_CR_Final_printed.pdf)

FAME 将反馈和使用监测结合，在一家企业的 Web 应用中用于持续获取需求。

**对本研究的启示**　多源上下文是已有思路。需证明状态证据确实能排除某种错误解释。

### G05 · [Can a Conversation Paint a Picture? Mining Requirements In Software Forums](https://doi.org/10.1109/re.2019.00014)

James Tizard, Hechen Wang, Lydia Yohannes, Kelly Blincoe  ·  IEEE RE  ·  2019

**摘要**　摘要

两处产品论坛的 18 类维护和演化信息，包含问题、上下文及其他用户提出的变通方案。

**对本研究的启示**　适合作为公开数据入口。分离发帖人已尝试动作、假设、回复和后续补丁，避免答案泄漏。

### G06 · [Continuous Usability Requirements Evaluation based on Runtime User Behavior Mining](https://doi.org/10.1109/qrs57517.2022.00107)

Tong Li, Tianai Zhang  ·  QRS  ·  2022

**摘要**　摘要

将高层可用性需求细化为可观察行为，在运行期评估需求满足程度，并挖掘行为模式。

**对本研究的启示**　借鉴可测量的验收指标准备过程。这里还需识别哪些约束在证据里没有出现。

### G07 · [Discovering executable routine specifications from user interaction logs](https://arxiv.org/abs/2106.13446)

Volodymyr Leno, Adriano Augusto, Marlon Dumas, Marcello La Rosa, Fabrizio Maria Maggi, Artem Polyvyanyy  ·  arXiv  ·  2021

**全文选读**　摘要、§3

从 UI 日志提取高频流程，判断可自动化程度，生成可执行规格并去除语义等价的冗余流程。

**对本研究的启示**　缩短流程可能只需自动化。用录制宏或等价路径测试“减少点击”能否识别功能缺口。

### G08 · [Data-Driven Requirements Elicitation: A Systematic Literature Review](https://doi.org/10.1007/s42979-020-00416-4)

Sachiko Lim, Aron Henriksson, Jelena Zdravković  ·  SN Computer Science  ·  2021

**摘要**　摘要

系统综述从六个数据库及引文补查选入 68 篇，指出当时较多工作使用在线评论等人工来源，流程和机器数据有待研究。

**对本研究的启示**　用于交代历史背景。该综述不能证明近几年仍有同样空白。

## 反事实、仿真与目标分析

### C01 · [Interactive goal model analysis for early requirements engineering](https://doi.org/10.1007/s00766-014-0209-8)

Jennifer Horkoff, Eric Yu  ·  Requirements Engineering  ·  2016

**摘要**　OpenAIRE 摘要，在线 2014，卷期 2016

在 i* 目标模型中交互分析假设变化和目标是否可达，比较需求选择。

**对本研究的启示**　What-if 和目标可满足性分析并非空白。这里目标本身部分未知，需独立验收。

### C02 · [Combination of Process Mining and Simulation Techniques for Business Process Redesign: A Methodological Approach](https://doi.org/10.1007/978-3-642-40919-6_2)

Santiago Aguirre, Carlos Parra, Jorge Alvarado  ·  Data-Driven Process Discovery and Analysis  ·  2013

**摘要**　OpenAIRE 摘要

将流程挖掘与仿真结合，在实施前比较流程再设计选项。

**对本研究的启示**　比较备选设计本身已有方法基础。需要在软件版本和具体任务约束上做可执行比较。

### C03 · [Case Level Counterfactual Reasoning in Process Mining](https://doi.org/10.1007/978-3-030-79108-7_7)

Mahnaz Sadat Qafari, Wil M. P. van der Aalst  ·  Intelligent Information Systems  ·  2021

**全文选读**　§3.1–3.2、§4　[开放版本](https://arxiv.org/abs/2102.13490)

借助结构方程模型，对事件日志中的具体案例推演干预及结果，提供 ProM 实现。

**对本研究的启示**　直接的反事实先例。若没有因果结构和识别假设，不要把版本对照称为个体因果推断。

### C04 · [DiCE4EL: Interpreting Process Predictions using a Milestone-Aware Counterfactual Approach](https://doi.org/10.1109/icpm53251.2021.9576881)

Chihcheng Hsieh, Catarina Moreira, Chun Ouyang  ·  ICPM  ·  2021

**全文选读**　§IV–V　[开放版本](https://arxiv.org/abs/2107.08697)

DiCE4EL 引入里程碑和领域知识，为事件序列预测寻找能改变模型输出的近邻。

**对本研究的启示**　可借鉴候选生成。改变预测的轨迹未必能在软件中实现。

### C05 · [Counterfactual Explanations for Predictive Business Process Monitoring](https://doi.org/10.1007/978-3-030-95947-0_28)

Tsung-Hao Huang, Andreas Metzger, Klaus Pohl  ·  Information Systems，LNBIP  ·  2022

**全文选读**　§4.3、§5–7　[开放版本](https://arxiv.org/abs/2202.12018)

LORELEY 用控制流约束生成较现实的反事实解释，评价对过程预测模型的保真度。

**对本研究的启示**　高保真地解释模型与满足用户目标是不同效标，不能直接比较分数。

### C06 · [Generating Counterfactual Explanations Under Temporal Constraints](https://doi.org/10.1609/aaai.v39i15.33715)

Andrei Buliga, Chiara Di Francescomarino, Chiara Ghidini, Marco Montali, Massimiliano Ronzani  ·  AAAI  ·  2025

**全文选读**　§3–4　[开放版本](https://arxiv.org/abs/2503.01792)

将时序逻辑背景知识纳入反事实搜索，使生成的序列满足给定的时序条件。

**对本研究的启示**　“给反事实加约束”已经存在。应检验数据内容、副作用、现有版本和用户约束。

### C07 · [ProCause: Generating Counterfactual Outcomes to Evaluate Prescriptive Process Monitoring Methods](https://doi.org/10.1109/icpm66919.2025.11220278)

Jakob De Moor, Hans Weytjens, Johannes De Smedt  ·  ICPM  ·  2025

**全文选读**　§III–V、§VII　[开放版本](https://arxiv.org/abs/2509.00797)

ProCause 使用生成模型估计不同干预下的结果，用带已知真值的模拟器和真实数据评价。

**对本研究的启示**　干预效果评测也有先例。可采用已知能力开关的受控任务，单列真实用户偏好实验。

### C08 · [A Survey on Goal Recognition as Planning](https://doi.org/10.24963/ijcai.2021/616)

Felipe Meneguzzi, Ramon Fraga Pereira  ·  IJCAI  ·  2021

**全文选读**　§2–3、§5.2　[开放版本](https://www.ijcai.org/proceedings/2021/0616.pdf)

基于规划的目标识别在给定环境动态和观察序列下区分候选目标，涵盖基于规划成本的比较。

**对本研究的启示**　“提出多个假设再比较路径成本”本身很难构成新贡献。关键在于比较软件能力和多种任务约束。

## 意图、澄清与功能验证

### X01 · [GUIDE: A Benchmark for Understanding and Assisting Users in Open-Ended GUI Tasks](https://doi.org/10.1109/cvpr54509.2026.01216)

Saelyne Yang, Jaesang Yu, Yi-Hao Peng, Kevin Qinghong Lin, Jae Won Cho, Yale Song, Juho Kim  ·  CVPR  ·  2026

**全文选读**　§3.2、§4　[开放版本](https://arxiv.org/abs/2603.25864)

GUIDE 从屏幕录像与出声思考材料研究行为状态、意图和帮助预测，覆盖 10 款软件。

**对本研究的启示**　基本意图识别有直接对照。提供帮助和证明需要软件改动之间仍有判断步骤。

### X02 · [Act2Intention: A Benchmark For Developing Active Mobile Agents Through Inferring User Intention from GUI Actions](https://doi.org/10.1145/3831658)

Xiaokai Yan, Jingtao Ding, Yong Li, Zhiwen Yu  ·  Proceedings of the ACM on Interactive, Mobile, Wearable and Ubiquitous Technologies  ·  2026

**全文选读**　§3–4，尤其 §4.2　[开放版本](https://arxiv.org/abs/2608.14132)

Act2Intention 研究移动端意图理解、预测和执行，包含生成与验证的轨迹。

**对本研究的启示**　可借鉴拆分任务。不能把所有生成轨迹当成自发的操作日志。

### X03 · [Help, It Looks Confusing: GUI Task Automation Through Demonstration and Follow-up Questions](https://doi.org/10.1145/3025171.3025176)

Thanapong Intharah, Daniyar Turmukhambetov, Gabriel J. Brostow  ·  IUI  ·  2017

**全文选读**　摘要与追问机制　[开放版本](https://arxiv.org/abs/1611.03906)

HILC 用 GUI 演示和后续提问学习可重放脚本。

**对本研究的启示**　演示后追问已有先例。要测问题能否改变新功能、故障或已有能力的判断。

### X04 · [ReqElicitGym: An Evaluation Environment for Interview Competence in Conversational Requirements Elicitation](https://arxiv.org/abs/2602.18306)

Dongming Jin, Zhi Jin, Zheng Fang, Linyu Li, XiaoTian Yang, Yuanpeng He, Xiaohong Chen  ·  arXiv  ·  2026

**全文选读**　摘要与评估环境

ReqElicitGym 提供 101 个网站需求场景、交互式模拟用户和评估器，用于考察访谈能力及隐含需求获取。

**对本研究的启示**　不能将“追问挖掘隐含需求”单列为首创。真实用户验证与模拟回答要分开。

### X05 · [Automated Functional Testing for Malleable Mobile Application Driven from User Intent](https://arxiv.org/abs/2604.02079)

Yuying Wang, Kaifeng Huang, Hao Deng, Zhiyuan Sun, Jinxuan Zhou, Shengjie Zhao  ·  arXiv  ·  2026

**全文选读**　§3.1、§3.4–3.5、§4

ALADDIN 从已表达的个人需求出发，在移动应用中检查功能存在性和正确性，含正确及错误实现。

**对本研究的启示**　功能存在性及执行测试也有先例。这里从行为开始，在多个冲突假设中选择或拒答，用独立标准验收。
