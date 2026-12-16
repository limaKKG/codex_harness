# Bookkeeping and reconciliation

## From exports to draft books

- Capture the entity and account perimeter, cutoff and time zone, reporting basis, chart of accounts, opening balances, export time, independent control totals and counts by currency. Retain currency and original amounts and document exchange rates, rate dates and rounding for any conversion.
- Map each event to draft debit and credit lines, amounts, dates and service periods, product or cost center, and source evidence. Distinguish charge, refund, tax, fee, dispute, settlement and internal transfer based on the evidence. Keep corrections linked to the original rows. Route unsupported classifications and policy decisions to the responsible accountant.
- Check every journal balances on the ledger basis. Recompute account rollforwards from opening plus signed movement to closing and check the trial balance. Check source coverage independently in both directions. An equal-value duplicate and omission can leave all balances unchanged.

## From activity to bank settlement

Match invoice and refund events to processor activity, processor activities to settlements or outstanding funds, and settlements to bank and ledger entries. Follow batch and split links, including fees, reserves, chargebacks, currency conversions and timing differences where present. Compare each side at the same event grain and cutoff. When a report supplies no constituent transactions, leave unsupported matches open and use provider balance movements where supported. [Stripe payout reconciliation](https://docs.stripe.com/reports/payout-reconciliation)

For each break retain the source key, original and proposed values, amount and currency, relevant event date, evidence, owner and next check. Distinguish confirmed timing differences, omissions, duplicates, amount differences and ambiguous matches. Age against the stated as-of date using a relevant known event date. Record unknown age when that date is absent. Rerun counts, amounts and balance checks after correction. Use the project's materiality and document which conclusions remain provisional. Any ledger status or posting approval comes from the responsible owner.

## Compare normalized records locally

Run `python3 scripts/accounting.py reconcile input.json` from the installed skill directory. Prepare two independent lists at the same entity, accounts, period, grain, sign convention and currency. Preserve raw row links externally when normalizing batches or splits into matching IDs. The helper has no matching rules for unsupported splits, currency conversions or ambiguities.

```json
{
  "currency": "USD",
  "expected": [{"id": "P1", "amount": "30.00"}, {"id": "P2", "amount": "30.00"}],
  "observed": [{"id": "P1", "amount": "30.00"}, {"id": "P1", "amount": "30.00"}]
}
```

The output exposes missing, unexpected and duplicate keys, unequal amounts on uniquely paired rows, and independent row counts and totals. Equal totals in this example still leave the comparison unmatched. Include optional `currency` per row to assert it agrees with the declared currency. Include a shared top-level `scope` string and assert that same scope on any row carrying one. The helper validates those labels and relies on the export controls for coverage and grouping. Use JSON numbers or strings in JSON decimal notation, without spaces, underscores or grouping separators. Specify `minor_places` from 0 to 18, default 2. Read the JSON status to determine comparison outcome. Missing values and malformed records cause an explicit error. An empty comparison reports no evidence, so confirm expected zero activity through independent period controls.
