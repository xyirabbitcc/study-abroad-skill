# 90% 到 75%，能说是数据泄漏吗？

先遮住后面的样稿。读完两句初稿，试着回答“如果下周来的是同一台风扇，这个模型还准吗？”再看自己在研究计划（RP）和简历（CV）里各写了什么。

**虚构博士项目《跨场次声学监测》**。组内初筛允许用 AI 起草、修改，须由申请人核实并在表单另栏披露。交英文研究构想一篇，正文最多 480 词，按空白分词，不计标题，无须参考文献。另交仅含代号的一页英文 CV。组内简介提到麦克风重新定位规程，未承诺设备、数据或经费。以下申请人、记录、题目、数字和面谈均为教学虚构。使用真实材料时先查[写作规则](writing.md)，不得把示例数字或项目条件带入申请。

## 1 · 还原证据

| 编号与记录 | 可以核实的事实 |
|---|---|
| E1 成绩单与实验作业 | 041 号 K，数据科学本科，预计 2027 年 6 月毕业。课程包括统计学习、信号处理。2025 年 11 月用含重复录音编号的样例测试表连接，增加重复键拦截。 |
| E2 课程项目清单，2026 年 2–5 月 | 40 台风扇，每台只来一次。低、高两档各录一次，每段录音切成 5 个互不重叠的片段。共 80 段录音、400 个片段。 |
| E3 划分文件和运行日志 | 原划分每段取前 4 片训练，第 5 片测试。新划分整台留出 8 台。两次均为 320 片训练、80 片测试，低高各半，分别答对 72、60 片。 |
| E4 代码记录与课程报告 | 队友写分类器。K 用 Python 查同源录音，重划数据，按原配置复跑并记录测试集变化。报告提出固定测试片段，尚未实施。 |
| E5 稿件回执 | 题名见 CV，署名依次为 M、K、P，2026 年 9 月投稿。无录用记录。 |

**抽查一条记录。** 原划分中，`F08-low-01` 的第 1–4 片在训练集，第 5 片在测试集。新划分中 F08 是留出的八台之一，两个档位的 10 片都在测试集。第一种划分没有重复片段，却让模型接触过每段测试录音。同一台风扇对应两档速度，单凭设备编号也猜不出标签。

## 2 · 导师第一轮会卡在哪里

> **RP** · I proved that data leakage inflated accuracy by 15%. With guaranteed access to the lab, I will be the first to eliminate leakage in acoustic monitoring.
>
> **CV** · Led classifier development on 400 independent recordings, achieving 90% accuracy. First-author paper forthcoming.

**模拟决定。** 初稿暂缓约谈。最值得面谈的是 K 发现旧测试回答不了部署问题，初稿恰好把这个判断删了。

| 读到哪里 | 导师会追问什么 | 直接修复 |
|---|---|---|
| 单读 RP | 多答对的 12 片都能归因于泄漏吗？ | 两次测试共有 16 片，即留出的 8 台风扇每档的第 5 片。若有逐片预测，可以配对比较这 16 片。仅凭两次总分，无法解释 15 个百分点的差距。 |
| 单读 CV | 你能现场解释哪段代码？ | 把查同源、重划分、复跑写在前面，归还队友的模型贡献。把 400 的单位改为片段，按回执恢复二作和投稿状态。 |
| 合读两份 | 旧数据没有第二次录音，怎么证明你能做新研究？ | 已有能力是检查数据划分。跨日采集、文献定位和设备申请写进计划。没有检索依据就删掉首创宣称。 |

**可以被推翻的预测。** B 和 C 都只标注第一天的两个片段，每档各一片。用目标机片段（B）应比用同型号配对机片段（C）更能准确判断目标机第二天的转速。若 B−C 的区间上界低于零，结果就与预测相悖。若区间同时覆盖零和足以回本的增益，是否值得选 B 仍不确定。两种方案都做了校准，要判断校准本身是否有益，还需加一组仅用背景数据训练的模型。

## 3 · 英文研究构想

正文 464 词。下面六段是一次完整的初筛交付。项目要求完整文献综述时，另行核查最相近的工作并补足引文。

### Does calibrating on the target fan beat calibrating on a matched fan?

With two labelled clips, one per speed, should a team sample the target fan or another unit of the same model? I want to compare these choices for predicting low versus high speed on the target fan at a later visit. Field costs may differ.

