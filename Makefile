PYTHON ?= python3
.PHONY: reproduce native demo test
reproduce:
	docker compose run --rm --build pilot

native:
	$(PYTHON) -m lab.pilot --engine python

demo:
	docker compose up --build demo

test:
	$(PYTHON) -m pytest -q tests
