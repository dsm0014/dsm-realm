.PHONY: help test demo check image art-check screenshots visual visual-update layout perf smoke
help: ## List targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*## /\t/'

test: ## Offline tests (no cluster, no network)
	python3 -W error::ResourceWarning -m unittest discover -s tests -t .

demo: ## Playground with fake swarm + real executor at http://127.0.0.1:8080 (token: demo)
	python3 -m realm demo 8080 $(if $(SCENARIO),--scenario $(SCENARIO))   # SCENARIO=running|halted|kill-switch

check: ## Syntax check python and js
	python3 -m compileall -q realm tests
	python3 -I tools/check_repo.py
	python3 -I tools/check_sprite_ids.py
	python3 -I tools/check_contrast.py
	python3 -I tools/check_specs.py
	@for f in web/js/*.js web/js/art/*.js; do node --check $$f 2>/dev/null || echo "node not available or syntax error in $$f"; done

image: ## Build the container image (tag realm:dev)
	docker build -t realm:dev .

art-check: ## Check committed sprites against art/manifest.json
	python3 tools/check_art.py

screenshots: ## Render demo scenarios to docs/screenshots (needs Chrome; see tools/screenshots.py)
	python3 tools/screenshots.py

visual: ## Compare demo scenarios at three sizes with tests/visual/baseline (needs Chrome)
	python3 tools/visual.py

visual-update: ## Replace the visual baselines with fresh renders (look at them first)
	python3 tools/visual.py --update

a11y: ## Axe-style audit of four page states, then keyboard, touch, replay and fallback walks, in real Chrome (needs Chrome)
	python3 tools/a11y_check.py
	python3 tools/walk_check.py

layout: ## Check no horizontal scroll and 44 px touch targets in real Chrome (needs Chrome)
	python3 tools/layout_check.py

perf: ## Draw-time benchmark in real Chrome against the spec 20 budgets (needs Chrome)
	python3 tools/perf_check.py

smoke: ## Build the image, start it, check /api/health and the page, stop it (needs Docker; run before a release)
	python3 tools/image_smoke.py
