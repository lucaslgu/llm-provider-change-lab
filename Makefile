PYTHON ?= python3
.PHONY: reproduce native demo test
reproduce:
	@if command -v docker >/dev/null 2>&1 && docker compose version >/dev/null 2>&1; then \
		docker compose run --rm --build pilot; \
	else \
		$(PYTHON) -m lab.pilot --engine python; \
	fi

native:
	$(PYTHON) -m lab.pilot --engine python

demo:
	docker compose up --build demo

test:
	$(PYTHON) -m pytest -q tests
