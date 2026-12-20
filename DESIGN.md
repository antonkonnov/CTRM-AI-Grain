# From a storage bill to a trade result · от тарифа к марже

### Available today / Доступно сейчас

| | Inputs / Данные | Calculation / Расчёт | Output / Результат |
|---|---|---|---|
| Offline / локально | Deals CSV / CSV раздела «Сделки» | reconcile.py · revenue − costs / выручка − затраты | margin, RUB/t, gap to plan · маржа, ₽/т, отклонение |
| Offline / локально | storage CSV or synthetic JSON | storage.py · days, mass, rate / дни, масса, ставка | one trade · text or JSON |
| [Web demo](https://ctrm.akonnov.com/en/) / [демо](https://ctrm.akonnov.com/) | synthetic portfolio · срезы и фильтры | trade, cost and timing rules · экономика сделки | dashboard, alerts, reports, AI explanations · портфель, алерты, отчёты, ИИ |

The public website does not accept uploads. The offline example never contacts the web demo. The AI analyst is optional and does not determine the numbers.

На сайте нет загрузки пользовательских данных. Локальный пример работает отдельно от сайта. Показатели рассчитываются по правилам, доступ к ИИ для проверки сумм не нужен.

### Proposed commercial path / Предлагаемые этапы внедрения

1. **Reconcile / сверить.** Agree definitions with finance and match one route against ledger entries. Согласовать правила с финансовой службой и сверить сделки на одном маршруте с учётом.
2. **Integrate / подключить.** Versioned imports; reconcile lots, deliveries, costs and payments by document line. Обмен с историей изменений; партии, отгрузки, расходы и оплаты связаны со строками документов.
3. **Manage exposure / управлять риском.** Track open commitments, pricing, liquidity and limits. Model hedges where the trading desk uses them. Учитывать открытые обязательства, фиксацию цен, ликвидность и лимиты; хеджирование — при наличии таких операций.

These are proposed implementation stages, not features of the example or release dates. / Это план внедрения, не возможности примера и не обещание сроков.
