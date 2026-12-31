# Study Abroad Skill · 博士申请与留学文书助手

**团队访谈了 30 人。CV 上写了 “Led 30 interviews”，导师问你亲自主持了哪几场。你准备怎么答？**

Study Abroad 是给 **Codex 和 Claude Code** 用的中英双语 Agent Skill。它模拟博导分别阅读研究计划（RP）和学术简历（CV），把每个研究目标对回你做过的事，标出证据缺口，再出三道面试追问。

**[做 3 道自测题](https://xyirabbitcc.github.io/study-abroad-skill/quiz/)** · [复制 RP + CV 联审提示词](https://xyirabbitcc.github.io/study-abroad-skill/#pi) · [本地查错](https://xyirabbitcc.github.io/study-abroad-skill/#check) · [English](README.en.md)

自测无需注册、安装或上传任何文书。准备硕士申请、博士申请或交流项目，也可以从[选校与套磁](https://xyirabbitcc.github.io/study-abroad-skill/#shortlist)、[个人陈述 SOP / PS](https://xyirabbitcc.github.io/study-abroad-skill/#sop)、[奖学金](https://xyirabbitcc.github.io/study-abroad-skill/#funding)或[模拟面试](https://xyirabbitcc.github.io/study-abroad-skill/#interview)开始。

**PhD application & graduate admissions** · Match each aim in your research proposal to evidence in your academic CV. Practice the questions a potential supervisor might ask.

[Try the supervisor quiz](https://xyirabbitcc.github.io/study-abroad-skill/quiz/en/) · [14 bilingual prompts](examples/prompts.md) · [SKILL.md](skills/study-abroad/SKILL.md) · [MIT](LICENSE)

## 一句话管理多个申请

> 用 $study-abroad 帮我推进这几所学校。你来读我给的通知和材料，按奖学金、推荐信、主申请分别倒排。先改最急项目的 RP 和 CV，检查其他学校的名字有没有残留。留一份我明天能接着用的简报和日历，不发信、不提交。

助手整理输入、核实规则并修改获准处理的文书。新的本地工具把项目档案、倒排、批量检查和回执跟进串在一起。下面的演示只用虚构数据，无需填写任何表格。在仓库根目录运行，目标文件夹须为空或尚不存在。

```bash
python3 -B skills/study-abroad/scripts/flow.py ../study-demo --demo --tz Asia/Shanghai
```

打开 `../study-demo/brief.md`。奖学金比主申请早，RP 里残留了旧校名，SOP 还没写。试着删掉 `files/research.txt` 里的 *Old College*，在 `files/statement.txt` 写一小段话，然后运行下面这条命令。

```bash
python3 -B skills/study-abroad/scripts/flow.py ../study-demo
```

简报会告诉你哪些问题已经解决。`deadlines.ics` 可自行导入私人日历。导出不会开启后台监控。脚本不联网、不代发、不提交。用自己的资料时，直接让助手按[自动执行指南](skills/study-abroad/references/automation.md)建档。

## 找一个最像你的难题

[先看题面，答完再展开参考答案](examples/practice.md) · 认领个人贡献、倒计时 20 分钟补件、同日到账与扣款

每个案例都能直接在 GitHub 阅读。先看原始记录，写下你的判断，再对照成稿。案例中的申请人、项目和数据均为虚构。

| 你卡在哪一步 | 打开案例 | 可以带走什么 |
|---|---|---|
| 博士申请，RP 和 CV 经不起追问 | [准确率从 90% 掉到 75%，能说是数据泄漏吗？](skills/study-abroad/references/paired-case.md) | 一份 464 词英文研究构想、CV 选材、两轮追问，以及设备只够做四组时的 442 词修订版 |
| 没有论文，想跨专业读硕士 | [从新闻学到公共项目评估](skills/study-abroad/references/masters-case.md) | 用 120 条报名记录写两条 CV 和 287 词 SOP，另用校报经历写 69 词短答，再处理推荐信未到和录取选择 |
| 想找导师，怕写成群发信 | [导师回了 “Happy to talk”，下一步改什么？](skills/study-abroad/references/outreach-case.md) | 三种招生路径、英文初信、一页构想、面谈实录示例和会后修改 |
| 奖学金看起来够，学费却要先交 | [少花 500 美元，为什么还差 2,400？](skills/study-abroad/references/offer-lab.md) | [可改的收支表](skills/study-abroad/assets/offer-events.csv)、补贴延迟试算和分期请求信 |

**正在写自己的材料？** 复制[RP 和 CV 联审工作表](skills/study-abroad/assets/研究计划与简历工作表.md)，先填一项经历。后半部分有一个理论方向的例子，申请人用一个反例，改掉了简历里过强的结论。

> 用 $study-abroad 陪我练习。先只给我博士案例的 E1–E5 和两句原稿，别给答案。我改完一句 CV 后，请像导师一样一次追问一个问题。最后再给我看参考稿，指出哪一处证据最影响判断。

[![虚构 CV 示例。将主持 30 场访谈改为招募 6 名参与者并查档核对日期。](assets/review.svg)](https://xyirabbitcc.github.io/study-abroad-skill/quiz/)

## 先试一次博导联审

假设 CV 写着 *Led 30 interviews*，实际访谈由另外两人完成。申请人亲自招募了 6 人，查过地方报纸，核对了有冲突的日期。这份经历能支持什么样的研究计划？

| 导师会问 | 这套 Skill 怎么处理 |
|---|---|
| 你做了哪一步？ | 找到有记录的动作，改为 *Recruited six of the team’s 30 participants and checked conflicting dates against a local newspaper archive.* |
| 哪天才算停业？ | RP 把公告日和最后营业日分开，先检查日期定义能否解释两种记录的差异。 |
| 访谈没拿到复用许可怎么办？ | 先用公开档案评估覆盖范围，明确哪些结论仍需取得访谈授权。 |

[打开完整虚构案例](examples/supervisor-review.md) · [试试改变一条事实](examples/supervisor-review.md#自测--try-a-counterexample) · [复制联审提示词](https://xyirabbitcc.github.io/study-abroad-skill/#pi)

## 用一种语言，或让两种语言各做一件事

同一个 [SKILL.md](skills/study-abroad/SKILL.md) 包含中文和英文入口。18 份指南与案例、三套工作表和六个本地工具都支持两种语言。默认按你的提问语言讨论，按项目要求写文书。

| 你可以直接说 | 会得到什么 |
|---|---|
| 用中文点评 RP，给我一份干净的英文修改稿 | 中文问题清单与独立的英文稿 |
| Review my academic CV in English. Keep all publication statuses unchanged. | 英文反馈与逐项事实核对 |
| 把这段科研经历做成中英对照，逐条核对个人贡献 | 两种语言对齐的经历条目，保留分工、数字和成果状态 |

[中文操作指南](skills/study-abroad/references/workspace.md) · [English guide](skills/study-abroad/references/en/workspace.md) · [中英评审示例](examples/supervisor-review.md#parallel) · [直接复制双语联审提示词](https://xyirabbitcc.github.io/study-abroad-skill/?parallel=1#pi)

## 选一种用法

**想先体验**　打开[在线练习](https://xyirabbitcc.github.io/study-abroad-skill/)，看导师如何追问，复制提示词到自己常用的助手。页面还可以[本地检查字数、占位符和串校名](https://xyirabbitcc.github.io/study-abroad-skill/#check)。网页提供预设案例与规则检查，实际 AI 评审在你选择的助手中完成。

**在 Codex 或 Claude Code 中安装**　可在自己的项目目录里通过 [Skills CLI](https://github.com/vercel-labs/skills) 选择目标工具。

```bash
npx skills add xyirabbitcc/study-abroad-skill --skill study-abroad
```

也可[下载源码 ZIP](https://github.com/xyirabbitcc/study-abroad-skill/archive/refs/heads/main.zip)，把完整的 [`skills/study-abroad/`](skills/study-abroad/) 目录复制到下表路径。请保留子目录，指南和脚本使用相对路径。

| 工具 | 项目内的入口文件 | 在新会话中调用 |
|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/study-abroad/SKILL.md` | `$study-abroad` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/study-abroad/SKILL.md` | `/study-abroad` |

```text
$study-abroad 模拟目标导师，先分别读我的 RP 和 CV，再把每个研究目标对到
已有证据。找出一个我夸大了的贡献、一个可能推翻提案的结果，以及三道
需要我亲自回答的面试追问。先给评语，保留原稿。
```

## 按当前阶段开始

| 我想做什么 | 直接试 | 对应指南 |
|---|---|---|
| 规划、选校、找经费 | [倒排一周](https://xyirabbitcc.github.io/study-abroad-skill/#plan) · [筛项目](https://xyirabbitcc.github.io/study-abroad-skill/#shortlist) | [规划](skills/study-abroad/references/roadmap.md) · [导师匹配与套磁](skills/study-abroad/references/selection.md) |
| 精修 RP 和 CV | [研究计划](https://xyirabbitcc.github.io/study-abroad-skill/#rp) · [简历](https://xyirabbitcc.github.io/study-abroad-skill/#cv) | [博导复审](skills/study-abroad/references/supervisor-review.md) · [双稿核查](skills/study-abroad/references/rp-cv-check.md) |
| SOP、PS、推荐、奖学金 | [拆题](https://xyirabbitcc.github.io/study-abroad-skill/#sop) · [资助](https://xyirabbitcc.github.io/study-abroad-skill/#funding) | [文书](skills/study-abroad/references/writing.md) · [Fellowship](skills/study-abroad/references/fellowships.md) |
| 面试、网申、补件 | [模拟面试](https://xyirabbitcc.github.io/study-abroad-skill/#interview) · [提交前检查](https://xyirabbitcc.github.io/study-abroad-skill/#submit) | [递交与面试](skills/study-abroad/references/application.md) · [复用旧材料](skills/study-abroad/references/reuse.md) |
| 比较 offer、准备到校 | [算自付](https://xyirabbitcc.github.io/study-abroad-skill/#offer) · [入学清单](https://xyirabbitcc.github.io/study-abroad-skill/#arrival) | [录取与入学](skills/study-abroad/references/enrollment.md) |

## 不调用模型也能做的检查

[六个本地脚本](skills/study-abroad/scripts/) 使用 Python 3.9+ 标准库。申请看板还需要可用的系统时区数据。以下命令在仓库根目录运行，文件名换成自己的本地路径。检查工具默认显示中文，可加 `--lang en` 查看英文报告。新建档案时可选 `--lang zh` 或 `--lang en`，后续命令会自动识别原档案。

```bash
python3 skills/study-abroad/scripts/offer_budget.py skills/study-abroad/assets/offer-events.csv --cash USD=3500
python3 skills/study-abroad/scripts/check_text.py sop.txt --words 500 --avoid "Old University"
python3 skills/study-abroad/scripts/check_pair.py --rp proposal.md --cv cv.md --numeric-refs
python3 skills/study-abroad/scripts/review_materials.py academic.docx --base original.docx --keep Publications
```

[申请看板与命令示例](skills/study-abroad/references/workspace.md) · [如何运行测试](CONTRIBUTING.md)

工具检查可定位的文字、编号与已记录状态，事实、引文含义和提交结果需回原件确认。资料请留在仓库外。网页检查在浏览器内运行。复制到其他 AI 工具的内容遵循对应服务的数据规则。使用前核实各项目对 AI、修改和独立完成的要求，申请人负责最终材料与声明。

## 收藏或分享给申请搭子

把[这三道自测题](https://xyirabbitcc.github.io/study-abroad-skill/quiz/)发给同伴，分别选答案，再问对方一句“哪条证据能让你改主意？”分享链接不含成绩和作答记录。

如果它帮你发现了一句经不起追问的话，欢迎点 **Star** 收藏。也欢迎[用虚构材料提一个 Issue](https://github.com/xyirabbitcc/study-abroad-skill/issues/new/choose)，告诉我们导师还会怎么追问。[贡献方式](CONTRIBUTING.md) · [MIT 许可](LICENSE)
