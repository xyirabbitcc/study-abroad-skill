# Study Abroad Skill

**Your team interviewed 30 people. Which part did you do yourself?**

An open-source Agent Skill for graduate and PhD applications. Review a research proposal and an academic CV from a potential supervisor’s perspective, then carry the same evidence into outreach, statements, interviews, scholarships and submission checks.

**[Try it in English](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en)** · [中文](README.md) · [14 bilingual prompts](examples/prompts.md) · [SKILL.md](skills/study-abroad/SKILL.md) · [MIT](LICENSE)

[![A fictional CV review showing how feedback can make an applicant’s contribution precise.](assets/review.svg)](examples/supervisor-review.md)

## Try a case without sharing your files

In this [fictional case](examples/supervisor-review.md), two other researchers conducted the interviews. The applicant recruited six people and checked conflicting dates in an archive.

- **CV.** Replace “Led 30 interviews” with “Recruited six of the team’s 30 participants and checked conflicting dates against a local newspaper archive.”
- **Proposal.** Could the date of an announcement differ from the last day of trading? Check event definitions before treating one source as ground truth.
- **Interview.** Which question could you still answer if permission to reuse interviews fell through?

[Try the paired review prompt](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#pi) or [check a draft locally](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#check). The page uses scripted examples and browser-based checks. Run the reasoning prompts with your own assistant.

## Use the full skill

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

The core instructions, templates and script messages are primarily in Chinese. You can request output in English. Both languages are available in the [prompt library](examples/prompts.md).

## Pick an entry point

[Planning](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#plan) · [Shortlist](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#shortlist) · [Outreach](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#mail) · [CV](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#cv) · [Proposal](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#rp) · [Statements](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#sop) · [Referees](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#letters) · [Funding](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#funding) · [Interview](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#interview) · [Follow-up](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#followup) · [Submission](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#submit) · [Offers](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#offer) · [Enrollment](https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#arrival)

## Local checks

Four [Python scripts](skills/study-abroad/scripts/) use the Python 3.9+ standard library. The tracker needs time zone data. Run these examples from the repository root with your own file paths.

```bash
python3 skills/study-abroad/scripts/check_text.py statement.txt --words 500 --avoid "Old University"
python3 skills/study-abroad/scripts/check_pair.py --rp proposal.md --cv cv.md --numeric-refs
python3 skills/study-abroad/scripts/review_materials.py cv.docx --base original.docx --keep Publications
python3 skills/study-abroad/scripts/casebook.py init ../private-applications --tz UTC
```

Text and citation checks flag items for review. Verify meaning, facts, deadlines and receipts against sources. Keep private records outside this public repository. The checker runs in your browser. Anything you choose to send to an AI service is subject to its own data practices. Follow each program’s rules for AI assistance and independent work.

If this helped you catch a weak claim, **star the repository** or [share a fictional counterexample](https://github.com/xyirabbitcc/study-abroad-skill/issues/new/choose). [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE)
