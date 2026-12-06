"""FastAPI application for the local-only Roadster officer workbench API."""

from __future__ import annotations

import os

from fastapi import FastAPI, Response

from roadster import CONTRACTS_VERSION

MODE_ENV = "ROADSTER_MODE"


def current_mode() -> str:
    """Return the explicit data mode. Defaults to SYNTHETIC so nothing is unwittingly real."""
    mode = os.environ.get(MODE_ENV, "SYNTHETIC").upper()
    return mode if mode in {"REAL", "SYNTHETIC"} else "SYNTHETIC"


def create_app() -> FastAPI:
    app = FastAPI(
        title="Roadster API",
        version=CONTRACTS_VERSION,
        description="Local-only officer review API. All findings are machine-generated.",
    )

    @app.get("/api/meta")
    def get_meta(response: Response) -> dict[str, str]:
        mode = current_mode()
        response.headers["X-Roadster-Mode"] = mode
        return {"contract_version": CONTRACTS_VERSION, "mode": mode}

    return app


app = create_app()
