# Quantix Calculation Methodology

## 1. Purpose

PMGate Quantix performs reproducible calculations using explicit
input contracts, versioned methods, exact rational arithmetic
and deterministic calculation records.

Quantix supports calculation review and evidence preparation.
It does not independently establish the accuracy of source
inputs or authorize operational decisions.

## 2. Numerical policy

The current numerical policy is `rational-12dp-v1`.

- Decimal inputs are represented as exact rational numbers.
- Calculations preserve exact numerator and denominator values.
- Display values are rounded to 12 decimal places using
  round-half-even.
- Unnecessary trailing decimal zeros are removed.
- Display rounding does not replace the underlying exact result.
- Inventory ceiling operations use the exact calculated value.

## 3. Supported calculation methods

| Method | Current version |
|---|---|
| units.convert | 1.0.1-draft |
| inventory.reorder-point.simple | 1.0.0-draft |
| manufacturing.material-yield.simple | 1.0.0-draft |
| manufacturing.oee.standard-components | 1.0.0-draft |
| finance.roi.simple | 1.0.0-draft |
| finance.payback.constant-savings | 1.0.0-draft |

### 3.1 Unit conversion

Quantix converts quantities using exact scale factors and,
where applicable, temperature offsets.

Canonical value = Input value * Source scale + Source offset

Converted value = (Canonical value - Target offset) / Target scale

Supported quantity categories:

- Mass: kg, g
- Length: m, cm
- Time: min, h, day, week
- Energy: kWh, MWh
- Absolute temperature: K, degC, degF
- Temperature interval: deltaC, deltaF

Incompatible measurement dimensions are rejected.
Absolute temperatures below absolute zero are rejected.
Absolute temperatures and temperature intervals are treated
as distinct quantity categories.

Example:

2 kg = 2000 g, exact fraction 2000/1.

Current reference:

https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors

Legacy version 1.0.0-draft retains its original source reference:

https://www.nist.gov/pml/owm/si-units-temperature

The version 1.0.1-draft update changes provenance, not the
conversion mathematics or supported measurement units.

### 3.2 Inventory reorder point

Raw reorder point = Demand during lead time + Safety stock

Demand during lead time = Demand rate * Lead time

Demand and lead time are normalized to compatible time units.
The operating reorder point is either the exact raw value or
its mathematical ceiling, depending on the requested policy.

Demand, lead time and safety stock must be nonnegative.
Demand and stock units must match.

Uncertain demand representativeness produces a qualified result.

Example:

5 items/day * 3 days + 2 items = 17 items.

Recorded source:

https://github.com/jeremylongworth-source/AgentLogistics/blob/509e6cf0429c5a2c2ae74a4043fea4e90d2386ee/shared/formulas/reorder-point.md

This method does not independently estimate safety stock,
forecast demand or authorize purchase orders.

### 3.3 Material mass yield

Recorded research identifier:

`research:APP-003:material-mass-yield`

Yield ratio = Output mass / Input mass

Both masses are normalized to kilograms before calculation.
Supported input and output units are kilograms and grams.

Input mass must be strictly positive.
Output mass must be nonnegative.

Output mass greater than input mass produces a qualified
result with diagnostic `YIELD_ABOVE_INPUT`.

Example:

80 kg / 100 kg = 0.8, exact fraction 4/5.

The operator is responsible for defining a consistent process
boundary and measurement basis.

Added material, moisture changes, chemical reactions and
measurement uncertainty may affect interpretation.

This simplified calculation is not a complete mass balance.

This section publicly documents the implemented method
associated with the recorded research identifier. It does not
replace the original identifier in historical records.

### 3.4 Overall equipment effectiveness

Recorded research identifier:

`research:APP-003:OEE-components`

Runtime = Planned production time - Downtime

Availability = Runtime / Planned production time

Performance = Total count / (Ideal production rate * Runtime)

Quality = Good count / Total count

OEE = Availability * Performance * Quality

Time is expressed in minutes and ideal production rate in
pieces per minute. Good count uses a first-pass basis.

Validation requirements:

