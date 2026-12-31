"""Suggest local preparation dates. Only user-supplied milestones carry deadlines."""
from datetime import datetime, timedelta
import re
import unicodedata
from zoneinfo import ZoneInfo

import casebook as cb
from _language import tr


# Stable input keys, localized titles shared with the casebook's form tracker.
MILESTONES = {
    "application": tr("申请递交", "Application submission"),
    "funding": tr("资助申请", "Funding application"),
    "reference": tr("推荐信收件", "Reference receipt"),
    "nomination": tr("校内提名", "Home institution nomination"),
    "interview": tr("面试安排", "Interview arrangements"),
    "deposit": tr("留位费决定", "Deposit decision"),
}

# Internal lead times are calendar days. Each action is the applicant's own check.
_FOLLOW_UP = {
    "application": (2, tr("确认最终版本、费用与本人声明，再决定是否递交。",
                          "Confirm the final version, fees and personal declarations before submitting.")),
    "funding": (2, tr("核对自动评审或独立申请，查主表编号和资助申请回执。",
                      "Check if a separate form or application ID is needed. Verify receipt of any funding form.")),
    "reference": (7, tr("逐封查收件状态，确认未收到时的提醒方式。",
                        "Check receipt for each letter and the reminder process for missing ones.")),
    "nomination": (2, tr("向校内负责部门核实提名结果和接收方确认方式。",
                         "Check nomination status with your institution and how the host confirms it.")),
    "interview": (7, tr("核对时区、形式和材料限制，演练一个关键选择和备选方案。",
                        "Check time zone, format and permitted materials. Rehearse a decision and an alternative.")),
    "deposit": (5, tr("核对录取条件、退款条款和到账时间，付款前确认决定。",
                      "Check offer conditions, refund terms and settlement time before deciding whether to pay.")),
}

_MATERIALS = {
    "research": (tr("研究计划与学术简历联审", "Review the research proposal (RP) and CV"),
                 tr("核实导师接收要求，用简历中的个人贡献支撑拟用方法，标明待验证假设。",
                    "Check supervisor consent rules. Link a proposed method to your own CV evidence and flag an assumption.")),
    "position": (tr("岗位要求与履历对照", "Match the CV to the vacancy"),
                 tr("为每项必备条件找一条工作样例，核对聘用与入学流程。",
                    "Match each essential criterion to a work sample. Check hiring and enrollment separately.")),
    "taught": (tr("先修课与申请陈述", "Map prerequisites and outline the SOP"),
               tr("对照成绩单列出先修课，用一段经历说明选课理由与职业目标。",
                  "Map prerequisites to the transcript. Connect one experience to a course choice and a career goal.")),
    "undergraduate": (tr("校方报告与补充题", "Check school reports and supplements"),
                      tr("核对升学老师提交的材料，选一项活动说明个人职责和结果。",
                         "Check what the school counselor submits. Describe your role and outcome in one activity.")),
    "exchange": (tr("交换选课与学分认定", "Map exchange courses to home credits"),
                 tr("核对校内提名流程，为拟选课和备选课确认学分转换规则。",
                    "Check the nomination route and credit approval for first-choice and backup courses.")),
    "summer": (tr("暑研接收与成果约定", "Check the summer research placement"),
               tr("对照接收方档期、指导安排与经费，列出期限内可交付的成果。",
                  "Check host dates, supervision and funding. Define a deliverable that fits the placement.")),
    "short": (tr("活动档期与差旅预算", "Check event dates and travel costs"),
              tr("核对出行资格、食宿和报销条件，算出最高垫资额。",
                 "Verify eligibility, room, board and reimbursement rules. Estimate peak upfront costs.")),
    "fellowship": (tr("资助主表与导师分表", "Map fellowship and mentor forms"),
                   tr("列出分表解锁条件、导师匹配依据与每份表单的收件方式。",
                      "List unlock conditions, evidence of mentor fit and receipt checks for each form.")),
    "other": (tr("评审要求与证据清单", "Match evidence to selection criteria"),
              tr("确认评审方式，为每项必备条件列出一份凭据或缺口。",
                 "Check the selection method. List evidence or a gap for each required criterion.")),
}


def _field(record, key):
    value = record.get(key)
    if value is None:
        return ""
    if not isinstance(value, str) or not value.isprintable():
        raise ValueError(tr(f"{key} 需填单行文字", f"Use one line of plain text for {key}"))
    value = value.strip()
    if value.casefold() in {"unknown", "tbd", "待核", "未知"}:
        return ""
    if unicodedata.normalize("NFKC", value).startswith(("=", "+", "-", "@")):
        raise ValueError(tr(f"{key} 不能以公式符号开头", f"Remove the formula prefix in {key}"))
    return value


