# Actual product profitability

## Build the ledger bridge

Use a ledger for the requested period and track its close status. Confirm recognition policy and map billings, fulfilment or service milestones, accounting entries and receipts to their dates. Review prepayments and deferrals, refunds, accruals and applicable principal-versus-agent treatment. Use the relevant reporting framework, contracts and approved policies. For entities applying IFRS, the timing of satisfaction of performance obligations and the matching of sold inventory costs to related revenue are separate checks. [IFRS 15](https://www.ifrs.org/issued-standards/list-of-standards/ifrs-15-revenue-from-contracts-with-customers/) · [IAS 2](https://www.ifrs.org/issued-standards/list-of-standards/ias-2-inventories/)

- Map the in-scope general-ledger rows once to revenue and expense lines. Record the account range, omissions and named adjustments. Use separate cost dimensions for function, variability and traceability. Gross profit deducts cost of sales. Contribution deducts variable costs, including variable costs outside cost of sales. Use the definitions agreed for the report.
- Show product result before and after shared cost allocations. Record each pool, driver, product units, total denominator, rate and reason the driver measures consumption. Keep unsupported, incomplete or zero-denominator pools visible as unallocated costs. Where a plausible driver changes a decision, show both allocations.
- Reconcile the sum across products and unassigned amounts, plus named adjustments as needed, to the independently sourced ledger for the same scope. Bridge statement profit to cash movement through material settlement timing, receivables, payables, deferrals and noncash items. Keep transfers and financing visible. Explain material variances only against a comparable budget.
- For keep, close or invest decisions, estimate forward contribution, actually avoidable costs and timing, contract or refund obligations and alternative uses of released capacity. Show how an allocation that persists would affect the decision. [ACCA relevant costs](https://www.accaglobal.com/gb/en/student/exam-support-resources/fundamentals-exams-study-resources/f5/technical-articles/relevant-costs.html)

## Calculate from a classified ledger export

Run `python3 scripts/accounting.py actuals input.json` from the installed skill directory. Supply rows already classified on a common basis. Use a unique ID per ledger line or documented split, an explicit product or `null` for direct lines, and a named pool for shared expenses. Product rows, unassigned direct activity and the shared residual tie to the supplied rows. The ledger export, driver completeness and cash bridge still require independent checks.

```json
{
  "currency": "USD",
  "minor_places": 2,
  "entries": [
    {"id": "1", "kind": "revenue", "product": "A", "amount": "40.00"},
    {"id": "2", "kind": "revenue", "product": "B", "amount": "60.00"},
    {"id": "3", "kind": "variable_expense", "product": "A", "amount": "6.00"},
    {"id": "4", "kind": "shared_expense", "pool": "support", "amount": "24.00"}
  ],
  "allocations": [{"pool": "support", "units": {"A": 3, "B": 1}}]
}
```

Use `variable_cogs` and `fixed_cogs` for cost of sales, `variable_expense` and `direct_fixed_expense` for other direct expenses, and `shared_expense` for shared overhead below contribution and gross profit. If a cost belongs in either margin but lacks a product, put it on the applicable direct line with `product: null`. Use positive natural amounts for revenue and expenses, with negative amounts for reversals. Specify a complete allocation driver for each pool you can support, including explicit zero units for products with confirmed zero usage. Input amounts must use the declared precision. Monetary and driver values accept JSON numbers or strings in JSON decimal notation. Allocations preserve the pool total through deterministic minor-unit rounding. In the example the product operating results are 16 and 54. Cash received, deferrals and settlements belong in separate schedules.
