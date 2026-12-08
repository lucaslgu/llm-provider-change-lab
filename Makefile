PYTHON ?= python3
.PHONY: reproduce native demo test
reproduce:
	@if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then \
		mkdir -p results && docker compose run --rm --build --user "$$(id -u):$$(id -g)" -e HOME=/tmp pilot; \
	else \
		$(PYTHON) -m lab.pilot --engine python; \
	fi

native:
	$(PYTHON) -m lab.pilot --engine python

demo:
	docker compose up --build demo

test:
	$(PYTHON) -m pytest -q tests
