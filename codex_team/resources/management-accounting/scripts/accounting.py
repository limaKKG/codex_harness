import argparse
from collections import defaultdict
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
import re


NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,3})?")


KINDS = (
    "revenue", "variable_cogs", "fixed_cogs", "variable_expense",
    "direct_fixed_expense", "shared_expense",
)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def identifier(value, field):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{field} must be a nonempty string without surrounding whitespace")
    return value


def number(value, field="number"):
    if type(value) not in (int, str, Decimal):
        raise ValueError(f"{field} must be a number")
    raw = str(value)
    if len(raw) > 128 or not NUMBER.fullmatch(raw):
        raise ValueError(f"{field} must use decimal numeric syntax")
    decimal = Decimal(raw)
    if abs(decimal.as_tuple().exponent) > 100 or abs(decimal.adjusted()) > 100:
        raise ValueError(f"{field} exceeds the supported numeric range")
    return decimal


def minor_amount(value, places):
    numerator, denominator = number(value, "amount").as_integer_ratio()
    result, remainder = divmod(numerator * 10**places, denominator)
    if remainder:
        raise ValueError(f"amount {value!r} exceeds the declared precision")
    return result


def format_amount(amount, places):
    if places == 0:
        return str(amount)
    whole, rest = divmod(abs(amount), 10**places)
    return f"{'-' if amount < 0 else ''}{whole}.{rest:0{places}d}"


def list_field(data, field, default=None):
    value = data.get(field, default)
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise ValueError(f"{field} must be a list of objects")
    return value


def normalized_rows(data, field, places):
    rows = []
    for row in list_field(data, field):
        key = identifier(row.get("id"), f"{field} row id")
        for dimension in ("currency", "scope"):
            if dimension in row and row[dimension] != data.get(dimension):
                raise ValueError(f"{field} {key!r} has a different {dimension}")
        rows.append((key, minor_amount(row.get("amount"), places), row))
    return rows


def indexed(rows):
    by_id = defaultdict(list)
    for key, amount, _ in rows:
        by_id[key].append(amount)
    return by_id


def duplicates(rows):
    return {key: len(rows[key]) for key in sorted(rows) if len(rows[key]) > 1}


def reconcile(data, places):
    expected = indexed(normalized_rows(data, "expected", places))
    observed = indexed(normalized_rows(data, "observed", places))
    missing = sorted(expected.keys() - observed.keys())
    unexpected = sorted(observed.keys() - expected.keys())
    duplicate_expected = duplicates(expected)
    duplicate_observed = duplicates(observed)
    mismatches = []
    for key in sorted(expected.keys() & observed.keys()):
        left, right = expected[key], observed[key]
        if len(left) == len(right) == 1 and left[0] != right[0]:
            mismatches.append({
                "id": key, "expected": format_amount(left[0], places),
                "observed": format_amount(right[0], places),
            })
    breaks = any((missing, unexpected, duplicate_expected, duplicate_observed, mismatches))
    return {
        "status": "unmatched" if breaks else "matched" if expected else "no_evidence",
        "expected_rows": sum(map(len, expected.values())),
        "observed_rows": sum(map(len, observed.values())),
        "expected_total": format_amount(sum(map(sum, expected.values())), places),
        "observed_total": format_amount(sum(map(sum, observed.values())), places),
        "missing": missing, "unexpected": unexpected,
        "duplicate_expected": duplicate_expected, "duplicate_observed": duplicate_observed,
        "amount_mismatches": mismatches,
    }


def allocation_drivers(data, pools, products):
    drivers = {}
    for row in list_field(data, "allocations", []):
        pool = identifier(row.get("pool"), "allocation pool")
        if pool in drivers or pool not in pools:
            raise ValueError(f"duplicate or unknown allocation pool {pool!r}")
        units = row.get("units")
        if not isinstance(units, dict) or units.keys() != products.keys():
            raise ValueError(f"allocation {pool!r} must supply measured units for every product")
        weights = {product: Fraction(number(weight, "driver units")) for product, weight in units.items()}
        if any(weight < 0 for weight in weights.values()):
            raise ValueError(f"negative driver units for pool {pool!r}")
        drivers[pool] = weights
    return drivers


