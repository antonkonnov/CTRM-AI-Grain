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

"""Reconcile synthetic Deals CSV exports offline. Python 3.10+, no third-party packages."""
import argparse
import csv
from datetime import datetime
from decimal import Decimal as D, ROUND_HALF_UP, localcontext
import io
import json
from pathlib import Path
import re
import sys

HEADERS = {
    "Deals": ("Snapshot", "Synthetic data", "Selection", "Filters",
              "Deal;Deal manager;Reporting basis;Revenue, RUB;Costs, RUB;Margin, RUB;"
              "Planned margin, RUB;Variance from plan, RUB;Tonnes",
              {"Actual": "actual", "EAC forecast": "eac"}),
    "Сделки": ("Срез", "Синтетические данные", "Выборка", "Фильтры",
               "Сделка;Менеджер;Сценарий;Выручка, ₽;Затраты, ₽;Маржа, ₽;План маржи, ₽;К плану, ₽;Тонны",
               {"Факт": "actual", "Прогноз EAC": "eac"}),
}
CENT = D("0.01")


def rounded(value):
    return str(value.quantize(CENT, rounding=ROUND_HALF_UP))


def parse(text):
    rows = csv.reader(io.StringIO(text.removeprefix("\ufeff")), delimiter=";", strict=True)
    meta, selection, filters = (next(rows, []) for _ in range(3))
    if len(meta) != 4 or meta[0] not in HEADERS:
        raise ValueError("Deals CSV / Требуется CSV из раздела «Сделки»")
    stamp, synthetic, group, scope, fields, labels = HEADERS[meta[0]]
    if meta[1] != stamp or meta[3] != synthetic or not re.fullmatch(r"\d{2}\.\d{2}\.\d{4}", meta[2]):
        raise ValueError("Snapshot / Проверьте срез и отметку о синтетических данных")
    try:
        date = datetime.strptime(meta[2], "%d.%m.%Y").date()
    except ValueError:
        raise ValueError("Invalid snapshot date / Неверная дата среза") from None
    count_label = "Сделок" if meta[0] == "Сделки" else "Deals"
    if (len(selection) != 4 or selection[0] != group or selection[2] != count_label
            or not re.fullmatch(r"[1-9]\d{0,5}", selection[3])
            or len(filters) != 2 or filters[0] != scope or next(rows, None) != []
            or next(rows, []) != fields.split(";")):
        raise ValueError("Export header or empty selection / Проверьте шапку и число сделок")
    seen = set()
    groups = {}
    errors = []
    for row in rows:
        if len(row) != 9 or not re.fullmatch(r"GRAIN-\d{4}", row[0]) or row[2] not in labels:
            raise ValueError(f"Invalid row / Неверная строка: {rows.line_num}")
        key = row[0]
        if key in seen:
            raise ValueError(f"{key}: duplicate / повтор сделки")
        seen.add(key)
        if not all(re.fullmatch(r"-?\d{1,20}(?:\.\d{1,32})?", cell) for cell in row[3:]):
            raise ValueError(f"{key}: invalid number / проверьте числовые поля")
        revenue, costs, margin, plan, delta, tonnes = map(D, row[3:])
        if tonnes <= 0:
            raise ValueError(f"{key}: tonnes must be positive / тоннаж должен быть больше нуля")
        for field, difference in (("margin / маржа", margin - (revenue - costs)),
                                  ("variance / отклонение", delta - (margin - plan))):
            if abs(difference) > CENT:
                errors.append(f"{key}: {field}: {rounded(difference)} RUB")
        groups.setdefault(labels[row[2]], []).append((key, tonnes, plan, margin, delta))
    if len(seen) != int(selection[3]):
        raise ValueError(f"Count / Указано: {selection[3]}, найдено: {len(seen)}")
    if errors:
        raise ValueError("CSV minus calculation / В отчёте минус расчёт:\n" + "\n".join(errors))
    return date, groups


def reconcile(text):
    with localcontext() as ctx:
        ctx.prec = 64
        date, groups = parse(text)
        result = {"as_of": date.isoformat(), "groups": {}}
        for basis in ("actual", "eac"):
            if basis not in groups:
                continue
            rows = groups[basis]
            tonnes = sum(r[1] for r in rows)
            plan = sum(r[2] for r in rows)
            margin = sum(r[3] for r in rows)
            worst = min(rows, key=lambda r: (r[3] - r[2], r[0]))
            result["groups"][basis] = {
                "count": len(rows), "tonnes": rounded(tonnes),
                "plan_rub": rounded(plan), "margin_rub": rounded(margin),
                "delta_rub": rounded(margin - plan), "rub_per_t": rounded(margin / tonnes),
                "worst_id": worst[0], "worst_delta_rub": rounded(worst[3] - worst[2]),
            }
        return result


def display(result, ru):
    def fmt(number):
        value = f"{D(number):,.2f}"
        return value.replace(",", " ").replace(".", ",") if ru else value

    date = datetime.fromisoformat(result["as_of"]).strftime("%d.%m.%Y")
    print(("Срез " if ru else "Snapshot ") + date)
    for basis, g in result["groups"].items():
        label = ("Факт" if ru else "Actual") if basis == "actual" else (
            "Прогноз до завершения" if ru else "Forecast at completion")
        count = "Сделок" if ru else "Deals"
        print(f"\n{label} · {count}: {g['count']} · {fmt(g['tonnes'])} {'т' if ru else 't'}")
        for name, field in (("План маржи" if ru else "Planned margin", "plan_rub"),
                            ("Маржа" if ru else "Margin", "margin_rub"),
                            ("К плану" if ru else "Variance", "delta_rub"),
                            ("Маржа на тонну" if ru else "Margin per tonne", "rub_per_t")):
            print(f"{name}: {fmt(g[field])} {'₽' if ru else 'RUB'}")
        loss = D(g["worst_delta_rub"]) < 0
        rank = ("Максимальное отставание" if ru else "Largest shortfall") if loss else (
            "Минимальное превышение плана" if ru else "Smallest surplus vs plan")
        print(rank +
              f": {g['worst_id']} · {fmt(g['worst_delta_rub'])} {'₽' if ru else 'RUB'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, nargs="?",
                        default=Path(__file__).parent / "examples" / "deals.csv")
    parser.add_argument("--lang", choices=("ru", "en"), default="en")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        result = reconcile(args.csv.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, csv.Error):
        print("Cannot read CSV / Не удалось прочитать CSV", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        display(result, args.lang == "ru")
    return 0


if __name__ == "__main__":
    sys.exit(main())
