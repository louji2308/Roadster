# Roadster â€” local-only developer entry points. Python 3.12 via uv unless noted.
UV ?= uv
LANE ?=
BASE ?= origin/main
PHASE ?= 1

.PHONY: help bootstrap envcheck verify-fast verify-lane verify-phase lint format typecheck \
        test contract-check confidentiality-check licence-check scope-check demo sample-export docker-config clean dev

help:
	@grep -E '^[a-z-]+:' Makefile | sed 's/:.*//' | sort | tr '\n' ' '; echo

bootstrap:
	$(UV) sync --python 3.12
	@echo "bootstrap ok - next: make verify-fast"

envcheck:
	bash tools/envcheck.sh

lint:
	$(UV) run ruff check .

format:
	$(UV) run ruff format .

typecheck:
	$(UV) run mypy

test:
	$(UV) run pytest

contract-check:
	$(UV) run python tools/contract_check.py

confidentiality-check:
	$(UV) run python tools/check_confidentiality.py

licence-check:
	$(UV) run python tools/licence_check.py

scope-check:
	@if [ -z "$(LANE)" ]; then echo "usage: make scope-check LANE=L1A"; exit 2; fi
	$(UV) run python tools/scope_check.py --lane $(LANE) --base $(BASE) --plan orchestration/plans/P$(PHASE).plan.md

verify-fast: lint typecheck test contract-check confidentiality-check licence-check

# Avoid recursive make: $(MAKE) breaks when the make path contains a space.
verify-lane: verify-fast
	@if [ -z "$(LANE)" ]; then echo "usage: make verify-lane LANE=L1A"; exit 2; fi
	$(UV) run python tools/scope_check.py --lane $(LANE) --base $(BASE) --plan orchestration/plans/P$(PHASE).plan.md

verify-phase: verify-fast
	@echo "phase gate: add phase-specific acceptance commands from the plan"

demo:
	$(UV) run roadster demo

e2e:
	$(UV) run roadster synth --check --seed 0
	$(UV) run roadster run --seed 0

e2e-extract:
	$(UV) run python tools/e2e_extract.py

sample-recon:
	$(UV) run roadster sample-recon

sample-run:
	$(UV) run roadster sample-run

sample-summary:
	$(UV) run roadster sample-summary

sample-export: sample-run
	$(UV) run roadster sample-export

docker-config:
	docker compose -f docker/compose.yaml config >/dev/null && echo "compose ok"

archive:
	$(UV) run python tools/build_archive.py

clean:
	rm -rf .pytest_cache .mypy_cache .ruff_cache dist build *.egg-info

dev:
	@echo "Starting API server and UI dev server..."
	@uv run roadster serve > /tmp/roadster-api.log 2>&1 &
	@sleep 3
	@cd ui && pnpm dev > /tmp/roadster-ui.log 2>&1 &
	@sleep 5
	@echo "Servers started. API at http://127.0.0.1:8000, UI at http://localhost:5173"
	@echo "Run Ctrl-C to stop both; individual servers can be killed separately."