In a course project, I tested a teammate’s classifier on recordings from 40 fans. It classified 72 of 80 clips correctly when training and test clips shared recordings, and 60 of 80 when I held out eight fans. The training pool changed, and 16 test clips appeared in both runs. Neither run tested a return visit to the same fan.

I would use your group’s microphone repositioning protocol to reset the setup between visits. I will pair fans by model, randomly designate one target per pair and record both fans at the same marked position. On each of two days I will record each fan once per speed in random order, log background noise and extract five disjoint clips of equal length per recording. The first four clips per speed from the target’s second visit form the common test set for all three conditions. Each condition uses clip five from its designated recordings for calibration.

For each pair and condition I will train a separate logistic regression model on a fixed background collection plus one extra clip per speed. In A, the extra clips come from the same recordings as the test clips. In B, they come from the target’s first visit. In C, they come from its partner’s first visit. Only B and C are available at installation. Background, development and study fans will be disjoint. I will select features and regularization on development fans, then fit each scaling transform on its training data alone.

My primary contrast is B minus C in accuracy, averaged equally over pairs. I predict a positive difference. If only A beats C, I would investigate cues shared within a recording. In the main study, I will report each pair’s difference and bootstrap independent two-day batches with all their pairs, holding the background collection fixed. An interval spanning both losses and useful gains would leave the decision open.

In the first term I will seek access to equipment and separate background and development data, review prior work on calibration across sessions and test the split code on synthetic records. If the main contrast is already established, I will focus on how changing microphone placement affects it. With approval, I will pilot four pairs to estimate recording time and variation. Before testing fresh pairs, I will calculate the accuracy gain needed to cover B’s extra field costs given expected usage and cost per error. If access falls through, I can build a synthetic test suite for detecting shared recordings, leaving the calibration question unanswered.

## 4 · 一页英文 CV 骨架

按初筛目标把课程项目置于一般作业之前。保留原始分母和作者顺序。页面取决于最终字体与边距，导出后检查换页。

**Applicant K** · Candidate 041

Research interests · Acoustic sensing and evaluation across recording sessions

**Education**

BSc in Data Science · Expected June 2027

Selected coursework · Statistical Learning, Signal Processing

**Research experience**

Fan speed recognition · Course project · February–May 2026

- Wrote a Python check linking 400 audio clips to 80 recordings from 40 fans. Found that all 80 test clips in the original split shared a recording with training clips.
- Built a second split holding out eight entire fans and reran a teammate’s classifier. It scored 72/80 (90%) with shared recordings and 60/80 (75%) on the held-out fans.
- Documented the change in test composition in the project report and proposed scoring alternative training sets on identical clips.

**Selected technical work**

Data validation · Laboratory assignment · November 2025

- Tested a metadata join using a fixture with a duplicated recording ID. Added a check that stops the join if the recording table contains duplicate keys.

**Manuscript**

Contributor M, **Applicant K**, Contributor P. *Evaluating Fan Speed Recognition Across Recording Splits*. Submitted September 2026.

## 5 · 把研究计划摊在桌上检查

先画一对同型号的风扇。两台轮流放在同一标记处，每天随机安排录制顺序，每台每档录一次，每段切成 5 个等长、互不重叠的片段。每个条件都用同一批背景训练数据，加低、高档各 1 片，单独训练。测试固定为目标机第二天每档的第 1–4 片。另设开发设备选择模型设置。背景、开发、研究三组设备互斥。

| 条件 | 额外训练片段 | 能回答什么 |
|---|---|---|
| A | 目标机，第二天，每档第 5 片 | 共享录音、当天环境和话筒摆位时表现如何？仅作诊断，安装时拿不到未来数据。 |
| B | 目标机，第一天，每档第 5 片 | 给这台风扇提前校准的表现如何？ |
| C | 配对机，第一天，每档第 5 片 | 同样的标注预算花在另一台同型号设备上，表现如何？ |

**手算一次主比较。** 假设第 1 对 B 答对 7/8、C 答对 5/8，差 +25 个百分点。第 2 对为 5/8 对 6/8，差 −12.5 个百分点。两对等权平均为 +6.25 个百分点。此处只演示算法，两对不足以作可靠推断。

**多少增益能回本？** B、C 的标注预算相同。假设部署时，B 比 C 每台多花 20 元现场采集费。每台未来判断 100 次，低、高档各半，每错一次损失 4 元。B 要比 C 少错 20 ÷ 4 = 5 次才回本，所需准确率增益为 20 ÷ (100 × 4) = 0.05，即 5 个百分点。若实际档位比例不同，要按实际比例重算预期收益。演算均值超过门槛，仍不足以断言能够回本。所有演算数字均不得写成 CV 结果。

