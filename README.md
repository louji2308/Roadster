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

## Project status

This checkout is at P0 bootstrap. Contracts and orchestration tooling are being established.
The `make demo` and verification commands described by the plan are not available yet.
See [AGENTS.md](AGENTS.md) and the [P0/P1 phase plans](orchestration/plans/) for working rules
and current scope. The implementation-plan source is not yet included in this public checkout
because it still needs a Strict Mode S review.

Module docs: [tooling](docs/modules/tooling.md) · phase reports: [P0](docs/reports/P0/).