def _milestone(record, local, now):
    if not isinstance(record, dict) or record.keys() - {"at", "zone", "source", "checked"}:
        raise ValueError(tr("截止信息仅支持 at、zone、source、checked 字段",
                            "Use a deadline object with only at, zone, source and checked fields"))
    at, zone, source, checked = (_field(record, k) for k in ("at", "zone", "source", "checked"))
    if zone:
        try:
            cb.zone(zone)
        except ValueError:
            raise ValueError(tr("zone 请填 IANA 时区名或留空", "Use an IANA time zone for zone or leave it blank")) from None
    if re.search(r"https?://[^/\s]*@|(?:password|token|secret|signature|api[_-]?key|密码|验证码)\s*[:=]",
                 source, re.I):
        raise ValueError(tr("依据请用已脱敏的公开出处", "Use a redacted public source without credentials"))
    if checked:
        try:
            cb.parse_day(checked)
        except ValueError:
            raise ValueError(tr("checked 请填有效日期 YYYY-MM-DD", "Use a valid YYYY-MM-DD date for checked")) from None
    if at:
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2})?", at):
                raise ValueError
            datetime.fromisoformat(at)
        except ValueError:
            raise ValueError(tr("at 请填有效日期 YYYY-MM-DD 或时间 YYYY-MM-DD HH:MM",
                                "Use a valid YYYY-MM-DD or YYYY-MM-DD HH:MM for at")) from None
    here, _, passed, _ = cb.deadline(at, zone, local, now)
    fields = {cb.DUE: at, cb.ZONE: zone, cb.SOURCE: source, cb.CHECKED: checked}
    return fields, here.date() if here and not passed else None, passed


def plan_tasks(program: dict, local: ZoneInfo, now: datetime) -> list[dict[str, str]]:
    """Generate editable rows after the caller validates the program ID and name."""
    if not isinstance(now, datetime) or now.utcoffset() is None or not isinstance(local, ZoneInfo):
        raise ValueError(tr("需要本地时区和带时区的当前时间", "Supply a local zone and a time with a UTC offset"))
    track = program.get("track") if isinstance(program, dict) else None
    if not isinstance(track, str) or track not in _MATERIALS:
        raise ValueError(tr("请核对申请类别 track", "Check the application track"))
    deadlines = program.get("deadlines", {})
    if not isinstance(deadlines, dict) or deadlines.keys() - MILESTONES.keys():
        raise ValueError(tr("请核对 deadlines 的格式和环节名", "Check the deadlines object and milestone names"))
    events = {key: _milestone(deadlines.get(key, {}), local, now)
              for key in MILESTONES if key == "application" or key in deadlines}
    today = now.astimezone(local).date()
    rows = []

    def earliest(*keys):
        return min((day for k, (_, day, _) in events.items() if k in keys and day), default=None)

    def add(title, action, day, lead=0, fields=None):
        # Clip short windows to today. Leave dependent work undated without a reliable anchor.
        start = day - timedelta(days=min(lead, (day - today).days)) if day else None
        rows.append({cb.TASK: title, cb.OWNER: tr("申请人", "Applicant"), cb.STATUS: cb.UNVERIFIED,
                     cb.DUE: "", cb.ZONE: "", cb.ACTION: start.isoformat() if start else "",
                     cb.SOURCE: "", cb.CHECKED: "", cb.PROOF: "", cb.NEXT: action, **(fields or {})})

    add(tr("核实资格与申请顺序", "Verify eligibility and application order"),
        tr("核对当季入口、轮次和协助规则，查提名或资助是否要求先交主表。",
           "Check this cycle’s route, round and assistance rules. Does nomination or funding require the main form first?"),
        today)
    prep = earliest("application", "funding", "nomination")
    add(tr("成绩单与送分", "Check transcripts and score delivery"),
        tr("确认所需认证、送达方式和处理周期，区分发出和收齐。",
           "Check certification, delivery route and processing times. Distinguish dispatch from receipt."),
        prep, 35)
    add(tr("推荐人同意与邀请", "Check referee consent and invitations"),
        tr("如需推荐，先确认人选同意、可用时间及触发邀请的步骤。",
           "If letters are required, confirm consent, availability and which step triggers invitations."),
        earliest("application", "funding", "nomination", "reference"), 28)
    add(*_MATERIALS[track], prep, 21)
    add(tr("核对文书与凭据", "Check drafts against evidence"),
        tr("按题核对限字、本人贡献、数字和写作规则，留存版本号。",
           "Check each prompt, limit, personal contribution, number and authorship rule. Record file versions."),
        prep, 7)
    add(tr("递交前复核", "Review the portal before submission"),
        tr("逐项回读表单和附件，核对学校、轮次、截断和缺件。",
           "Read back each form and attachment. Check institution, round, truncation and missing items."),
        prep, 3)
    for key, (fields, day, passed) in events.items():
        lead, action = _FOLLOW_UP[key]
        if passed:
            action = tr("所列时间已过，先查实际状态、回执和可选补救途径。",
                        "The listed time has passed. Check actual status, receipts and available alternatives first.")
        elif not day:
            action = tr("先查当季原文，确认日期、具体时刻和时区后再排期。",
                        "Check the current notice for the date, exact time and time zone before scheduling.")
        add(MILESTONES[key], action, day or today, lead, fields)
    _, application, passed = events["application"]
    add(tr("核对申请回执与收件", "Match the application receipt and incoming records"),
        tr("递交后保存脱敏回执，逐项核对收件状态，记录缺件和下次查询日。",
           "After submission, save a redacted receipt. Match each item and note gaps and the next check date."),
        today if passed else application, 1)
    return sorted(rows, key=lambda r: r[cb.ACTION] or "9999-12-31")
