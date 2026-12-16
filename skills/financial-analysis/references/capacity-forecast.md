# Capacity and break-even

Use this reference when a start limit, quota or fulfilment bottleneck caps period volume. Record the paying unit, starting active base, period length, dates, demand evidence, realized price, variable cost and recurring and launch costs. Trace historical inputs to their accounting basis and period. Use `management-accounting` when actual profitability or the underlying records require reconciliation.

## Model paid exposure in the period

For each period, show eligible demand after conversion, available starts, departures, starts, paid exposure and ending active units. Bound starts by the tighter of eligible demand and delivery capacity. Include partial periods if starts are staggered, and document whether lost or delayed buyers reenter demand in later periods. An end-period run rate describes active volume at one point in time. Period revenue depends on paid exposure across the entire horizon.

Compute contribution and the gap to relevant fixed and launch costs. Check both the base assumptions and the most favorable feasible start schedule. If the capacity ceiling misses break-even, compare changes to price, delivery capacity or cost. Measure acceptance at a revised price because price can change demand. Show the decision threshold and identify any costs or timing assumptions outside the model. For a runway question, build the cash collection and spending schedule separately.

## Run a simple monthly scenario locally

Run `python3 scripts/capacity_forecast.py input.json` from the installed skill directory.

```json
{
  "currency": "USD",
  "minor_places": 2,
  "price": "100.00",
  "variable_cost": "25.00",
  "launch_cost": "18000.00",
  "monthly_fixed_cost": "600.00",
  "opening_active": 0,
  "months": [{"demand": 3, "capacity": 4}, {"demand": 7, "capacity": 4, "departures": 1}]
}
```

Monthly demand, onboarding capacity and departures are nonnegative whole units. Each month departures leave the prior active base first, then starts enter and each remaining active unit pays for the full month. Supply new or returning demand in the relevant months. Excess demand expires in the model. Opening active units and departures are optional and default to zero. Price and variable cost are per paid unit-month. Launch cost applies once and monthly fixed cost applies every month. Use JSON numbers or strings in JSON decimal notation for money. Specify `minor_places` from 0 to 18, default 2.

The result includes monthly detail, paid unit-months, realized scenario revenue and costs, horizon operating result and exit run rate. Capacity results replace demand with the supplied start limit in every month while holding departures, costs and price fixed. Break-even price at each volume is rounded up to the nearest minor unit. A null price indicates zero paid volume. This model assumes shared price, full-month exposure and constant costs. Build explicit cohorts or a custom model when demand, costs, capacity or retention depends on prior months or price.
