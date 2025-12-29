lint:
	ruff check . --fix
	ruff format .
	mypy . --config-file=../pyproject.toml --strict

clean:
	find -depth -type d -name .mypy_cache -exec rm -r '{}' +
	pyclean . --debris

test:
	pytest tests/ -vs

run:
	set -a; . ./.env; set +a; python -m manager.main
