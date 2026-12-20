# SPDX-License-Identifier: MIT
# MIT License
#
# Copyright (c) 2026 Anton Konnov
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

"""Offline bridge from a grain deal snapshot to an explainable storage variance."""
import argparse
import csv
from datetime import date
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
import json
from pathlib import Path
import re
import sys

KEYS = "purchased_t moisture_in_pct moisture_out_pct cleaning_loss_pct storage_days storage_free_days rate".split()
COLUMNS = ["as_of", "deal_id", "scenario", *KEYS]
DEFAULT = Path(__file__).with_name("examples") / "11-nov.csv"


def decimal(value, name):
    if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,9})?", str(value)):
        raise ValueError(f"{name}: expected a non-negative decimal")
    return D(str(value))


def measure(row):
    weight, initial, target, loss, days, free, rate = (decimal(row[k], k) for k in KEYS)
    if not weight or not target <= initial < 100 or loss >= 100:
        raise ValueError("Check tonnage, moisture and loss percentages")
    if days % 1 or free % 1:
        raise ValueError("Expected whole days")
    clean = weight * (100 - initial) / (100 - target) * (100 - loss) / 100
    return clean, max(0, int(days - free)), rate


def unique_dict(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError(f"Duplicate key: {key}")
        result[key] = value
    return result


def single(rows, label):
    if len(rows) != 1:
        raise ValueError(f"{label}: expected one row, got {len(rows)}")
    return rows[0]


def from_snapshot(data, deal):
    """Read only the four tables needed for seller-paid, RUB tonne-day storage."""
    if data["schema_version"] != "grain-tables-v1" or data["synthetic"] is not True:
        raise ValueError("Expected a synthetic grain-tables-v1 snapshot")
    tables = data["tables"]

    def selected(name):
        return [r for r in tables[name] if r["deal_id"] == deal]

    header = single(selected("deals"), deal)
    basis = {"active": "eac", "closed": "actual"}[header["status"]]
    periods = unique_dict((r["scenario"], r) for r in selected("scenarios"))
    lots = unique_dict((r["scenario"], r) for r in selected("lots"))
    costs = unique_dict((r["scenario"], r) for r in selected("costs")
                        if r["category"] == "storage" or r["cost_id"] == "storage")
    if any(set(group) != {"plan", basis} for group in (periods, lots, costs)):
        raise ValueError("Missing or conflicting scenarios")
    rows = []
    for key in ("plan", basis):
        lot, period, fee = lots[key], periods[key], costs[key]
        if not header["lot_id"] or lot["lot_id"] != header["lot_id"]:
            raise ValueError("Lot mismatch")
        if (fee["cost_id"] != "storage" or fee["category"] != "storage"
                or fee["payer"] != "seller" or fee["currency"] != "RUB"
                or fee["vat_basis"] != "net_of_recoverable_vat"
                or fee["basis"] != "tonne_day" or decimal(fee["fx_rub"], "fx_rub") != 1
                or decimal(fee.get("multiplier", 1), "multiplier") != 1):
            raise ValueError("Unsupported storage terms")
        rows.append(dict(as_of=data["as_of"], deal_id=deal, scenario=key,
                         **{k: lot[k] for k in KEYS[:4]},
                         storage_days=period["storage_days"],
                         storage_free_days=period["storage_free_days"], rate=fee["rate"]))
    return rows


def read_rows(path, deal):
    with path.open(encoding="utf-8-sig", newline="") as src:
        if path.suffix.lower() == ".json":
            return from_snapshot(json.load(src, object_pairs_hook=unique_dict, parse_float=D), deal)
        reader = csv.DictReader(src, strict=True)
        if reader.fieldnames != COLUMNS:
            raise ValueError("Use the example CSV header or a .json snapshot")
        rows = list(reader)
        if any(None in r or None in r.values() for r in rows):
            raise ValueError("Unexpected CSV row width")
        return [r for r in rows if r["deal_id"] == deal]


def compare(rows):
    if len(rows) != 2 or len({(r["as_of"], r["deal_id"]) for r in rows}) != 1:
        raise ValueError("Select exactly one pair of scenarios on the same date")
    as_of = date.fromisoformat(rows[0]["as_of"])
    deal = rows[0]["deal_id"]
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}", deal):
        raise ValueError("Invalid deal ID")
    sides = unique_dict((r["scenario"], r) for r in rows)
    kind = "actual" if "actual" in sides else "eac"
    if set(sides) != {"plan", kind}:
        raise ValueError("Use plan plus actual or eac")
    with localcontext() as ctx:
        ctx.prec = 64
        m0, d0, r0 = measure(sides["plan"])
        m1, d1, r1 = measure(sides[kind])
        # Change one input at a time: days, then mass, then the contract rate.
        plan, current = m0*d0*r0, m1*d1*r1
        # Round only final metrics, independently, as in the web reports.
        def rub(value):
            return str(value.quantize(D("0.01"), rounding=ROUND_HALF_UP))

        return dict(deal_id=deal, as_of=as_of.isoformat(), scenario=kind,
                    plan_days=d0, current_days=d1, plan_rate=str(r0), current_rate=str(r1),
                    plan_rub=rub(plan), current_rub=rub(current), delta_rub=rub(current-plan),
                    days_rub=rub(m0*(d1-d0)*r0), mass_rub=rub((m1-m0)*d1*r0),
                    rate_rub=rub(m1*d1*(r1-r0)))


def describe(result, lang):
    ru = lang == "ru"
    def money(key):
        n = D(result[key + "_rub"])
        text = f"{n:+,.2f}" if key not in ("plan", "current") else f"{n:,.2f}"
        return text.replace(",", " ").replace(".", ",") + " ₽" if ru else text + " RUB"

    headings = {
        "plan": ("План", "Plan"),
        "current": ("Факт", "Actual") if result["scenario"] == "actual" else ("Прогноз", "Forecast"),
        "delta": ("К плану", "Variance"),
        "days": ("  Срок", "  Billable days"),
        "mass": ("  Масса", "  Clean mass"),
        "rate": ("  Ставка", "  Rate"),
    }
    stamp = date.fromisoformat(result["as_of"])
    title = f"Хранение на {stamp:%d.%m.%Y}" if ru else f"Storage as of {stamp}"
    line = "Платные дни" if ru else "Billable days"
    return "\n".join([f"{result['deal_id']} | {title}",
                      f"{line}: {result['plan_days']} -> {result['current_days']}",
                      *(f"{pair[0 if ru else 1]}: {money(k)}" for k, pair in headings.items())])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, nargs="?", default=DEFAULT)
    parser.add_argument("--deal", default="GRAIN-0008")
    parser.add_argument("--lang", choices=("ru", "en"), default="en")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        result = compare(read_rows(args.file, args.deal))
    except (ValueError, KeyError, TypeError, OSError, csv.Error, ArithmeticError, RecursionError) as err:
        parser.error(f"Cannot calculate storage: {err}")
    print(json.dumps(result, indent=2) if args.json else describe(result, args.lang))


if __name__ == "__main__":
    main()
