PYTHON ?= python3

.PHONY: verify-detection test reproduce verify

verify-detection:
	cd detection_pipeline && $(PYTHON) src/build_sections.py --verify
	cd detection_pipeline && $(PYTHON) src/verify_offsets.py

test:
	$(PYTHON) -m unittest discover -s tests -v

reproduce:
	$(PYTHON) run_all.py

verify:
	$(PYTHON) src/verify_release.py
