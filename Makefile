.PHONY: sync test lint format typecheck check

# Part 2 lives in its own uv project; these targets run there.
PART2 := part2-coding

sync:
	cd $(PART2) && uv sync

test lint format typecheck check:
	$(MAKE) -C $(PART2) $@
