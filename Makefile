.DEFAULT_GOAL := help
.PHONY: help install sync run test lint format clean

UNAME := $(shell uname)

# On macOS, uv sets UF_HIDDEN on .venv and Python 3.12's site.py silently
# skips .pth files in hidden dirs, breaking the editable install. Strip it
# after every sync. No-op on Linux/Windows.
define unhide_venv
	@if [ "$(UNAME)" = "Darwin" ] && [ -d .venv ]; then \
		chflags -R nohidden .venv; \
	fi
endef

help:  ## Show this help
	@awk 'BEGIN {FS = ":.*##"; printf "Usage: make \033[36m<target>\033[0m\n\nTargets:\n"} /^[a-zA-Z_-]+:.*?##/ { printf "  \033[36m%-10s\033[0m %s\n", $$1, $$2 }' $(MAKEFILE_LIST)

install:  ## First-time setup: create venv, install deps, copy .env
	uv sync --extra dev
	$(call unhide_venv)
	@if [ ! -f .env ]; then cp .env.example .env && echo "Created .env from .env.example"; fi

sync:  ## Re-sync dependencies (run after editing pyproject.toml)
	uv sync --extra dev
	$(call unhide_venv)

run:  ## Start the dictation daemon
	uv run dictation

test:  ## Run the test suite
	uv run pytest

lint:  ## Lint with ruff
	uv run ruff check

format:  ## Format with ruff
	uv run ruff format

clean:  ## Remove build artifacts and caches
	rm -rf .venv .ruff_cache .pytest_cache **/__pycache__ dist build *.egg-info
