.PHONY: sync test lint format typecheck check pipeline

# Part 2 is its own uv project; --directory runs each command from inside it.
UV := uv --directory part2-coding

sync:
	$(UV) sync

# Reads part2-coding/data/knmi.parquet and writes CSVs to part2-coding/data/output/.
# Pass options through ARGS, e.g. make pipeline ARGS="--min-coverage 0.9"
pipeline:
	$(UV) run heatwaves $(ARGS)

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
