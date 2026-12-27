PYTHON ?= python3
.PHONY: direct incidents test canary native sanitize lint package demo browser

test:
	$(PYTHON) -W error::ResourceWarning -m unittest discover -s tests -v

incidents:
	$(PYTHON) -m titus demo cases
	$(PYTHON) tools/once_canary.py

canary:
	$(PYTHON) tools/canary.py

native:
	$(PYTHON) tools/canary.py --native

direct:
	$(PYTHON) tools/canary.py --native --direct
	$(PYTHON) tools/once_canary.py --direct
	$(PYTHON) -m titus demo compiler

sanitize:
	CFLAGS="-g -O1 -fno-omit-frame-pointer -fsanitize=address,undefined" UBSAN_OPTIONS=halt_on_error=1 $(PYTHON) -m unittest discover -s tests -v

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

package:
	$(PYTHON) -m build
	$(PYTHON) -m twine check --strict dist/*
	$(PYTHON) tools/check_package.py

demo:
	npm ci --prefix playground --ignore-scripts
	npm run build --prefix playground

browser: demo
	$(PYTHON) tools/browser_canary.py
	$(PYTHON) tools/studio_canary.py

.PHONY: milestones bootstrap
milestones:
	$(PYTHON) tools/milestones.py

bootstrap:
	$(PYTHON) tools/bootstrap.py
