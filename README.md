# What's Driving the Spike in Declined Card Payments?

A payments operations team sees a weekend increase in declined card payments. Which merchant and channel should the team investigate first?

This starter uses 8,000 synthetic card attempts across two weekends. The merchants are fictional, and the data contains no card numbers or customer information.

## Run the investigation

Open `analysis.sql` in any SQLite editor and run the full script, or run:

```sh
sqlite3 -header -column :memory: < analysis.sql
```

The script reports each weekend's attempt volume and decline rate, then ranks merchant and channel segments by excess declines. Excess declines compare observed declines with what would be expected at the baseline rate and comparison volume. This identifies where to investigate. The dataset has no decline reason codes, so it cannot establish why an individual payment failed.

## Your analyst decisions

1. Before opening the generator, look at the output and pick which merchant and channel you would investigate first. Explain the choice using attempt volume, decline rate, and excess declines.
2. Decide when to alert the team. Compare a threshold based on percentage-point change with one based on excess declines, and explain what each can miss.
3. Turn the results into a one-page Excel or Power BI report with a ranked segment chart and a short recommendation. Describe what extra data would help confirm the cause.

The first release uses equal transaction volume across the two weekends. A useful follow-up is to change the payment mix and check whether the investigation still distinguishes volume changes from rate changes.

## Interactive operations briefing

Run `python report.py` (Python 3, standard library only), then open `report.html`. You can also download the checked-in HTML and open it directly in a browser. Change the minimum sample size, percentage-point increase, and excess decline thresholds to see which segments get flagged.

The baseline decline rate was **5.8%**, rising to **8.0%** on the comparison weekend, with **4,000 attempts in each period**. Holding segment rates fixed at baseline values and weighting them by the comparison weekend's mix accounts for **0.00 percentage points**. The remaining **+2.20 percentage points** come from changes within segments.

**Operational recommendation:** Investigate Union Outfitters online first. It had **96 excess declines** versus its own baseline across 400 comparison attempts. Request response codes and payment processor logs before attributing the increase to a particular cause.

## Skills demonstrated

- **SQL:** CTEs, conditional aggregation, sample-size checks, and segment-level expected counts.
- **Python and SQLite:** Reproducible data generation and a dependency-free report pipeline.
- **Reporting:** Separating a transaction-mix change from a within-segment rate change and making alert trade-offs visible.


## Alert policy

Flag a merchant-channel segment for investigation when it meets all three conditions:

- At least **100 payment attempts in each weekend**.
- A decline rate increase of at least **3 percentage points**.
- At least **10 more declines than expected** at that segment’s baseline rate.

The volume floor limits noise from small samples. The rate threshold catches a meaningful change relative to the baseline, and the excess-decline threshold gives the team an estimate of the impact. These are starting thresholds for the simulated case. In production, review how often alerts lead to useful investigations and tune the thresholds accordingly.

**Suggested high-volume exception:** Add a separate alert for unusually large excess-decline counts, even when the rate increase is below 3 percentage points. A small rate increase at a large merchant can still affect hundreds of payments. This exception is a proposed extension to the report.

**Example:** Union Outfitters’ online channel had 400 attempts in each weekend. Its decline rate rose from **5% to 29%**, and it recorded **96 excess declines**. It meets all three conditions. Request the payment response codes and processor logs before recommending a fix.
