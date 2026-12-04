# Reproducibility

The public aggregate release is identified by its dated output directory and bound manifest. Read the [repository runbook](../conductor/runbook.md) and [public code release contract](https://github.com/edithatogo/neocam-code/blob/main/docs/code-release-contract.md) before changing inputs. Public qualification uses the frozen Python 3.15.1 environment; NumPy provides numerical arrays, voiage 3.1.0 supplies decision methods and Polars is the permitted DataFrame engine.

## Reference-model reproduction

The original public reproduction entry point remains available. Choose a fresh output directory; do not overwrite a retained release.

```sh
uv run --frozen --extra tabular --extra research --extra reporting \
  python -m scripts.reproduce --output outputs/reproduction
uv run --frozen python -m quality.artifacts verify --output outputs/reproduction
```

## Reproduce the aggregate analysis into a new directory

```sh
uv run --frozen --extra research python -m scripts.analyse_aggregate \
  --config config/aggregate-analysis.json --output outputs/aggregate-NEXT
```

Do not overwrite or reseal retained release artifacts. For a new scientific release, follow the runbook's configuration, inner-manifest verification, final seal and exact-source acceptance sequence.

To inspect the existing public release without changing it:

```sh
uv run --frozen python -m quality.artifacts verify
```

For the configured full assurance profile, read the actual checkout's evidence version:

```sh
evidence_version=$(uv run --frozen python -c 'import json; from pathlib import Path; print(json.loads(Path("config/assurance.json").read_text())["evidence_version"])')
uv run --frozen --group assurance --extra tabular --extra research --extra reporting \
  python -m quality.cli --profile full --evidence-version "$evidence_version"
```

Use the evidence version configured for the actual checkout; allocate a new evidence location when qualifying a new increment. The older 32-gate receipt and 99.44% mutation score belong to the original accepted release at `3d69e04`, not every subsequent commit. Current [workflow status](https://github.com/edithatogo/neocam-code/actions) is a separate check. No software receipt establishes independent clinical validity.

[Figure provenance](figures/README.md) · [Licence](../LICENSE)
