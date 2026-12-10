.PHONY: sync test lint format typecheck check pipeline dashboard \
	docker-build docker-pipeline docker-dashboard

# Part 2 is its own uv project; --directory runs each command from inside it.
UV := uv --directory part2-coding

IMAGE := heatwaves
DATA_MOUNT := -v "$(CURDIR)/part2-coding/data:/app/data"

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

# The same two commands in Docker (needs a running Docker daemon, e.g. colima start).
docker-build:
	docker build -t $(IMAGE) part2-coding

docker-pipeline: docker-build
	docker run --rm $(DATA_MOUNT) $(IMAGE) pipeline $(ARGS)

docker-dashboard: docker-build
	docker run --rm -p 8501:8501 $(DATA_MOUNT) $(IMAGE) dashboard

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
