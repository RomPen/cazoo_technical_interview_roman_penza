.PHONY: sync test lint format typecheck check pipeline dashboard

# Part 2 is its own uv project; --directory runs each command from inside it.
UV := uv --directory part2-coding

sync:
	$(UV) sync

# Reads part2-coding/data/knmi.parquet and writes CSVs to part2-coding/data/output/.
# Pass options through ARGS, e.g. make pipeline ARGS="--min-coverage 0.9"
pipeline:
	$(UV) run heatwaves $(ARGS)

# Serves the results from part2-coding/data/output/ at http://localhost:8501 (run make pipeline first).
dashboard:
	$(UV) run streamlit run src/heatwaves/dashboard.py \
		--server.headless true --browser.gatherUsageStats false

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
