# Valuation and risk

Load this for instrument valuation, discounted cash flows, curve construction or financial-risk estimates. The central decision is which model and conventions fit the instrument and evidence.

## Establish the valuation contract

Identify instrument terms, cash-flow schedule, currencies, valuation and settlement dates, calendars, day-count convention, compounding and relevant optionality. State whether the requested result is a price, value, exposure, sensitivity, scenario loss or another quantity.

For market inputs, preserve observation time, publication or availability time, provider, units and adjustment conventions. For company analysis, distinguish fiscal periods, restatements and the information available at the historical decision date. The [SEC's public read APIs](https://www.sec.gov/edgar/sec-api-documentation) provide submissions and XBRL facts without authentication, but standard-fact aggregation does not replace the original filing. Respect its automated-access policy.

Choose calibration data and interpolation/extrapolation rules deliberately. Inspect fit residuals and parameter stability. A good calibration fit does not prove that the model describes unobserved regimes or future market behavior.

## Optional public-data recipe

Use direct primary APIs when they cover the question. Consider [OpenBB](https://github.com/openbq-org/OpenBB) only when a specific connector reduces repeated integration work.

Preconditions: identify the provider, required fields, available entitlement, historical coverage and compatible package version. Pin that version in an isolated project environment; do not install an entire financial stack for a single supplied file.

Actions: use the installed version's documentation, query the selected provider and preserve raw responses or an allowed content digest with parameters, retrieval time and source terms. Verify units and availability dates before calculating.

Evidence: retain the reproducible query, provider identity and a comparison with an original filing or source observation.

Limits: OpenBB does not host or grant rights to third-party data. The [V5 provider docs](https://docs.openbb.co/odp/python/extensions/providers) use provider namespaces; older examples use shared routers. The [root license inspected at commit 97d575e](https://github.com/openbq-org/OpenBB/blob/97d575ea360144bafb71e986040f27f9df5d6cef/LICENSE) is Apache-2.0, while older V4 licensing differed. Confirm the selected release and dependencies rather than applying one license or API to all versions.

## Optional numerical-engine recipe

Use [QuantLib](https://www.quantlib.org/) when its instrument and model match the task. Establish conventions and market inputs before running it. Pin the library and language binding, build the chosen instrument/curve, then compare a simple case with an independent calculation or known identity.

Depending on the model, useful checks include cash-flow reconstruction, limiting behavior, monotonicity, repricing calibration instruments and finite-difference sensitivity comparisons. Select checks that can expose a meaningful error; do not merely rerun the same implementation.

Its [inspected custom BSD-style license](https://github.com/lballabio/QuantLib/blob/ae271bd4ff35df6f96c3a0d8c42b043d26916810/LICENSE.TXT) requires retaining copyright/license/disclaimer notices in source and binary distributions and restricts endorsement using contributor names. Review applicable component and binding terms when distributing.

Deliver values with conventions, calibration evidence and sensitivity to material inputs. Model output is conditional on those assumptions; using a maintained library does not establish investment suitability, regulatory acceptance or a trading opportunity.
