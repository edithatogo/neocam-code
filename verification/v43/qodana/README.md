# Qodana supplement: engineering maintenance, 30 November 2026

This change incorporates the requested upstream revision
`qodana/opengrep-sast-rules@ef50bd41b9200455901676fa816c9597e5b3b3a0`
on public `neocam-code` base `277153551c192c1e5fde0ec06948b7005982285b`.
It is new public engineering work; no private research history or source material
is copied. The fiscal track and its existing owner remain unchanged.

## Contract

The separate workflow runs the complete applicable Python and JavaScript rule
profiles. The 68 Python IDs use the existing native OpenGrep 1.33.1 engine and
AST-checked source projection. The 114 JavaScript IDs use the independently
verified OpenGrep 2.0.0 standalone engine and shared provider action. Both
provider acquisitions are pinned to
`edithatogo/repository-standards@4057d1a05f862b62abba308c4eced9e0018ac180`.
The new native lock binds the original Python manifest, rule IDs, licence bytes
and deterministic PyYAML 6.0.3 serialization. Original rule bytes are verified
before compiling a temporary copy. One explicitly recorded Python compatibility
change places the upstream wildcard function selector inside only its `os.$X`
alternative; the separate `Popen` branch and shared conditions remain intact.
The same derivative was qualified with 18 literal matching controls on both
standalone engines and native core 1.33.1 in provider PR #242. The native lock
binds both original and derived SHA-256 identities; all 68 IDs and severities
remain mandatory. No upstream rule is vendored here.

All tracked regular Python sources, including future `.pyi` files, are selected
without ignore-list filtering. The standalone profile selects all six tracked
JavaScript slide builders at this revision. Incomplete rule execution, target
coverage, parse diagnostics, changed source, altered rule bytes and an unqualified
runtime fail the supplement. Findings are advisory and are not inserted into
the blocking scanner's adjudication inventory. Raw Qodana findings and temporary
projections are deleted after execution; the workflow uploads no findings.

The existing 378-rule native scan, its 24 controls, original-AST Bandit pass,
engine/rule/dependency pins, source review, required hosted checks and protection
settings remain in force. The small shared extraction preserves the legacy
`semgrep(rules, targets, report)` interface and default rule lock. The new helper
and lock explicitly invalidate the normal assurance fingerprint.

The projection proves the repository's declared normalized-AST contract. It
does not establish lazy/deferred evaluation equivalence or the semantic efficacy
of every rule. Complete loaded IDs and file coverage do not establish that every
potential vulnerability will be detected.

## Execution and evidence

Use only the frozen CPython 3.15.1 environments. The qualified native tools are
the repository's Gitleaks 8.30.1, Vale 3.25.1 and actionlint 1.7.12; frozen Zizmor
is 1.31.1. The pinned Conductor submodule is populated at
`137c1e41ff9c1dc75ff277b9582460a0bd8c4768`.

The current scientific artifact verifier passed before implementation. No
calculation inputs, dependency locks, parameters, output fixtures or historical
seals are changed or regenerated. The existing release is verified again through
the normal PR harness. Execution evidence for this maintenance is appended under
this fresh `verification/v43` location; historical acceptance is not inherited.

Actual scan, source-review, focused-test, hook and PR-profile outcomes are added
below after they execute. The PR profile performs the complete ordinary suite
once under coverage. A passing PR profile is not full mutation qualification,
merged-main acceptance, an attestation or independent clinical validation.

## Reproduction

```sh
uv run --frozen --project tools/security python -m tools.security.qodana \
  --bundle /path/to/pinned-provider/opengrep/qodana
uv run --frozen --project tools/security python -m tools.security.check \
  --rules /path/to/verified-legacy-rules.yaml --output /path/to/fresh-security-evidence
uv run --frozen --group assurance --extra tabular --extra research --extra reporting \
  python -m quality.cli --profile pr --evidence-version v43
```

The complete JavaScript invocation is in the new workflow. Each run must acquire
and verify its recorded engine and provider first. Later source edits require
new source review and fresh evidence. Integration remains a protected draft PR;
no publication, merge or release acceptance is implied by this record.

## Executed corrected-provider results

- Native Python: all **68 IDs and 164/164 tracked files** completed on core
  1.33.1 and CPython 3.15.1; zero scanner errors and no stderr diagnostics.
  The [aggregate](python.json) records **205 advisory matches** (203 INFO, two
  WARNING), 59 declared syntax edits across 33 projected files, unchanged source
  and the exact Python derivative. These matches are not a vulnerability verdict.
