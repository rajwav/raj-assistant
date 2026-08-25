.PHONY: help test run backup restore lint clean

help:
	@echo "RAJ OS (Personal AI Operating System) Make Commands:"
	@echo "  make test      - Run all pytest test suites"
	@echo "  make run       - Launch the RAJ OS Interactive CLI"
	@echo "  make backup    - Create an encrypted snapshot backup of the system memory"
	@echo "  make clean     - Clean temporary Python caches and build artifacts"

test:
	python3 -m pytest -v tests/

run:
	python3 -m apps.cli.main

backup:
	python3 -m core.backup.backup_manager create --encrypt

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
