"""Generate a self-contained analyst briefing from the SQLite case study."""
from html import escape
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent
SEGMENTS = """
WITH counts AS (
    SELECT merchant, channel,
           SUM(transaction_date < '2026-09-19') AS n0,
           SUM(transaction_date >= '2026-09-19') AS n1,
           SUM(transaction_date < '2026-09-19' AND outcome = 'declined') AS d0,
           SUM(transaction_date >= '2026-09-19' AND outcome = 'declined') AS d1
    FROM transactions GROUP BY merchant, channel
)
SELECT merchant, channel, n0, n1, d0, d1,
       1.0 * d0 / NULLIF(n0, 0) AS r0,
       1.0 * d1 / NULLIF(n1, 0) AS r1
FROM counts
"""

def build_report():
    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        db.executescript((ROOT / "analysis.sql").read_text(encoding="utf-8"))
        segments = db.execute(SEGMENTS).fetchall()

    baseline = sum(s["n0"] for s in segments)
    current = sum(s["n1"] for s in segments)
    rate0 = sum(s["d0"] for s in segments) / baseline
    rate1 = sum(s["d1"] for s in segments) / current
    if any(s["r0"] is None or s["r1"] is None for s in segments):
        raise ValueError("Both periods must contain every merchant/channel segment.")
    expected_rate = sum(s["n1"] * s["r0"] for s in segments) / current
    mix_pp = 100 * (expected_rate - rate0)
    rate_pp = 100 * (rate1 - expected_rate)
    ranked = sorted(segments, key=lambda s: s["d1"] - s["n1"] * s["r0"], reverse=True)
    lead = ranked[0]
    rows = []
    for s in ranked:
        delta = 100 * (s["r1"] - s["r0"])
        excess = s["d1"] - s["n1"] * s["r0"]
        volume = min(s["n0"], s["n1"])
        rows.append(
            f'<tr data-gap="{delta:.6f}" data-excess="{excess:.6f}" data-volume="{volume}">'
            f'<th scope="row">{escape(s["merchant"])}</th><td>{escape(s["channel"])}</td>'
            f'<td>{s["n0"]:,} → {s["n1"]:,}</td>'
            f'<td>{s["r0"]:.1%} → {s["r1"]:.1%}</td>'
            f'<td>{delta:+.1f} pp</td><td>{excess:+.1f}</td><td class="status"></td></tr>'
        )

    return f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Weekend Card Decline Investigation</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#f1f5f9;color:#14243a;font:16px/1.55 system-ui,sans-serif}}
main{{max-width:1080px;margin:auto;padding:36px 22px}}h1{{font-size:clamp(2rem,5vw,3.2rem);line-height:1.1;margin:.3em 0}}
small{{color:#475569}}.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}}
article,section{{border:1px solid #cbd5e1;background:white;border-radius:12px;padding:18px;margin:14px 0}}
strong.metric{{display:block;font-size:1.7rem}}label{{display:inline-block;margin:4px 16px 4px 0}}
input{{width:5rem;padding:4px}}.table{{overflow:auto}}table{{width:100%;border-collapse:collapse;white-space:nowrap}}
th,td{{padding:8px;text-align:left;border-bottom:1px solid #e2e8f0}}
tr.flag{{background:#fff3d5}}.flag .status{{font-weight:bold;color:#734700}}
</style>
<main>
<small>PAYMENTS OPERATIONS · SIMULATED DATA · 12–13 VS. 19–20 SEPTEMBER 2026</small>
<h1>What drove the weekend card declines?</h1>
<p>The overall rate increased despite identical transaction volume. Compare the observed change with what would have happened at baseline segment rates.</p>
<div class="metrics">
<article>Baseline<strong class="metric">{rate0:.1%}</strong>{baseline:,} attempts</article>
<article>Comparison<strong class="metric">{rate1:.1%}</strong>{current:,} attempts</article>
<article>From payment mix<strong class="metric">{mix_pp:+.2f} pp</strong>Baseline rates at current mix</article>
<article>From segment rates<strong class="metric">{rate_pp:+.2f} pp</strong>Observed minus expected rate</article>
</div>
<section><h2>Where to investigate first</h2>
<p><strong>{escape(lead["merchant"])} · {escape(lead["channel"])}</strong> had the most excess declines versus its own baseline. Request response codes and processor logs for that segment and compare with unaffected segments before assigning a cause.</p>
</section>
<section><h2>Test an alert rule</h2>
<p>A row is flagged when it meets all three thresholds. Defaults are illustrative.</p>
<label>Min. attempts per weekend <input id="volume" type="number" min="1" value="100"></label>
<label>Min. increase (pp) <input id="gap" type="number" min="0" step="0.5" value="3"></label>
<label>Min. excess declines <input id="excess" type="number" min="0" value="10"></label>
<p id="summary" aria-live="polite"></p>
<div class="table"><table>
<thead><tr><th>Merchant</th><th>Channel</th><th>Attempts</th><th>Decline rate</th><th>Rate change</th><th>Excess declines</th><th>Alert</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<small>Excess declines = observed declines − comparison attempts × baseline rate. pp = percentage points. Attempts are distinct rows and may differ from unique customers in a real payments system.</small>
</section></main>
<script>
const limits = ['volume', 'gap', 'excess'].map(id => document.getElementById(id));
function update() {{
  let flags = 0;
  for (const row of document.querySelectorAll('tbody tr')) {{
    const flagged = limits.every(input => input.value !== '' && +row.dataset[input.id] >= +input.value);
    row.classList.toggle('flag', flagged);
    row.querySelector('.status').textContent = flagged ? 'Investigate' : '—';
    flags += Number(flagged);
  }}
  document.getElementById('summary').textContent = flags + (flags === 1 ? ' segment flagged' : ' segments flagged');
}}
limits.forEach(input => input.addEventListener('input', update));
update();
</script></html>"""

if __name__ == "__main__":
    (ROOT / "report.html").write_text(build_report(), encoding="utf-8")
