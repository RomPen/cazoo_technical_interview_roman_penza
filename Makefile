.PHONY: sync test lint format typecheck check

# Part 2 is its own uv project; --directory runs each command from inside it.
UV := uv --directory part2-coding

sync:
	$(UV) sync

test:
	$(UV) run pytest

lint:
	$(UV) run ruff check .
	$(UV) run ruff format --check .

format:
	$(UV) run ruff check --fix .
	$(UV) run ruff format .

typecheck:
	$(UV) run mypy

check: lint typecheck test
