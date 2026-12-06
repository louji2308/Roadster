# Roadster

Roadster is a local-first prototype for evidence-backed validation of Detailed Project Reports.
It builds source-anchored claims on a chainage spine, compares documents under their contract
precedence rules, challenges candidate findings, and leaves decisions to the reviewing officer.
It is not a chatbot and does not auto-approve or take action.

## Trust and data handling

- Machine findings are for officer review; synthetic results are labelled `SYNTHETIC`.
- Values and chainages use exact decimal arithmetic; models do not decide compliance, severity,
  arithmetic, or precedence.
- Sample material stays outside the repository and is never sent to hosted services or used for
  training. This prototype confers no right or preference in any NHAI procurement.

## Quick start

```bash
make bootstrap          # uv sync --python 3.12
make verify-fast        # lint, types, tests, contract/confidentiality/licence checks
make demo               # boot the local API and print /api/meta
```

## Project status

This checkout is at P0: contracts v1.0.0 are frozen and the L0A tooling skeleton exists
(uv project, API hello, CLI stub, Make targets, contract/scope/confidentiality/licence checks).
Feature work starts in P1 against the frozen contracts.
See [AGENTS.md](AGENTS.md) and the [P0/P1 phase plans](orchestration/plans/) for working rules
and current scope. The implementation-plan source is not yet included in this public checkout
because it still needs a Strict Mode S review.