- JavaScript: all **114 IDs and 6/6 tracked files** completed on the verified
  2.0.0 standalone engine, with zero matches/errors/skips. The [aggregate](javascript.json)
  records the two exact accepted CLI option notices and corrected full manifest.
- Focused security tests: **87 passed in 0.96 seconds**. Targeted Ruff and ty
  passed; basedpyright reported zero errors, warnings or notes.
- Workflow validation: pinned actionlint 1.7.12 and Zizmor 1.31.1 both passed.
- Independent read-only review of the native helper, lock, tests and shared
  extraction found no concrete regression. It confirmed that the local transform
  matches the provider record, native warning rejection remains strict, temporary
  files are removed, and legacy default rule/engine behavior is unchanged.

The unchanged blocking scanner executed 378 IDs across all 164 unique Python
files and its original controls. Its first completed run correctly rejected the
stale source-review inventory. The reviewed delta consists of the two changed
existing Python files and two new files. Two new low-confidence audit matches
were reviewed individually: a fixed read-only Git invocation and a test that
constructs a `CompletedProcess` data object without launching a child process.
All other audit/style entries retain their earlier disposition, with explicit
line/hash updates only where source changed. No medium/high-confidence security
finding is admitted, and Qodana advisories are not added to that inventory.
The [source-review update](source-review-update.json) records 161 reviewed
audit/style findings and 1,439 LOW Bandit findings, with zero Bandit MEDIUM/HIGH
findings or errors. The acceptance rerun and PR harness results follow when complete.

The original Qodana attempt failed on the upstream ignored-selector diagnostic;
that failed attempt is not a passing receipt. This correction is bound to provider
[PR #242](https://github.com/edithatogo/repository-standards/pull/242), whose actual
hosted policy run passed 745 tests with 38 declared skips on the same Git tree as
the immutable provider pin. Historical raw scanner findings remain in scratch;
only aggregate receipts and review records are included here.

The blocking acceptance rerun **passed**: 378/378 IDs, 164/164 unique Python
files, all 24 original controls, zero scanner errors and zero unreviewed findings.
It retained all 161 individually reviewed audit/style matches and 1,439 LOW
Bandit findings, with no MEDIUM/HIGH Bandit result. The
[acceptance receipt](legacy-security-receipt.json) binds exact source and
configuration hashes. No blocking finding was suppressed or promoted to an
exception.

## Frozen-source PR qualification

The prescribed PR profile completed successfully on local source commit
`f92dc3b45698b0f8ef031e39e7ab96233cd8e61b` (tree
`68bb15e3926a7230814bdd9a09ae13e62a56c054`). All **27 required PR gates passed**.
The single covered ordinary suite passed **1,254 tests** in 19.74 seconds; total
coverage is **93.45%** and specified core coverage **99.13%**. Inputs, current
release artifacts, source integrity, strict lint/types, Hypothesis, privacy,
Gitleaks tree, frozen lock consistency, actual tool versions, dependency audit,
SBOM, populated Conductor checkout, Polars probe and workflow checks all passed.

The [PR receipt](../pr/receipt.json) retains every command, status, duration and
log hash. All 27 log hashes and the current input fingerprint were independently
checked after completion. The source fingerprint is
`1d4d41c962a9b3f67cb60f24913223314f203294c29540eff425cec49fa3a95a`.
No fingerprinted input was edited after this run. Final evidence edits are
confined to `verification/`. The normal source-commit hooks passed staged
Gitleaks, changed-Python Ruff and workflow actionlint/Zizmor.

This is PR-scope local qualification. Full mutation qualification, merged-main
acceptance, hosted execution and release attestation remain separate outcomes.

One captured Conductor checkout log contains its original trailing-space blank
line. That log is retained byte-for-byte so its receipt digest remains valid;
first-party changes pass the whitespace check. No validation result or log was
rewritten to make an evidence check appear successful.

## Hosted startup correction

At initial published head `b235edd7019a86d93a6c510d35cc15eaba7630a2`,
the existing hosted assurance, static security, privacy and dependency checks
passed, but the new workflow had a startup failure before creating any job.
Run `46370346831` explicitly rejected its newer harden-runner commit under
the repository action allowlist. The workflow now uses the same permitted
`46b06cea07f9e64621fdf066ba77ac6915163d43` pin as existing repository workflows.
No action policy, permission, required check, scanner or source scope changed.
Because workflow bytes participate in the source fingerprint, a fresh PR-profile
receipt is recorded separately under `verification/v44`; v43 stays historical.
