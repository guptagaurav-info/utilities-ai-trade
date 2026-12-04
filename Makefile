.PHONY: ingest run test
ingest:
	python -m uat.ingest
run:
	python -m uat.pipeline
test:
	python -m pytest -q tests
