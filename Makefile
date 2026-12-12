# Entry points for the benchmark. `make help` lists them.
PY      := .venv/bin/python
MODELS  ?=
TAG     ?= q06b
N       ?= 8
LOOPS   ?= 0
BOUNDS  ?= 1,2,5,10,20,50

.PHONY: help all setup setup-gen models check tables generate grade clean-tmp

help:
	@echo "make all          setup + models + check (tools, Python env, all seven models, smoke test)"
	@echo "make setup        Wonda submodule, ESBMC 8.6, UAutomizer, .venv  (no GPU needed)"
	@echo "make check        grade three invariants with both tools, compare with recorded verdicts"
	@echo "make tables       rebuild results/final/ from the committed verdict files"
	@echo "make models       download the models in models.json (about 29 GB); MODELS='q06b wonda06' for a subset"
	@echo "make setup-gen    also install vLLM into .venv-gen (for sampling; needs an NVIDIA GPU)"
	@echo "make generate     sample invariants: TAG=q06b N=8 [LOOPS=5] -> runs/TAG/candidates.jsonl"
	@echo "make grade        grade runs/TAG/candidates.jsonl with ESBMC (BOUNDS) and UAutomizer, print a summary"

all: setup models check

setup:
	scripts/setup.sh

setup-gen:
	scripts/setup.sh --gen

models: $(PY)
	$(PY) scripts/download_models.py $(MODELS)

check: $(PY)
	$(PY) scripts/check_setup.py

tables: $(PY)
	$(PY) src/final_tables.py > /dev/null
	$(PY) src/final_figures.py
	@echo "wrote results/final/; 'git status results/final' shows whether anything changed"

generate: $(PY)
	scripts/gen_batch.sh $(TAG) $(N) 0.85 $(LOOPS)

grade: $(PY)
	cd src && ../$(PY) run_cheap.py ../runs/$(TAG)/candidates.jsonl ../runs/$(TAG)/cheap.jsonl $(BOUNDS)
	cd src && ../$(PY) run_full.py ../runs/$(TAG)/candidates.jsonl ../runs/$(TAG)/full.jsonl
	$(PY) scripts/summarize_run.py runs/$(TAG)

clean-tmp:
	rm -rf runs/tmp

$(PY):
	@echo "no .venv yet: run 'make setup' first" >&2; exit 1