- Planned production time must be positive.
- Downtime must be nonnegative.
- Runtime must be nonnegative.
- Ideal production rate must be positive.
- Production counts must be whole numbers.
- Good count must not exceed total count.
- Production with zero runtime is invalid.

Zero runtime or zero total production blocks the composite
calculation when the required components are undefined.

Performance above 1 produces a qualified result rather than
silently capping the calculated value.

Example:

Availability = 0.90
Performance = 0.95
Quality = 0.98

OEE = 0.8379, exact fraction 8379/10000.

Supplemental public reference:

https://www.oee.com/calculating-oee/

The supplemental reference supports the general component
formulas. Quantix-specific input validation and diagnostic
policies are defined by the application implementation.

This method is not a claim of formal ISO certification.

### 3.5 Simple return on investment

ROI = Net horizon gain / Initial investment

Initial investment must be strictly positive.
Investment and gain currencies must match.

The request records the horizon, dollar basis and tax basis.
Negative net gains are supported.

Example:

2500 CAD / 10000 CAD = 0.25, exact fraction 1/4.

This is a simple undiscounted return, not an annualized
return, net present value or internal rate of return.

Recorded source:

https://github.com/jeremylongworth-source/AgentSustain/blob/81906e2b3bf33f00d61e491323f557c50d1f3fb6/docs/finance-contract.md

### 3.6 Constant-savings payback period

Payback years = Initial investment / Annual net savings

Initial investment and study horizon must be positive.
Investment and savings currencies must match.

Nonpositive annual net savings produce a blocked result.
Payback beyond the study horizon produces a qualified result.

Example:

12000 CAD / 3000 CAD per year = 4 years.

This method assumes constant annual net savings and does
not account for discounting or variable future cash flows.

Recorded source:

https://github.com/jeremylongworth-source/AgentSustain/blob/81906e2b3bf33f00d61e491323f557c50d1f3fb6/docs/finance-contract.md

## 4. Calculation classifications

| Status | Meaning |
|---|---|
| success | Calculation completed without a method qualification |
| qualified | Result produced with an important diagnostic |
| blocked | Required mathematical result is unavailable |
| invalid | Inputs violate a supported calculation condition |

A reproducible record may contain any of these classifications.

Successful record verification does not change an invalid,
blocked or qualified calculation into a successful one.

Calculation records do not authorize downstream execution.

## 5. Record integrity and reproducibility

Quantix records include:

- Original calculation request.
- Method identifier and version.
- Method descriptor digest.
- Numerical policy.
- Normalized inputs.
- Exact and displayed results.
- Calculation classification and diagnostics.
- Recorded source references.
- Calculation SHA-256.
- Record SHA-256.

Verification replays the original calculation request and
compares the reproduced record with the supplied record.

SHA-256 digests use deterministic JSON serialization with
sorted keys, compact separators and ASCII escaping.

Record verification establishes reproducibility under the
supported method implementation.

It does not establish author identity, factual correctness,
source authenticity, legal admissibility or protection against
replacement of an entire record with another internally
consistent calculation.

## 6. Backward compatibility

Historical source references and method versions must not be
silently rewritten.

Unit conversion version 1.0.0-draft remains supported for
historical requests and record replay.

New desktop unit conversions default to version 1.0.1-draft.

The remaining five calculation methods retain their original
versions and calculation contracts.

Supplemental documentation does not change the recorded
source identifiers or digests of existing records.

## 7. Ecosystem interoperability

PMGate Flux can export validated inventory calculation
requests for Quantix.

Flux mapping verification, quarantine handling and explicit
operator authorization remain distinct from Quantix
calculation verification.

Quantix reproduces the supplied calculation request.
It does not independently audit the full upstream data
lineage or authorize inventory execution.

Calculation records and associated lineage artifacts should
be retained together when end-to-end traceability is needed.

## 8. Scope and limitations

Quantix is a reproducible calculation and review tool.

Operators remain responsible for selecting appropriate methods,
validating measurements, confirming assumptions and obtaining
any required professional or operational approvals.

The APP-003 identifiers refer to historical project research.
The methodology sections above describe the implemented
calculation contracts, rather than claiming independent
verification of the original research archive.
