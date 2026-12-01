"""Run a versioned CalcBench calculation from a JSON request."""

import argparse
from decimal import Decimal, localcontext, ROUND_HALF_EVEN
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import sys

SCHEMA = "0.2.0"
VERSION = "1.0.0-draft"
CONVERT_VERSION = "1.0.1-draft"
CONVERT_SOURCE = "https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors"
POLICY = "rational-12dp-v1"
DECIMAL = r"^-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,9})?$"
TOKEN = r"^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,79}$"
TIME = {"min": 60, "h": 3600, "day": 86400, "week": 604800}
UNITS = {name: ("time", scale, 0) for name, scale in TIME.items()}
UNITS.update({
    "kg": ("mass", 1, 0), "g": ("mass", Fraction(1, 1000), 0),
    "m": ("length", 1, 0), "cm": ("length", Fraction(1, 100), 0),
    "kWh": ("energy", 1, 0), "MWh": ("energy", 1000, 0),
    "K": ("absolute_temperature", 1, 0),
    "degC": ("absolute_temperature", 1, Fraction("273.15")),
    "degF": ("absolute_temperature", Fraction(5, 9), Fraction("273.15") - Fraction(160, 9)),
    "deltaC": ("temperature_interval", 1, 0), "deltaF": ("temperature_interval", Fraction(5, 9), 0),
})
CONVERT = "units.convert"
ROP = "inventory.reorder-point.simple"
YIELD = "manufacturing.material-yield.simple"
OEE = "manufacturing.oee.standard-components"
ROI = "finance.roi.simple"
PAYBACK = "finance.payback.constant-savings"
FINANCE_SOURCE = "https://github.com/jeremylongworth-source/AgentSustain/blob/81906e2b3bf33f00d61e491323f557c50d1f3fb6/docs/finance-contract.md"
FINANCE_FIELDS = {"investment": "dec", "currency": "currency",
                  "dollar_basis": ["real", "nominal"], "tax_basis": ["pre_tax", "after_tax"]}
METHODS = {
    CONVERT: ({"value": "dec", "from": "token", "to": "token"},
              "https://www.nist.gov/pml/owm/si-units-temperature"),
    ROP: ({"demand": "dec", "demand_time": "time", "lead": "dec", "lead_time": "time",
           "safety_stock": "dec", "demand_unit": "token", "stock_unit": "token",
           "rounding": ["none", "ceiling"], "item_scope": "token",
           "demand_basis": ["representative", "uncertain"]},
          "https://github.com/jeremylongworth-source/AgentLogistics/blob/509e6cf0429c5a2c2ae74a4043fea4e90d2386ee/shared/formulas/reorder-point.md"),
    YIELD: ({"input_mass": "dec", "output_mass": "dec", "input_unit": ["kg", "g"],
             "output_unit": ["kg", "g"], "basis": "token"},
            "research:APP-003:material-mass-yield"),
    OEE: ({"planned_minutes": "dec", "downtime_minutes": "dec", "ideal_pieces_per_minute": "dec",
           "total_count": "dec", "good_count": "dec", "time_basis": "token",
           "count_basis": ["first-pass"]}, "research:APP-003:OEE-components"),
    ROI: ({**FINANCE_FIELDS, "net_horizon_gain": "dec", "gain_currency": "currency",
           "horizon": "token"}, FINANCE_SOURCE),
    PAYBACK: ({**FINANCE_FIELDS, "annual_net_savings": "dec", "savings_currency": "currency",
               "horizon_years": "dec", "savings_basis": ["constant_annual_net"]}, FINANCE_SOURCE),
}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("DUPLICATE_KEY")
        result[key] = value
    return result


def digest(value):
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return hashlib.sha256(data).hexdigest()


def exact(value):
    return {"n": str(value.numerator), "d": str(value.denominator)}


def quantity(value, unit):
    with localcontext() as context:
        context.prec = 100
        displayed = (Decimal(value.numerator) / Decimal(value.denominator)).quantize(
            Decimal("0.000000000001"), rounding=ROUND_HALF_EVEN)
    text = format(displayed, "f").rstrip("0").rstrip(".")
    return {"exact": exact(value), "display_decimal": "0" if displayed == 0 else text, "unit": unit}


def field_spec(kind):
    if isinstance(kind, list):
        return {"enum": kind}
    if kind == "time":
        return {"enum": list(TIME)}
    return {"type": "string", "pattern": {"dec": DECIMAL, "token": TOKEN,
                                         "currency": "^[A-Z]{3}$"}[kind]}


