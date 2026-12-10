.PHONY: help sync test integration lint format typecheck check pipeline dashboard \
	docker-build docker-pipeline docker-dashboard

.DEFAULT_GOAL := help

# Part 2 is its own uv project; --directory runs each command from inside it.
UV := uv --directory part2-coding

IMAGE := heatwaves
DATA_MOUNT := -v "$(CURDIR)/part2-coding/data:/app/data"

# Lists every target that has a "## description" after its name.
help: ## Show this list of commands
	@awk 'BEGIN {FS = ":.*## "} /^[a-z-]+:.*## / {printf "  \033[36m%-17s\033[0m %s\n", $$1, $$2}' \
		$(MAKEFILE_LIST)

sync: ## Install dependencies with uv
	$(UV) sync

# Pass options through ARGS, e.g. make pipeline ARGS="--min-coverage 0.9"
pipeline: ## Find heatwaves and coldwaves; writes CSVs to part2-coding/data/output/
	$(UV) run heatwaves $(ARGS)

dashboard: ## Serve the results at http://localhost:8501 (run make pipeline first)
	$(UV) run streamlit run src/heatwaves/dashboard.py \
		--server.headless true --browser.gatherUsageStats false

# The Docker targets need a running Docker daemon, e.g. colima start.
docker-build: ## Build the Docker image
	docker build -t $(IMAGE) part2-coding

docker-pipeline: docker-build ## Run the pipeline in Docker (accepts ARGS too)
	docker run --rm $(DATA_MOUNT) $(IMAGE) pipeline $(ARGS)

docker-dashboard: docker-build ## Serve the dashboard from Docker at http://localhost:8501
	docker run --rm -p 8501:8501 $(DATA_MOUNT) $(IMAGE) dashboard

test: ## Run pytest (unit tests; no network needed)
	$(UV) run pytest

# -rs prints the reason when the test is skipped (no data file, or KNMI unreachable).
integration: ## Run the pipeline on the real data and compare with KNMI's website
	$(UV) run pytest -m integration -rs

lint: ## Check linting and formatting
	$(UV) run ruff check .
	$(UV) run ruff format --check .

format: ## Apply lint fixes and formatting
	$(UV) run ruff check --fix .
	$(UV) run ruff format .

typecheck: ## Type check with mypy in strict mode
	$(UV) run mypy

check: lint typecheck test ## Run lint, type checks and tests (what CI runs)
