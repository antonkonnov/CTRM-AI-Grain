# CTRM AI Grain · trade margins and storage costs

[По-русски](README.ru.md) · [Open the dashboard](https://ctrm.akonnov.com/en/) · [Watch the walkthrough](https://akonnov.com/en/ai/grain-trading/#video-demo) · [Discuss a deployment](https://akonnov.com/en/ai/grain-trading/#contact)

**Which trade fell furthest behind plan? Did the warehouse raise its rate, or did the grain stay longer?** Two small Python programs answer those questions using synthetic data from the grain trading demo. The examples run offline, without an account or AI key. The commercial application is separate.

![Monthly sales and buyer concentration in the English demo, synthetic data](portfolio-en.png)

### 1. Check margins on closed and open trades

Python 3.10+ and its standard library. In this directory:

```sh
python3 reconcile.py
python3 -m unittest -v
```

In the four-trade [sample export](examples/deals.csv), GRAIN-0002 lost RUB 2,590,400.80 against a planned gain of RUB 3,571,026.36. Its shortfall was **RUB 6,161,427.17**. The first figure is the loss, the last is the gap to plan. The open trade, GRAIN-0008, appears separately as a forecast at completion (EAC).

For the full portfolio, go to **Deals → Generate or send report → Download CSV** in the [dashboard](https://ctrm.akonnov.com/en/). Save the original file as `deals.csv` and run `python3 reconcile.py deals.csv`. The program checks each row, reports the largest shortfall and divides total margin by total tonnes within each group. It accepts both English and Russian exports. Add `--json` for machine-readable results.

### 2. Explain a change in storage costs

```sh
python3 storage.py
python3 storage.py examples/12-nov.csv --json
```

Look up GRAIN-0008 on 11 November 2026 in the demo. The plan allowed 22 days including seven free days. The forecast increased to 33 days. At an unchanged RUB 5 per tonne per day, eleven extra billable days added RUB 95,355.49. A smaller clean weight offset RUB 3,426.92. Net additional forecast cost: **RUB 91,928.57**.

On 12 November, the updated estimate returned to 15 billable days. Forecast storage dropped to RUB 1,977.07 **below plan**. The update is not a realised saving. Figures are rounded only after calculating each result; subtracting two displayed numbers may differ by one kopeck.

### Use a dashboard export

Download [11 Nov](https://ctrm.akonnov.com/datasets/base?download=true), [12 Nov](https://ctrm.akonnov.com/datasets/revised?download=true) or [multiple crops](https://ctrm.akonnov.com/datasets/mixed?download=true). Save a file as `snapshot.json`, then try a **closed** deal:

```sh
python3 storage.py snapshot.json --deal GRAIN-0001
```

[File specification and reconciliation](FORMAT.md) · [Product architecture and roadmap](DESIGN.md)

These checks cover arithmetic in the Deals export and one storage line. They cannot establish whether the underlying contracts, invoices and shipments are correct. To suggest a new case, share synthetic inputs, expected amounts and the rule that explains them. Never post contracts, credentials or customer exports.

### Working with a grain trader

I start with a single route and reconcile a handful of closed deals against your own calculation. Together we identify which records explain the difference, what can be imported from your ERP and how to verify the result before rollout. For a first conversation, describe your process and the question you need answered. Please do not send source records by email.

[Anton Konnov · project enquiries](mailto:projects@akonnov.ru?subject=CTRM%20AI%20Grain%20integration)

### Licence

Copyright © 2026 Anton Konnov. The MIT licence applies **only** to [reconcile.py](reconcile.py), [storage.py](storage.py), [test_reconcile.py](test_reconcile.py) and [test_storage.py](test_storage.py). Each file includes the full licence notice.

The documentation, charts, sample datasets, branding and commercial application are not licensed under MIT.
