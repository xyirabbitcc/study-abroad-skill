# Can you make the first tuition payment?

Two fictional offers cover the same intake. You have USD 3,500 and will take at most one. Consider only the events listed from 5 May to 1 September, all in USD. Neither deposit has been paid.

| Extract from the letters | A | B |
|---|---:|---:|
| Total tuition | 5,000 | 3,500 |
| 5 May deposit credited against tuition | 500 | 400 |
| 1 August first rent payment, estimated | 900 | 900 |
| 15 August tuition balance | 4,500 | 3,100 |
| Confirmed spendable stipend and date | 3,200 on 31 August | 1,200 on 10 August |
| Additional competitive award | 2,000 on 1 September if awarded | None |

**Try three questions.** Which costs less before the competitive award? Which can you pay on time using cash on hand? Would an award letter tomorrow change the second answer if the money still arrives in September?

## Check by hand

Starting at zero, add each payment and subtract each receipt in order. The highest running value is the minimum starting cash for these events. Assume payments clear first on a shared date. If intraday timing is documented, verify it separately.

- **A** runs from 500 → 1,400 → **5,900** → 2,700. An award would take it down to 700. Either way, the 15 August shortfall is 2,400. An earlier letter alone changes nothing about that date.
- **B** runs from 400 → 1,300 → 100 → **3,200**. Its base cost is 500 higher and it leaves only 300 on 15 August. A one-week stipend delay pushes the peak to 4,400 and leaves a shortfall of 900.
- **What would change the decision?** Can A defer at least 2,400 until after the stipend clears? Will B release spendable funds before tuition falls due? Check the remaining months, transfer delays and emergency reserves before deciding. This exercise covers only the listed payments.

## Reproduce the numbers

Run from the skill directory. The [script](../../scripts/offer_budget.py) reads the [example CSV](../../assets/offer-events.csv) locally and writes no files. Save a copy in a private directory. Move B’s `stipend` to `2028-08-17` and verify the 900 shortfall before replacing the examples.

```bash
python3 scripts/offer_budget.py assets/offer-events.csv --cash USD=3500 --lang en
```

| Columns | Enter |
|---|---|
| offer / currency / id | Offer label, three uppercase currency letters and a unique event ID within that offer. Labels may have 1–64 characters. Start with a letter, digit or underscore. Spaces, periods and hyphens are also allowed after the first character. Keep a separate private mapping to the source clauses. Omit identifiers and account details. |
| date / direction / amount | Spendable date or due date as `YYYY-MM-DD`, `in` or `out`, unsigned amount with 1–12 integer digits, up to four decimal places and no thousands separators (same for starting cash). Use one row per monthly disbursement. |
| status | `confirmed` or `estimate` for base events. Use `conditional` only for income, shown in a separate all-awards scenario. Use `unknown` for an unresolved date or amount. Leave missing fields blank. Calculation pauses for that offer. |

1. Deduct waivers from tuition directly. After a credited deposit enter only the balance. For a refundable deposit or reimbursement list the payment and later receipt separately. Give mutually exclusive awards and awards with required extra costs their own offer variants.
2. Use one currency per offer. Repeat `--cash USD=3500 --cash EUR=2800` for offers in different currencies. No conversion or pooling takes place. Avoid entering starting cash again as income. Omit cash to see just net cost and peak need. Negative net cost indicates a surplus in this period.
3. Keep the UTF-8 CSV headers unchanged, up to 2 MB. Exit 0 indicates completion, 1 indicates unknown events and 2 indicates input or read errors. Compare lines against letters and bills to spot omitted costs, duplicates under different IDs and expired promises.

## Ask a question that could change your decision

Find the correct fees office and deadline for A. Keep the written reply and rerun the figures.

> Subject — Tuition instalment request before the 5 May deposit deadline
>
> Dear Fees Team,
>
> My offer lists a USD 4,500 tuition balance due on 15 August. My confirmed stipend is scheduled for 31 August. Would it be possible to pay USD 2,100 on 15 August and the remaining USD 2,400 on 5 September? Could you confirm any fees, the effect on registration, and whether I can obtain a written decision before the 5 May deposit deadline?
>
> Thank you for your guidance.

If approved, replace the balance with two instalments, extend the period and add living expenses for the extra days. Keep the original due date if the reply merely invites a request.

[Offers and arrival](enrollment.md) · [中文指南](../offer-lab.md) · [Skill index](../../SKILL.md#english)