def distribute(amount, weights):
    total = sum(weights.values())
    shares = {product: abs(amount) * weight / total for product, weight in weights.items()}
    rounded = {product: int(share) for product, share in shares.items()}
    remainder = abs(amount) - sum(rounded.values())
    ranked = sorted(shares, key=lambda product: (rounded[product] - shares[product], product))
    for product in ranked[:remainder]:
        rounded[product] += 1
    return {product: minor if amount >= 0 else -minor for product, minor in rounded.items()}


def statement(amounts, allocated, places):
    revenue = amounts["revenue"]
    gross = revenue - amounts["variable_cogs"] - amounts["fixed_cogs"]
    contribution = revenue - amounts["variable_cogs"] - amounts["variable_expense"]
    direct_result = gross - amounts["variable_expense"] - amounts["direct_fixed_expense"]
    values = {kind: amounts[kind] for kind in KINDS if kind != "shared_expense"}
    values.update(
        gross_profit=gross, contribution=contribution, result_before_allocation=direct_result,
        shared_expense=allocated, operating_result=direct_result - allocated,
    )
    return {key: format_amount(value, places) for key, value in values.items()}


def actuals(data, places):
    rows = normalized_rows(data, "entries", places)
    if not rows:
        raise ValueError("entries must contain classified ledger lines")
    repeated = duplicates(indexed(rows))
    if repeated:
        raise ValueError(f"duplicate entry IDs: {', '.join(repeated)}")

    products = defaultdict(lambda: defaultdict(int))
    unassigned, totals, pools = defaultdict(int), defaultdict(int), defaultdict(int)
    for key, amount, row in rows:
        kind = row.get("kind")
        if kind not in KINDS:
            raise ValueError(f"entry {key!r} has an unknown kind")
        totals[kind] += amount
        if kind == "shared_expense":
            if row.get("product") is not None:
                raise ValueError(f"shared expense {key!r} must use a pool")
            pools[identifier(row.get("pool"), "entry pool")] += amount
        else:
            if "product" not in row or "pool" in row:
                raise ValueError(f"entry {key!r} needs a product or explicit null")
            product = row["product"]
            target = unassigned if product is None else products[identifier(product, "product")]
            target[kind] += amount

    drivers = allocation_drivers(data, pools, products)
    allocated, unallocated, bridge = defaultdict(int), {}, {}
    for pool, amount in sorted(pools.items()):
        weights = drivers.get(pool, {})
        shares = distribute(amount, weights) if sum(weights.values()) else {}
        for product, share in shares.items():
            allocated[product] += share
        bridge[pool] = {
            "pool_amount": format_amount(amount, places),
            "driver_units": {product: str(weight) for product, weight in weights.items()},
            "shares": {product: format_amount(share, places) for product, share in shares.items()},
        }
        if not shares:
            unallocated[pool] = format_amount(amount, places)
    return {
        "entry_count": len(rows),
        "products": {
            product: statement(amounts, allocated[product], places)
            for product, amounts in sorted(products.items())
        },
        "unassigned_direct": statement(unassigned, 0, places),
        "shared_allocations": bridge,
        "unallocated_shared": unallocated,
        "total": statement(totals, totals["shared_expense"], places),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("reconcile", "actuals"))
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(
            args.input.read_text(), parse_float=number, parse_constant=number,
            object_pairs_hook=unique_object,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be a JSON object")
        currency = data.get("currency")
        if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
            raise ValueError("currency must be a three-letter uppercase code")
        if "scope" in data:
            identifier(data["scope"], "scope")
        places = data.get("minor_places", 2)
        if type(places) is not int or not 0 <= places <= 18:
            raise ValueError("minor_places must be an integer between 0 and 18")
        result = reconcile(data, places) if args.mode == "reconcile" else actuals(data, places)
        report = {"currency": currency, "minor_places": places, **result}
        if "scope" in data:
            report["scope"] = data["scope"]
        print(json.dumps(report, indent=2, sort_keys=True))
    except (OSError, ValueError, ArithmeticError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
