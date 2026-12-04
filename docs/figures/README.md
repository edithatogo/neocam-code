# Figure provenance

The banner is an original, declarative SVG; it contains no external images, logos or fonts. The results chart is generated from the already-public, sealed 23 November 2026 `outputs/aggregate-20261123-release/decisions.csv`. Select exactly the two illustrative transferability settings, `scenario=base`, `effect=reported`, `analysis=probabilistic`, `decision_set=conditional_expansion`, `perspective=health_system` and `mean_optimal=True`. The chart uses `expected_net_saving` and `probability_optimal`. Display round-to-nearest AUD and one decimal percentage point.

The SVG uses a common zero-based scale: A$250,000 = 565 SVG units. Bar width is expected saving divided by 250,000 multiplied by 565; labels are rounded for display only. The chart was generated programmatically from these source rows, not from an image-generation model. Its vector source is committed alongside this note. The chart is a presentation artifact, outside the calculation output directory; the underlying release and its manifest remain unchanged.

To independently reproduce the plotted values using Python's standard library:

```python
import csv
from pathlib import Path

with Path("outputs/aggregate-20261123-release/decisions.csv").open(
    encoding="utf-8", newline=""
) as source:
    rows = [
        row
        for row in csv.DictReader(source)
        if row["setting"] in {
            "national_transferability", "international_transferability"
        }
        and row["scenario"] == "base"
        and row["effect"] == "reported"
        and row["analysis"] == "probabilistic"
        and row["decision_set"] == "conditional_expansion"
        and row["perspective"] == "health_system"
        and row["mean_optimal"] == "True"
    ]
if len(rows) != 2:
    raise ValueError(f"Expected two illustrative decision rows; got {len(rows)}")
for row in rows:
    saving = float(row["expected_net_saving"])
    probability = float(row["probability_optimal"])
    print(
        row["setting"],
        f"A${saving:,.0f}",
        f"{probability:.1%}",
        f"bar width: {saving / 250_000 * 565:.2f}",
    )
```

The GitHub-rendered Mermaid diagram in the README is a conceptual model overview, not a patient-level pathway specification.

## Clinical association figure

The second vector figure uses `analysis.effect` in the same release's `resolved_inputs.json`. The point and interval are drawn on a common base-2 logarithmic scale, with the no-association reference at 1. The interval is the reported confidence interval, not a simulation interval. The source is [Haynes et al. (2020)](https://pubmed.ncbi.nlm.nih.gov/32081766/).

```python
import json
import math
from pathlib import Path

release = Path("outputs/aggregate-20261123-release")
effect = json.loads((release / "resolved_inputs.json").read_text())["analysis"]["effect"]

def position(odds_ratio):
    return round(95 + 770 * math.log2(odds_ratio / 0.125) / 4, 2)

for key in ("lower", "odds_ratio", "upper"):
    print(key, effect[key], position(effect[key]))
print("reference", position(1))
```

The two generated SVGs contain the calculated geometry as vector code and can be viewed or modified without a plotting dependency. The numerical inputs remain the authoritative source.
