# Deals CSV · отчёт «Сделки»

[Sample / пример](examples/deals.csv) · UTF-8 (+ optional BOM), semicolon / точка с запятой, decimal point / десятичная точка. Exported from the demo on the 11 November snapshot / срез 11 ноября. Use the original export, not a resaved spreadsheet / используйте файл до пересохранения в Excel.

**EN.** The section, snapshot, synthetic marker, declared count and column labels must match the dashboard format. Each deal appears once. A difference of more than RUB 0.01 in either identity stops the calculation and identifies the deal. Round only the final values, so the gap may differ by one kopeck from the difference between two displayed values.

**RU.** Проверяются название раздела, дата среза, признак синтетических данных, число сделок, названия столбцов и уникальность номеров. Расхождение в любой из двух формул более чем на копейку останавливает расчёт с указанием номера сделки. Округление в конце расчёта может дать копейку разницы при вычитании сумм с экрана.

```text
margin = revenue − costs
variance = margin − planned margin
RUB/t = Σ margin / Σ shipped tonnes   (actual and EAC separately / факт и прогноз отдельно)
```

# Storage line · расчёт хранения

CSV: UTF-8, comma separator, decimal point. One pair per deal: `plan` + `actual` (closed / завершена) or `plan` + `eac` (forecast at completion / прогноз до завершения). Same date and deal. [Example / пример](examples/11-nov.csv).

| Field | English | Русский |
|---|---|---|
| as_of | Snapshot date, YYYY-MM-DD | Дата среза |
| deal_id | Trade key | Номер сделки |
| scenario | plan / actual / eac | План / факт / прогноз |
| purchased_t | Incoming metric tonnes, positive | Закупочная масса, т |
| moisture_in_pct / moisture_out_pct | Moisture before / after drying, 0 ≤ out ≤ in < 100 | Влажность на входе и выходе, % |
| cleaning_loss_pct | Loss after drying, 0 ≤ loss < 100 | Потери при очистке, % |
| storage_days / storage_free_days | Total and free days, whole numbers ≥ 0 | Общий и бесплатный срок, суток |
| rate | Seller expense in RUB per tonne-day, net of recoverable VAT | Ставка продавца, ₽/т в сутки без возмещаемого НДС |

```text
M = purchased_t × (100 − moisture_in_pct) / (100 − moisture_out_pct) × (1 − cleaning_loss_pct / 100)
D = max(storage_days − storage_free_days, 0)
Cost = M × D × rate
```

**EN.** Change days first, then clean mass, then price. A positive change means additional expense. The breakdown depends on the order; the total does not. This is a plan comparison, not market pricing.

**RU.** По очереди заменяем плановые дни, массу после очистки и ставку текущими. Плюс означает рост затрат. Вклады зависят от порядка подстановки, общая разница — нет. Сравнение идёт с планом, не с рыночной ценой.

JSON: `grain-tables-v1`, `synthetic: true`. Read-only subset of the nine tables / используются четыре из девяти таблиц: `deals` (status, lot_id), `scenarios` (days), `lots` (tonnes, moisture, loss), `costs` (one seller storage line, tonne_day, RUB, FX = 1, multiplier = 1). Join by / ключи: deal_id + scenario, lot_id checked. No tiers or partial releases / без ступенчатого тарифа и частичных выдач. JSON output uses decimal strings for RUB fields / суммы в JSON передаются строками.
