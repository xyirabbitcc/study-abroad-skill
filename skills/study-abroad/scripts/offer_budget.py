"""Check the net cost and peak cash need of dated, user-entered offer events."""
import csv
import datetime
from decimal import Decimal
import io
from pathlib import Path
import re

from _language import Parser, configure, local_open, tr


HEADER = "offer,currency,id,date,direction,amount,status".split(",")
CODE = re.compile("[A-Z]{3}")
LABEL = re.compile(r"[\w][\w .-]{0,63}")
MONEY = re.compile(r"[0-9]{1,12}(?:\.[0-9]{1,4})?")


def amount(text):
    if not MONEY.fullmatch(text):
        raise ValueError(tr("金额须为非负数字，整数最多 12 位，小数最多 4 位",
                            "Use a nonnegative amount with up to 12 integer and 4 decimal digits"))
    return Decimal(text)


def money(value):
    digits = max(2, -value.as_tuple().exponent)
    return f"{value:.{digits}f}"


def events(path):
    with local_open(path, "rb") as handle:
        raw = handle.read(2_000_001)
    if len(raw) > 2_000_000:
        raise ValueError(tr("CSV 超过 2 MB", "CSV exceeds 2 MB"))
    rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if next(rows, None) != HEADER:
        raise ValueError(tr("需要以下表头 ", "Expected headers ") + ",".join(HEADER))
    seen, currencies, groups = set(), {}, {}
    for row in rows:
        if not row:
            continue
        try:
            if len(row) != len(HEADER):
                raise ValueError(tr("应有七列", "Expected seven columns"))
            offer, code, key, day, direction, number, status = [cell.strip() for cell in row]
            if not LABEL.fullmatch(offer) or not LABEL.fullmatch(key):
                raise ValueError(tr("检查项目名或收支代号", "Invalid offer or event ID"))
            if (offer, key) in seen:
                raise ValueError(tr("同一项目的收支代号重复", "Duplicate event ID within offer"))
            seen.add((offer, key))
            if not CODE.fullmatch(code) or currencies.setdefault(offer, code) != code:
                raise ValueError(tr("每个项目只用一种三位大写币种代码",
                                    "Use one three-letter uppercase currency per offer"))
            if direction not in ("in", "out"):
                raise ValueError(tr("方向须为 in 或 out", "Direction must be in or out"))
            if status not in ("confirmed", "estimate", "conditional", "unknown"):
                raise ValueError(tr("状态无效", "Invalid status"))
            if status == "conditional" and direction != "in":
                raise ValueError(tr("有条件支出请单列另一方案", "Model contingent costs as another offer"))
            if day or status != "unknown":
                try:
                    if datetime.date.fromisoformat(day).isoformat() != day:
                        raise ValueError
                except ValueError:
                    raise ValueError(tr("日期须为 YYYY-MM-DD", "Date must be YYYY-MM-DD")) from None
            value = amount(number) if number or status != "unknown" else None
            groups.setdefault((offer, code), []).append((day, direction, key, value, status))
        except ValueError as exc:
            raise ValueError(tr(f"第 {rows.line_num} 行", f"Line {rows.line_num}") + " — " + str(exc)) from None
    if not groups:
        raise ValueError(tr("没有收支记录", "No events"))
    return groups


def report(items, cash, include_award):
    selected = [r for r in items if include_award or r[4] != "conditional"]
    # Payments can be debited before same-day disbursements clear.
    net = peak = Decimal(0)
    peak_day = "—"
    for day, direction, key, value, _ in sorted(selected, key=lambda r: (r[0], r[1] == "in")):
        net += value if direction == "out" else -value
        if net > peak:
            peak, peak_day = net, day
    name = tr("条件款全到账", "All conditional income") if include_award else tr("基准", "Base")
    line = [name, tr("净支出", "Net cost") + " " + money(net),
            tr("最高垫资", "Peak cash") + " " + money(peak), peak_day]
    if cash is not None:
        line.append(tr("资金缺口", "Shortfall") + " " + money(max(Decimal(0), peak - cash)))
    print(" | ".join(line))


def main():
    configure()
    cli = Parser(description=tr("按日期核算录取方案的净支出与最高垫资。同日先付后收。",
                                "Check dated offer cash flows. Payments precede same-day receipts."))
    cli.add_argument("csv", type=Path, help=tr("UTF-8 明细表", "UTF-8 events file"))
    cli.add_argument("--cash", metavar="USD=3500", action="append", default=[],
                     help=tr("每种币的可用资金，可重复指定不同币种", "Starting cash, once per currency"))
    args = cli.parse_args()
    cash = {}
    try:
        groups = events(args.csv)
        for spec in args.cash:
            code, _, number = spec.partition("=")
            if code in cash or code not in {c for _, c in groups}:
                raise ValueError(tr("可用资金币种重复或与明细表不符", "Duplicate or unmatched cash currency"))
            cash[code] = amount(number)
    except (ValueError, OSError, csv.Error) as exc:
        cli.error(str(exc))
    print(tr("仅核算表内期间。同日先付后收。估算项计入基准，币种之间不换算。",
             "Listed period only. Payments first each day. Base includes estimates. No FX conversion."))
    incomplete = False
    for (offer, code), items in groups.items():
        print(f"\n{offer} [{code}]")
        for status, label in (("estimate", tr("估算", "Estimated")),
                              ("conditional", tr("有条件收入", "Conditional")),
                              ("unknown", tr("缺资料，暂停计算", "Missing details, calculation withheld"))):
            keys = [r[2] for r in items if r[4] == status]
            if keys:
                print(label + " — " + ", ".join(keys))
        if any(r[4] == "unknown" for r in items):
            incomplete = True
            continue
        report(items, cash.get(code), False)
        if any(r[4] == "conditional" for r in items):
            report(items, cash.get(code), True)
    return int(incomplete)


if __name__ == "__main__":
    raise SystemExit(main())
