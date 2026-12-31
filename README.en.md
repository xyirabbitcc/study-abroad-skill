# Study Abroad Skill · PhD applications and graduate admissions

**Your team interviewed 30 people. Which interviews did you lead?**

Use this bilingual Agent Skill for **Codex and Claude Code** to read your research proposal (RP) and academic CV through a potential supervisor’s eyes. Match each proposed aim to evidence in your CV, flag claims you cannot yet support, and practice three interview questions.

**[Take the 3-question quiz](https://xyirabbitcc.github.io/study-abroad-skill/quiz/en/)** · [Get the joint review prompt](https://xyirabbitcc.github.io/study-abroad-skill/en/#pi) · [Check a draft](https://xyirabbitcc.github.io/study-abroad-skill/en/#check) · [中文](README.md)

The quiz works without an account, installation or file upload. For a master’s or PhD application, jump straight to [finding a supervisor](https://xyirabbitcc.github.io/study-abroad-skill/en/#shortlist), [faculty outreach](https://xyirabbitcc.github.io/study-abroad-skill/en/#mail), [statement of purpose](https://xyirabbitcc.github.io/study-abroad-skill/en/#sop), [scholarships](https://xyirabbitcc.github.io/study-abroad-skill/en/#funding) or [mock interviews](https://xyirabbitcc.github.io/study-abroad-skill/en/#interview).

[14 bilingual prompts](examples/prompts.md) · [SKILL.md](skills/study-abroad/SKILL.md#english) · [MIT](LICENSE)

## Manage multiple applications with one request

> Use $study-abroad to move these applications forward. Read the notices and files I provided. Work back from separate funding, reference and application dates. Revise the most urgent RP and CV, check for old school names and leave a brief and calendar I can pick up tomorrow. No sending or submitting.

The assistant assembles inputs, checks rules and edits permitted materials. A local tool connects project setup, scheduling, batch checks and receipt tracking. Try two fictional programs without entering any data. Run from the repository root with a new or empty target folder.

```bash
python3 -B skills/study-abroad/scripts/flow.py ../study-demo --demo --tz America/New_York --lang en
```

Open `../study-demo/brief.md`. Funding comes first, the RP names the wrong college and the SOP is missing. Remove *Old College* from `files/research.txt` and write a few lines in `files/statement.txt` in the demo folder. Run again.

```bash
python3 -B skills/study-abroad/scripts/flow.py ../study-demo
```

Read the changes in the brief. You can import `deadlines.ics` into a private calendar. Export alone does not enable background monitoring. The scripts work offline and never send or submit. For real materials, ask the assistant to follow the [automation guide](skills/study-abroad/references/en/automation.md).

## Pick a problem you recognize

[Try three problems with hidden answer keys](examples/practice.md) · Personal credit, a 20-minute funding deadline and same-day cash flows

Read directly on GitHub. Make your own call from the records, then compare it with the worked answer. Applicants, programs and figures are fictional.

| Where you are stuck | Open the case | What you can reuse |
|---|---|---|
| Defending a proposal and CV | [Accuracy fell from 90% to 75%. Was it leakage?](skills/study-abroad/references/en/paired-case.md) | A 464-word proposal, academic CV outline, interview probes and a 442-word revision when only four pairs are feasible |
| Applying across fields without papers | [From journalism to evaluating public programs](skills/study-abroad/references/en/masters-case.md) | Turn 120 booking records into two CV bullets, a 287-word SOP, then use a second experience for a 69-word answer. Resolve a missing reference and compare offers. |
| Contacting a potential supervisor | [A professor is happy to talk. Now what?](skills/study-abroad/references/en/outreach-case.md) | Three admissions routes, an email, a one-page outline, interview practice and a narrower research question |
| Paying tuition before a stipend clears | [Why can the cheaper offer leave a USD 2,400 shortfall?](skills/study-abroad/references/en/offer-lab.md) | [Editable cash flows](skills/study-abroad/assets/offer-events.csv), a delay scenario and an instalment request |

**Working on your own materials?** Copy the [proposal and CV worksheet](skills/study-abroad/assets/rp-cv-workbook.md) and fill in one project. Try the theory example below it, where one counterexample changes a central claim.

> Use $study-abroad to coach me. Give me only records E1–E5 and the two original claims from the experimental PhD case. After I rewrite a CV line, ask one interview question at a time. Then show me the worked answer and the evidence that mattered most.

[![A fictional CV review showing how feedback can make an applicant’s contribution precise.](assets/review.svg)](https://xyirabbitcc.github.io/study-abroad-skill/quiz/en/)

## Try a case without sharing your files

In this [fictional case](examples/supervisor-review.md#english), two other researchers conducted the interviews. The applicant recruited six people and checked conflicting dates in an archive.

- **CV.** Replace “Led 30 interviews” with “Recruited six of the team’s 30 participants and checked conflicting dates against a local newspaper archive.”
- **Proposal.** Could the date of an announcement differ from the last day of trading? Check event definitions before treating one source as ground truth.
- **Interview.** Which question could you still answer if permission to reuse interviews fell through?

[Try the paired review prompt](https://xyirabbitcc.github.io/study-abroad-skill/en/#pi) or [check a draft locally](https://xyirabbitcc.github.io/study-abroad-skill/en/#check). The page uses scripted examples and browser-based checks. Run the reasoning prompts with your own assistant.

## Install with Codex or Claude Code

From your project directory, choose your agent in the [Skills CLI](https://github.com/vercel-labs/skills).

```bash
npx skills add xyirabbitcc/study-abroad-skill --skill study-abroad
```

Alternatively, [download the source](https://github.com/xyirabbitcc/study-abroad-skill/archive/refs/heads/main.zip) and copy the entire [study-abroad folder](skills/study-abroad/) into the appropriate project directory. Keep all subfolders.

| Agent | Project entry point | Invoke in a fresh session |
|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/study-abroad/SKILL.md` | `$study-abroad` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/study-abroad/SKILL.md` | `/study-abroad` |

```text
$study-abroad Review my proposal and CV independently, then map each aim to
evidence in the CV. Identify an unsupported claim, the cheapest test of the
proposal, and three interview questions. Give feedback in English and
leave my originals untouched.
```

## Work in English, Chinese or both

The [skill entry](skills/study-abroad/SKILL.md#english), 18 guides and cases, three paired templates and six command-line tools support English and Chinese. Ask in either language. Set the language of the final document independently.

| Request | Result |
|---|---|
| Review the proposal in English. Leave the original untouched. | An English critique with evidence and interview questions |
| Explain the issues in Chinese and return a clean English CV. | Chinese feedback and a separate English document |
| Give me parallel English and Chinese research bullets. | Aligned versions with the same figures, ownership and publication status |

[Try the bilingual review prompt](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en&parallel=1#pi) or [compare a paired response](examples/supervisor-review.md#parallel). Switching languages on the demo page keeps your current draft in the tab.

Start with the [supervisor review](skills/study-abroad/references/en/supervisor-review.md), [CV guide](skills/study-abroad/references/en/academic-cv.md), [proposal guide](skills/study-abroad/references/en/rp-polish.md), [applicant profile](skills/study-abroad/assets/applicant-profile.md) or [program card](skills/study-abroad/assets/program-card.md).

## Pick an entry point

[Planning](https://xyirabbitcc.github.io/study-abroad-skill/en/#plan) · [Shortlist](https://xyirabbitcc.github.io/study-abroad-skill/en/#shortlist) · [Outreach](https://xyirabbitcc.github.io/study-abroad-skill/en/#mail) · [CV](https://xyirabbitcc.github.io/study-abroad-skill/en/#cv) · [Proposal](https://xyirabbitcc.github.io/study-abroad-skill/en/#rp) · [Statements](https://xyirabbitcc.github.io/study-abroad-skill/en/#sop) · [Referees](https://xyirabbitcc.github.io/study-abroad-skill/en/#letters) · [Funding](https://xyirabbitcc.github.io/study-abroad-skill/en/#funding) · [Interview](https://xyirabbitcc.github.io/study-abroad-skill/en/#interview) · [Follow-up](https://xyirabbitcc.github.io/study-abroad-skill/en/#followup) · [Submission](https://xyirabbitcc.github.io/study-abroad-skill/en/#submit) · [Offers](https://xyirabbitcc.github.io/study-abroad-skill/en/#offer) · [Enrollment](https://xyirabbitcc.github.io/study-abroad-skill/en/#arrival)

## Local checks

Six [Python scripts](skills/study-abroad/scripts/) use the Python 3.9+ standard library. The tracker needs time zone data. Run these examples from the repository root with your own file paths.

```bash
python3 skills/study-abroad/scripts/offer_budget.py skills/study-abroad/assets/offer-events.csv --cash USD=3500 --lang en
python3 skills/study-abroad/scripts/check_text.py --lang en statement.txt --words 500 --avoid "Old University"
python3 skills/study-abroad/scripts/check_pair.py --lang en --rp proposal.md --cv cv.md --numeric-refs
python3 skills/study-abroad/scripts/review_materials.py --lang en cv.docx --base original.docx --keep Publications
python3 skills/study-abroad/scripts/casebook.py --lang en init ../private-applications --tz UTC
```

The checkers use `--lang en` for English reports and `--lang zh` for Chinese. The [tracker](skills/study-abroad/references/en/workspace.md) remembers the workspace language. Omit the flag when resuming an existing application. To use an English record layout, pass `--lang en` when creating it.

Text and citation checks flag items for review. Verify meaning, facts, deadlines and receipts against sources. Keep private records outside this public repository. The checker runs in your browser. Anything you choose to send to an AI service is subject to its own data practices. Follow each program’s rules for AI assistance and independent work.

## Share the challenge

Send a friend the [three fictional cases](https://xyirabbitcc.github.io/study-abroad-skill/quiz/en/). Compare answers and ask each other what evidence would change your mind. The link contains no answers or scores.

If this helped you catch a weak claim, **star the repository** or [share a fictional counterexample](https://github.com/xyirabbitcc/study-abroad-skill/issues/new/choose). [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
