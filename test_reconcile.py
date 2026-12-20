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

from pathlib import Path
import unittest

from reconcile import reconcile


SAMPLE = (Path(__file__).parent / "examples" / "deals.csv").read_text(encoding="utf-8-sig")
RU = """Сделки;Срез;11.11.2026;Синтетические данные
Выборка;abc123;Сделок;2
Фильтры;Не заданы

Сделка;Менеджер;Сценарий;Выручка, ₽;Затраты, ₽;Маржа, ₽;План маржи, ₽;К плану, ₽;Тонны
GRAIN-0001;Demo;Факт;100;90;10;20;-10;1
GRAIN-0002;Demo;Факт;100;60;40;30;10;9
"""


class Reconciliation(unittest.TestCase):
    def test_synthetic_export(self):
        result = reconcile(SAMPLE)
        self.assertEqual(result["as_of"], "2026-11-11")
        actual, eac = result["groups"]["actual"], result["groups"]["eac"]
        self.assertEqual((actual["count"], actual["margin_rub"]), (3, "12086542.03"))
        self.assertEqual((actual["worst_id"], actual["worst_delta_rub"]), ("GRAIN-0002", "-6161427.17"))
        self.assertEqual((eac["count"], eac["margin_rub"]), (1, "2590751.78"))

    def test_weighting_bom_and_absent_forecast(self):
        groups = reconcile("\ufeff" + RU.replace("\n", "\r\n"))["groups"]
        self.assertEqual(list(groups), ["actual"])
        self.assertEqual(groups["actual"]["rub_per_t"], "5.00")
        self.assertEqual(groups["actual"]["delta_rub"], "0.00")

    def test_identifies_both_bad_rows(self):
        body = RU.replace(";90;", ";80;").replace(";30;10;9", ";30;11;9")
        with self.assertRaises(ValueError) as failure:
            reconcile(body)
        self.assertIn("GRAIN-0001: margin", str(failure.exception))
        self.assertIn("GRAIN-0002: variance", str(failure.exception))

    def test_one_kopeck_tolerance(self):
        reconcile(RU.replace(";90;", ";90.01;"))
        with self.assertRaises(ValueError):
            reconcile(RU.replace(";90;", ";90.02;"))

    def test_broken_rows(self):
        for body in (RU.replace("0002", "0001"), RU.rsplit("GRAIN", 1)[0],
                     RU.replace(";9\n", ";0\n"), RU.replace(";90;", ";NaN;"),
                     RU.replace(";90;", ";;"), RU.replace(";90;", ";1e20;"),
                     RU.replace("Факт", "План"), RU.replace("Сделки;", "Сравнение;"),
                     RU.replace("11.11.", "31.11."), RU.replace("Синтетические данные", "")):
            with self.subTest(case=body[-25:]), self.assertRaises(ValueError):
                reconcile(body)

    def test_only_forecast(self):
        result = reconcile(RU.replace("Факт", "Прогноз EAC"))
        self.assertEqual(list(result["groups"]), ["eac"])


if __name__ == "__main__":
    unittest.main()
