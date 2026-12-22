PYTHON := $(shell if [ -x .venv/bin/python ]; then echo .venv/bin/python; else echo python3; fi)

.PHONY: install run test

install:
	python3 -m venv .venv
	.venv/bin/pip install -r requirements.txt

run:
	$(PYTHON) -m uvicorn src.app:app --host $${HOST:-0.0.0.0} --port $${PORT:-8000}

test:
	$(PYTHON) -m pytest -v
