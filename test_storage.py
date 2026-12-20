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

import unittest

from storage import DEFAULT, compare, decimal, describe, read_rows


def sample(**changes):
    row = dict(as_of="2026-11-11", deal_id="EXAMPLE-1", scenario="plan", purchased_t="100",
               moisture_in_pct="14", moisture_out_pct="14", cleaning_loss_pct="0",
               storage_days="30", storage_free_days="10", rate="5")
    return [row, {**row, "scenario": "actual", **changes}]


class Storage(unittest.TestCase):
    def test_published_case(self):
        quote = compare(read_rows(DEFAULT, "GRAIN-0008"))
        self.assertEqual((quote["plan_days"], quote["current_days"]), (15, 26))
        self.assertEqual([quote[k+"_rub"] for k in ("plan", "current", "delta", "days", "mass", "rate")],
                         ["130030.21", "221958.79", "91928.57", "95355.49", "-3426.92", "0.00"])
        self.assertIn("Прогноз", describe(quote, "ru"))
        self.assertIn("Forecast", describe(quote, "en"))

    def test_update(self):
        result = compare(read_rows(DEFAULT.with_name("12-nov.csv"), "GRAIN-0008"))
        self.assertEqual(result["delta_rub"], "-1977.07")
        self.assertEqual(result["days_rub"], "0.00")

    def test_each_driver(self):
        for change, key, expected in (({"rate": 7}, "rate", "4000.00"),
                                      ({"storage_days": 40}, "days", "5000.00"),
                                      ({"purchased_t": 80}, "mass", "-2000.00")):
            with self.subTest(key=key):
                result = compare(sample(**change))
                self.assertEqual(result["delta_rub"], expected)
                self.assertEqual(result[key+"_rub"], expected)
                self.assertIn("Actual", describe(result, "en"))

    def test_free_days(self):
        for days in (0, 5, 10):
            self.assertEqual(compare(sample(storage_days=days))["current_rub"], "0.00")
        self.assertEqual(compare(sample(storage_free_days=0))["current_rub"], "15000.00")

    def test_joint_effects(self):
        result = compare(sample(purchased_t=80, storage_days=20, rate=8))
        self.assertEqual([result[k+"_rub"] for k in ("days", "mass", "rate", "delta")],
                         ["-5000.00", "-1000.00", "2400.00", "-3600.00"])

    def test_errors(self):
        for value in (None, True, "", "NaN", "1e10", -3, "Infinity", "0,05"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                decimal(value, "rate")
        for change in ({"purchased_t":0}, {"storage_days":2.5}, {"moisture_out_pct":18},
                       {"cleaning_loss_pct":100}, {"scenario":"plan"}, {"scenario":"new"},
                       {"deal_id":"other"}, {"as_of":"2026-11-12"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                compare(sample(**change))
        with self.assertRaises(ValueError):
            compare(read_rows(DEFAULT, "missing"))


if __name__ == "__main__":
    unittest.main()
