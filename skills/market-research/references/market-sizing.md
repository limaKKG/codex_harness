# Market sizing

## Build the estimate on a common basis

Define one sellable unit, buyer population, period, region, currency, price basis and offer. Count unique buyers at the level where the purchase occurs. If one firm buys for several sites, use those sites to estimate licensed units per firm. When datasets lack stable keys, explain overlap and bound the unique count instead of summing incompatible totals. For public business data, inspect classification, revision and coverage before reusing a denominator. The U.S. Census SUSB files and glossary show how establishment and enterprise definitions affect firm counts across regions and industries. [Release and tables](https://www.census.gov/data/datasets/2022/econ/susb/2022-susb.html) · [Definitions](https://www.census.gov/programs-surveys/susb/about/glossary.html)

Calculate in buyer segments with distinct prices, eligibility or overlap. A working annual revenue basis is unique eligible buyers × annual sellable units per buyer × annual net price per unit. For a transaction model, use annual transaction volume per buyer × revenue per transaction. Keep gross transaction value visible as its own measure. Apply this basis consistently:

- **TAM** is the defined total addressable opportunity. State what the buying population and offer encompass.
- **SAM** is the subset the offer can serve given geography, rules, compatibility, language, procurement or other real exclusions. Trace each exclusion and any overlap.
- **SOM** is the obtainable subset over a named horizon. Bound signed or active buyers using the intersection of serviceable buyers and channel reach, conversion, sales throughput and implementation or service capacity. Model when buyers can start and leave. Compare obtainable annualized revenue with annual TAM and SAM at comparable prices, and report earned period revenue separately using the cohort schedule. A year-end run rate alone cannot give first-year earned revenue.

If a credible independent spending or demand estimate exists, compare its scope, unit and year with the bottom-up result. Explain the largest discrepancy or preserve a range. Two estimates that start from the same headline share a dependency. If no independent estimate fits, show the specific evidence that would narrow the range. [Y Combinator on buyer-count-based sizing](https://www.ycombinator.com/blog/practical-design-pitching/)

## Fillable model and sanity checks

| Segment and buyer key | Data source, date and coverage | Raw count and unit | Overlap and retained buyers | Serviceable buyers and reason | Units per buyer and annual net price | Reach, conversion and capacity by period |
| --- | --- | --- | --- | --- | --- | --- |
| [Segment, key] | [Extract and classification] | [Count, buyers/sites/seats] | [Deduplication and count] | [Filter and count] | [Assumptions and currency] | [Channels, funnel, starts and service limits] |

| Output | Buyer or unit count | Value, currency and period | Derivation and limiting assumption |
| --- | --- | --- | --- |
| TAM | [Count] | [Annual amount] | [Inputs and formula] |
| SAM | [Count] | [Annual amount] | [Exclusions and formula] |
| SOM | [Count at horizon] | [Comparable annualized value] | [Reach, conversion, capacity, churn] |
| Period earned revenue | [Billable units by period] | [Amount earned within horizon] | [Start, billing and exit schedule] |

Check that comparable SOM ≤ SAM ≤ TAM in counts and value. Verify unique retained buyers, attainable channel throughput and seats or volume per account. Constrain the maximum feasible scenario before using it as a decision bound. Vary weak inputs and show the price, conversion, capacity or cost at which the recommendation would reverse. Leave unknown inputs traceable and state which figures are modeled rather than booked.