def method_descriptor(method, version=None):
    fields, source = METHODS[method]

    if version is None:
        version = CONVERT_VERSION if method == CONVERT else VERSION

    if method == CONVERT and version == CONVERT_VERSION:
        source = CONVERT_SOURCE
    elif version != VERSION:
        raise ValueError("UNSUPPORTED_VERSION")

    return {"method": method, "version": version, "numeric_policy": POLICY,
            "fields": {key: field_spec(kind) for key, kind in fields.items()}, "source": source}


def calculate(request):
    if not isinstance(request, dict) or set(request) != {"schema_version", "method", "method_version", "inputs"}:
        raise ValueError("INVALID_REQUEST")
    version = request["method_version"]
    if request["schema_version"] != SCHEMA or version not in (VERSION, CONVERT_VERSION):
        raise ValueError("UNSUPPORTED_VERSION")
    method, inputs = request["method"], request["inputs"]
    if not isinstance(method, str) or method not in METHODS:
        raise ValueError("UNSUPPORTED_METHOD")
    if method != CONVERT and version != VERSION:
        raise ValueError("UNSUPPORTED_VERSION")
    fields, _ = METHODS[method]
    if not isinstance(inputs, dict) or set(fields) != set(inputs):
        raise ValueError("INVALID_INPUT_FIELDS")
    descriptor = method_descriptor(method, version)
    numbers = {}
    for key, spec in descriptor["fields"].items():
        value = inputs[key]
        if not isinstance(value, str) or not (
            value in spec["enum"] if "enum" in spec else re.fullmatch(spec["pattern"], value)
        ):
            raise ValueError(f"INVALID_INPUT:{key}")
        if fields[key] == "dec":
            numbers[key] = Fraction(value)
    normalized = {key: exact(numbers[key]) if key in numbers else value for key, value in inputs.items()}
    results, diagnostics = {}, []
    status = "success"
    try:
        if method == CONVERT:
            start, target = inputs["from"], inputs["to"]
            if start not in UNITS or target not in UNITS:
                raise ArithmeticError("UNKNOWN_UNIT")
            kind, scale, offset = UNITS[start]
            target_kind, divisor, target_offset = UNITS[target]
            if kind != target_kind:
                raise ArithmeticError("UNIT_DIMENSION_MISMATCH")
            canonical = numbers["value"] * scale + offset
            if kind == "absolute_temperature" and canonical < 0:
                raise ArithmeticError("BELOW_ABSOLUTE_ZERO")
            normalized = {"quantity_kind": kind, "canonical_value": exact(canonical), "target_unit": target}
            results["converted"] = quantity((canonical - target_offset) / divisor, target)
        elif method == YIELD:
            if numbers["input_mass"] <= 0 or numbers["output_mass"] < 0:
                raise ArithmeticError("INVALID_MASS")
            input_mass = numbers["input_mass"] * UNITS[inputs["input_unit"]][1]
            output_mass = numbers["output_mass"] * UNITS[inputs["output_unit"]][1]
            normalized = {"input_kg": exact(input_mass), "output_kg": exact(output_mass),
                          "basis": inputs["basis"]}
            results["yield"] = quantity(output_mass / input_mass, "ratio")
            if output_mass > input_mass:
                status, diagnostics = "qualified", ["YIELD_ABOVE_INPUT"]
        elif method == OEE:
            planned, downtime, rate, total, good = (
                numbers[key] for key in ("planned_minutes", "downtime_minutes",
                                         "ideal_pieces_per_minute", "total_count", "good_count")
            )
            runtime = planned - downtime
            if (planned <= 0 or downtime < 0 or runtime < 0 or rate <= 0
                    or not 0 <= good <= total or total.denominator != 1 or good.denominator != 1):
                raise ArithmeticError("INVALID_OEE_INPUT")
            if runtime == 0 and total > 0:
                raise ArithmeticError("PRODUCTION_WITH_ZERO_RUNTIME")
            if runtime == 0 or total == 0:
                status, diagnostics = "blocked", ["OEE_COMPONENT_UNDEFINED"]
            else:
                availability = runtime / planned
                performance = total / (rate * runtime)
                quality = good / total
                results = {key: quantity(value, "ratio") for key, value in (
                    ("availability", availability), ("performance", performance),
                    ("quality", quality), ("oee", availability * performance * quality),
                )}
                if performance > 1:
                    status, diagnostics = "qualified", ["PERFORMANCE_ABOVE_IDEAL"]
        elif method in (ROI, PAYBACK):
            currency_key = "gain_currency" if method == ROI else "savings_currency"
            if inputs["currency"] != inputs[currency_key]:
                raise ArithmeticError("CURRENCY_MISMATCH")
            investment = numbers["investment"]
            if investment <= 0:
                raise ArithmeticError("NONPOSITIVE_INVESTMENT")
            if method == ROI:
                results["roi"] = quantity(numbers["net_horizon_gain"] / investment, "ratio")
            else:
                horizon, savings = numbers["horizon_years"], numbers["annual_net_savings"]
                if horizon <= 0:
                    raise ArithmeticError("INVALID_HORIZON")
                if savings <= 0:
                    status, diagnostics = "blocked", ["NO_POSITIVE_PAYBACK"]
                else:
                    payback = investment / savings
                    results["payback"] = quantity(payback, "year")
                    if payback > horizon:
                        status, diagnostics = "qualified", ["BEYOND_STUDY_HORIZON"]
        else:
            if min(numbers.values()) < 0:
                raise ArithmeticError("NEGATIVE_INPUT")
            unit = inputs["stock_unit"]
            if inputs["demand_unit"] != unit:
                raise ArithmeticError("INVENTORY_UNIT_MISMATCH")
            rate = numbers["demand"] / TIME[inputs["demand_time"]]
            lead = numbers["lead"] * TIME[inputs["lead_time"]]
            stock = numbers["safety_stock"]
            during = rate * lead
            raw = during + stock
            operating = Fraction(raw.__ceil__()) if inputs["rounding"] == "ceiling" else raw
            normalized = {"demand_per_second": exact(rate), "lead_seconds": exact(lead),
                          "stock": exact(stock), "inventory_unit": unit,
                          **{key: inputs[key] for key in ("rounding", "item_scope", "demand_basis")}}
            results = {key: quantity(value, unit) for key, value in
                       (("demand_during_lead", during), ("raw", raw), ("operating", operating))}
            if inputs["demand_basis"] == "uncertain":
                status, diagnostics = "qualified", ["DEMAND_REPRESENTATIVENESS"]
    except ArithmeticError as error:
        status, diagnostics = "invalid", [str(error)]
    calculation = {"method": method, "method_version": version, "method_digest": digest(descriptor),
                   "numeric_policy": POLICY, "normalized_inputs": normalized, "status": status,
                   "results": results, "diagnostics": diagnostics, "source_refs": [descriptor["source"]],
                   "execution_allowed": False}
    record = {"schema_version": SCHEMA, "request": request, "calculation": calculation,
              "calculation_sha256": digest(calculation)}
    return {**record, "record_sha256": digest(record)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("calculate").add_argument("request", type=Path)
    commands.add_parser("verify", help="Replay and compare a saved calculation record").add_argument(
        "record", type=Path)
    commands.add_parser("methods", help="List supported methods and input contracts")
    args = parser.parse_args()
    if args.command == "methods":
        methods = []
        for method in sorted(METHODS):
            descriptor = method_descriptor(method)
            methods.append({**descriptor, "method_digest": digest(descriptor)})
        print(json.dumps({"schema_version": SCHEMA, "methods": methods},
                         sort_keys=True, separators=(",", ":")))
        return 0
    try:
        verifying = args.command == "verify"
        path, limit = (args.record, 1048576) if verifying else (args.request, 65536)
        with path.open("rb") as stream:
            raw = stream.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("RECORD_TOO_LARGE" if verifying else "REQUEST_TOO_LARGE")
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        if verifying:
            if not isinstance(document, dict) or "request" not in document:
                raise ValueError("INVALID_RECORD")
            record = calculate(document["request"])
            if digest(record) != digest(document):
                raise ValueError("RECORD_REPLAY_MISMATCH")
            print(json.dumps({"status": "matched", "record_sha256": record["record_sha256"],
                              "calculation_status": record["calculation"]["status"]}, sort_keys=True))
            return 0
        record = calculate(document)
    except (OSError, ValueError, RecursionError) as error:
        print(json.dumps({"error": str(error)}))
        return 2
    print(json.dumps(record, sort_keys=True, separators=(",", ":")))
    return 2 if record["calculation"]["status"] == "invalid" else 0


if __name__ == "__main__":
    sys.exit(main())
