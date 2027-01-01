"""Check that the results table in README.md still matches docs/results.json.

CI re-runs the seeded simulation and fails if results.json changes, but a change that is
committed together with a new results.json used to leave the README quoting the old numbers.
Run from anywhere: python sim/check_readme.py
"""

import json
import os
import sys
from decimal import ROUND_HALF_UP, Decimal

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def whole(x):
    """x rounded to a whole number the way a person writes it: 114.5 -> "115". Python's format
    rounds halves to even ("114"), so a README quoting 115 ms would never have matched."""
    return str(Decimal(str(x)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def expected_cells(r):
    """README snippets that must appear, built from results.json the way the table prints them."""
    scg, pat = "SeismoPulse_SCG_PTT", "ECG_style_PAT"

    def loa(key):
        # The upper limit carries its own sign. A hard-coded "+" turned a negative upper limit
        # (a calibration that reads low everywhere) into "+−1.2", which no README could match.
        lo, hi = r[key]["LoA_mmHg"]
        return f"{lo:.1f} to {hi:+.1f} mmHg".replace("-", "−")

    return [
        f"Metric (30 min, {r['beats_true']} beats)",
        f"| {r['beats_detected']} / {r['beats_true']} |",
        f"| {r['SQI_pass_rate'] * 100:.1f} % |",
        f"| {r['PTT_jitter_ms_SD_after_offset']:.1f} ms |",
        f"**{r[scg + '/two_point']['MAE_mmHg']:.2f} mmHg** | {r[pat + '/two_point']['MAE_mmHg']:.2f} mmHg |",
        f"**{r[scg + '/two_point']['SD']:.2f} mmHg** | {r[pat + '/two_point']['SD']:.2f} mmHg |",
        f"| {loa(scg + '/two_point')} | {loa(pat + '/two_point')} |",
        f"| {r[scg + '/one_point']['MAE_mmHg']:.2f} mmHg | {r[pat + '/one_point']['MAE_mmHg']:.2f} mmHg |",
        f"| {r[scg + '/one_point']['r']:.3f} | {r[pat + '/one_point']['r']:.3f} |",
        # The protocol paragraph quotes the true MAP range, which the table check never covered.
        f"MAP ranges from {whole(r['MAP_range_true'][0])} to {whole(r['MAP_range_true'][1])} mmHg",
        # So do the PEP range and the population slope used by one-point calibration.
        f"PEP that varies from {whole(r['PEP_range_ms'][0])} to {whole(r['PEP_range_ms'][1])} ms",
        f"population slope ({whole(r[scg + '/one_point']['slope_b'])})".replace("-", "−"),
    ]


def main():
    with open(os.path.join(ROOT, "docs", "results.json"), encoding="utf-8") as f:
        results = json.load(f)
    with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as f:
        readme = f.read()
    try:
        cells = expected_cells(results)
    except KeyError as e:
        # A results.json from an older simulation (or a hand edit) used to end in a bare KeyError
        # traceback; say which entry is missing and how to regenerate the file instead.
        print(f"docs/results.json has no {e.args[0]!r} entry; re-run: cd sim && python seismopulse_sim.py")
        return 1
    missing = [cell for cell in cells if cell not in readme]
    for cell in missing:
        print(f"README.md is out of date: expected to find {cell!r}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
