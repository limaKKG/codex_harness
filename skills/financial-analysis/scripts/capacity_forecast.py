import argparse
from decimal import Decimal
import json
from pathlib import Path
import re


NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]{1,3})?")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def units(value, field):
    if type(value) is not int or value < 0:
        raise ValueError(f"{field} must be a nonnegative integer")
    return value


def number(value, field="number"):
    if type(value) not in (int, str, Decimal):
        raise ValueError(f"{field} must be an amount")
    raw = str(value)
    if len(raw) > 128 or not NUMBER.fullmatch(raw):
        raise ValueError(f"{field} must use decimal numeric syntax")
    decimal = Decimal(raw)
    if abs(decimal.as_tuple().exponent) > 100 or abs(decimal.adjusted()) > 100:
        raise ValueError(f"{field} exceeds the supported numeric range")
    return decimal


def amount(value, places, field):
    decimal = number(value, field)
    if decimal < 0:
        raise ValueError(f"{field} must be nonnegative")
    numerator, denominator = decimal.as_integer_ratio()
    result, remainder = divmod(numerator * 10**places, denominator)
    if remainder:
        raise ValueError(f"{field} exceeds the declared currency precision")
    return result


def format_amount(amount, places):
    if places == 0:
        return str(amount)
    whole, rest = divmod(abs(amount), 10**places)
    return f"{'-' if amount < 0 else ''}{whole}.{rest:0{places}d}"


def forecast(months, opening, costs, places, at_capacity=False):
    price, variable, launch, fixed = costs
    paid_months, active = 0, opening
    rows = []
    for month, (demand, capacity, departures) in enumerate(months, 1):
        if departures > active:
            raise ValueError(f"month {month} departures exceed the opening active units")
        eligible = capacity if at_capacity else demand
        starts = min(eligible, capacity)
        closing = active - departures + starts
        paid_months += closing
        rows.append({
            "month": month, "opening_active": active, "demand": eligible, "capacity": capacity,
            "departures": departures, "starts": starts, "unserved": eligible - starts,
            "ending_active": closing, "paid_unit_months": closing,
            "revenue": format_amount(price * closing, places),
        })
        active = closing
    fixed_total = launch + fixed * len(months)
    variable_total = variable * paid_months
    revenue = price * paid_months
    outlay = variable_total + fixed_total
    threshold = (outlay + paid_months - 1) // paid_months if paid_months else None
    return {
        "months": rows, "paid_unit_months": paid_months,
        "revenue": format_amount(revenue, places),
        "variable_cost": format_amount(variable_total, places),
        "fixed_and_launch_cost": format_amount(fixed_total, places),
        "contribution": format_amount(revenue - variable_total, places),
        "operating_result": format_amount(revenue - outlay, places),
        "exit_monthly_run_rate": format_amount(active * price, places),
        "exit_annual_run_rate": format_amount(active * price * 12, places),
        "break_even_price": format_amount(threshold, places) if threshold is not None else None,
    }


def analyze(data):
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")
    currency = data.get("currency")
    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        raise ValueError("currency must be a three-letter uppercase code")
    places = units(data.get("minor_places", 2), "minor_places")
    if places > 18:
        raise ValueError("minor_places must be between 0 and 18")
    costs = tuple(
        amount(data.get(field), places, field)
        for field in ("price", "variable_cost", "launch_cost", "monthly_fixed_cost")
    )
    opening = units(data.get("opening_active", 0), "opening_active")
    months = data.get("months")
    if not isinstance(months, list) or not months or any(not isinstance(month, dict) for month in months):
        raise ValueError("months must be a nonempty list of objects")
    inputs = [
        (units(month.get("demand"), "demand"), units(month.get("capacity"), "capacity"),
         units(month.get("departures", 0), "departures"))
        for month in months
    ]
    return {
        "currency": currency,
        "base": forecast(inputs, opening, costs, places),
        "capacity_ceiling": forecast(inputs, opening, costs, places, at_capacity=True),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(
            args.input.read_text(), parse_float=number, parse_constant=number,
            object_pairs_hook=unique_object,
        )
        print(json.dumps(analyze(data), indent=2))
    except (OSError, ValueError, ArithmeticError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
