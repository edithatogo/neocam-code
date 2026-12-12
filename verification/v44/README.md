# Qodana workflow allowlist correction

The new workflow now reuses this repository's permitted harden-runner pin
`46b06cea07f9e64621fdf066ba77ac6915163d43`; the action allowlist and permissions
remain unchanged. The initial hosted startup failure is retained in
[the earlier record](../v43/qodana/README.md).

A fresh PR profile passed all 27 required gates on local source commit
`257479c2d0dab51383c7bd9d160ae3d782a40a6d`. The current fingerprint is `4df93d93d07fc462cad468d3fd797726a11eb9d3aa298110e52fb5e1ff9f25ea`.
All receipt log hashes and the current fingerprint were verified after the run.
The single covered ordinary suite, source/artifact/privacy/dependency checks,
strict types/lint, populated Conductor checkout and workflows all passed.

1254 passed in 14.46s

Total coverage remains 93.45%; specified core coverage remains 99.13%. Every
Python source digest still equals the successful v43 native Qodana and blocking
security input; only the workflow pin and verification evidence changed.
The v43 original-source scan receipts remain applicable to those unchanged bytes.

The captured Conductor log retains its original whitespace and digest. These
are local PR-scope results, not full mutation, hosted or merged-main acceptance.
