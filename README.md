# Neocam

![Neocam: Health economics of neonatal teleconsultation](assets/neocam-banner.svg)

**Open-source early economic evaluation of neonatal video consultation.**

Neocam examines how access to specialist neonatal expertise through video consultation might influence interhospital transfers, resource utilisation and the economics of service delivery. It provides a reproducible research framework for comparing telephone-only care, equipment retention and conditional expansion strategies across different service settings.

> **Research status:** Decision modelling for service planning, not a clinical prediction tool, clinical guideline, approved device specification or procurement recommendation. Modelled effects are conditional; independent human clinical validation and empirical fiscal validation are not established.

[Executive summary](docs/executive-summary.md) · [Methods](docs/methodology.md) · [Illustrative results](docs/results.md) · [Limitations](docs/limitations.md) · [Reproducibility](docs/reproducibility.md)

## What decisions can Neocam inform?

| Decision | Analytical output |
| --- | --- |
| Which service configuration warrants further evaluation? | Comparative resource costs and transfer activity |
| How should equipment be retained, replaced or expanded? | Eligibility-constrained deployment and portfolio scenarios |
| What is the likely budget impact? | Capital, recurrent and replacement expenditure; cash-capture scenarios |
| How uncertain is the investment case? | Deterministic and probabilistic sensitivity analysis |
| What additional evidence would be most useful? | Expected value of perfect information and decision regret |

## How the model works

```mermaid
flowchart TD
    A["Published evidence and documented assumptions"] --> B["Clinical pathway and consultation activity"]
    B --> C["Transfer and subsequent care"]
    B --> D["Equipment and workforce resource use"]
    C --> E["Economic evaluation"]
    D --> E
    D --> F["Fiscal and budget impact"]
    C --> F
    E --> G["Sensitivity, simulation and value of information"]
    F --> G
    G --> H["Conditional investment and service planning decisions"]
```

The model distinguishes consultation contacts from clinical episodes, resource costs from cash expenditure, and reported clinical associations from causal assumptions. It uses evidence-informed clinical pathways, multiple economic perspectives, probabilistic sensitivity analysis and cost-only value-of-information methods.

## Illustrative results

![Illustrative conditional annual resource savings from two hypothetical networks](docs/figures/illustrative-resource-savings.svg)

| Scenario | Mean annual resource saving | Probability optimal |
| --- | ---: | ---: |
| Australian transferability example | A$220,197 | 94.9% |
| International transferability example | A$163,825 | 95.1% |

These are simulated results for two hypothetical ten-facility networks with 250 assumed annual contacts each, not national totals, observed effects or cash savings. The comparison is against telephone-only care under the reported-effect, conditional-expansion decision set, from the health-system perspective. Equivalent clinical effects across eligible equipment are assumed. The international example uses reference AUD, not a currency or purchasing-power conversion.

![Published adjusted odds ratio and confidence interval, with a logarithmic axis](docs/figures/published-transfer-association.svg)

The primary effect scenario uses a published adjusted odds ratio of 0.48 (95% CI 0.26–0.90) for transfer within 24 hours after consultation ([Haynes et al., 2020](https://pubmed.ncbi.nlm.nih.gov/32081766/)). This is an observational association. Mapping it to eventual transfers requires an explicit extrapolation; the model also tests attenuated, skeptical and null effects. No mortality or QALY benefit is inferred in this analysis.

See [results and interpretation](docs/results.md) and [figure provenance](docs/figures/README.md).

## Scientific transparency and software assurance

- 20,000 simulation draws per effect scenario in the 23 November 2026 aggregate release.
- Published and assumed inputs are distinguished; numerical results are versioned and calculation inputs are digest-bound.
- The original verified public release recorded 32 acceptance gates, 1,159 tests and a 99.44% mutation score. These historical software assurance metrics do not establish clinical validity or qualify later commits.
- Current workflow results and exact-source verification must be assessed separately from historical receipts.

## Reproduce the research

Use the pinned environment and a fresh output directory. See [reproducibility instructions](docs/reproducibility.md) for the current public release and verification boundary.

## Licence and citation

Project-owned source code is licensed under the [Apache License 2.0](LICENSE). External evidence and restricted source material remain subject to their respective rights. No institutional endorsement is implied. See [citation metadata](CITATION.cff).