**哪些观测应一起重采样？** 若多对风扇共用同一批次的两天采集环境，要把结果推广到新批次，就按独立批次有放回抽样，每次保留该批所有配对，重新计算各对等权的平均差。背景训练集保持固定。若每对单独构成一个独立批次，就按对重采样。只有一个批次时，结论限于该批次。

| 回查 | RP | CV | 面试必须守住的界线 |
|---|---|---|---|
| E1 训练基础 | 第 6 段拟做合成测试 | 教育和实验作业 | 连接表检查已有，跨日测试套件待做 |
| E2–E3 结果 | 第 2 段两批 80 片 | 项目前两条 | 80 片来自 80 段或 16 段录音，独立信息量不同 |
| E4 个人贡献 | 第 2 段复跑，第 3–4 段提出新设计 | 项目三条 | 能现场演示查重逻辑，尚无跨日结果 |
| E5 作者状态 | 不依赖论文是否录用 | 稿件栏 | 只有投稿回执 |
| 组内规程 | 第 3、6 段写用途和条件 | 不列为已有资源 | 面谈邀请也不能证明设备获批 |

## 6 · 追问到第二层

**导师**　既然看到了同一录音，为什么还不能把 15 个百分点算在泄漏头上？

**K**　旧测试覆盖 40 台，后来只测 8 台，训练数据也换了。共有的 16 片可以用逐片预测配对比较，但两次都没测第二天的表现。要判断提前校准目标机是否优于校准配对机，我会让 B 和 C 在完全相同的第二天片段上答题。

**导师追问**　如果只有 A 优于 C 呢？

**K**　这还不能证明 B 优于 C。我会看 B−C 的区间能否排除足以回本的增益。A 同时共享录音、当天环境和话筒摆位。若时间允许，我会让目标机在同一天、同一位置每档重新录一次，各取一片加入背景训练集，保持测试不变。与 A 比较，有助于判断共享同一段录音的影响。

**导师追问**　同样标两片，为什么 B 还要多花钱？

**K**　多花的钱是假设的现场采集费。若 B 比 C 每台多花 20 元，未来 100 次判断中每错一次损失 4 元，B 就要比 C 少错 5 次才回本。我会先核实费用、使用次数和两档比例，再定门槛。

**导师**　今天能现场演示什么？如果我把 F08 的文件都改名呢？

**K**　我可以把片段表连接到原始录音清单，然后按划分求录音编号交集。原划分有 80 个共有录音编号，按设备留出后是 0 个。我还会检查设备编号交集，分别是 40 和 0。改名后要靠清单追溯。若原始对应关系已丢失，就把记录列为来源待核，不能把空交集当成验证通过。

**导师追问**　第一学期最多可能排到四对，是否足够？

**K**　够试录和记录耗时。规划主研究时，还要看目标精度、配对差值的波动、能安排多少个独立采集批次和设备供给。我会先写明什么情况下值得继续采集。

## 7 · 面谈后实际怎么改

面谈只给了一个可能的上限。K 保留前四段，用下文替换最后两段。修订版正文 442 词。三对完整数据是本例提出的流程门槛，不能当作统计充分性标准。CV 不变，设备预约仍待确认。

My proposed measure is accuracy under B minus accuracy under C for each pair. I predict an advantage for B. If only A beats C, I would investigate cues shared within a recording. I will show every available difference alongside recording time, discarded clips and reasons for exclusion. I will treat these observations as a feasibility check.

In the first term I will review related cross-session studies, seek access to equipment and independent background and development data, and test the split code on synthetic records. With approval I will pilot up to four pairs. I will proceed to planning a larger study only if I can obtain usable clips at both speeds on both days for at least three pairs within the allotted time. Otherwise I will revise the recording schedule and document what failed. If access falls through, I can still test the auditing code, leaving the calibration question unanswered.

**换成自己的材料。** 用一条能追到原文件的记录替换 F08，把“保持不动的测试对象”和“唯一想改变的条件”各写一行。再让同伴抽查 CV 中最强的动词。若当场只能展示数据准备，就写清它改变了哪项研究判断。面谈后把资源条件的变化同步到方法、承诺和时间表。

[RP 精修](rp-polish.md) · [学术 CV](academic-cv.md) · [双稿复核](rp-cv-check.md) · [博导复审](supervisor-review.md)

[English guide](en/paired-case.md) · [技能目录](../SKILL.md#中文)
