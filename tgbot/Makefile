lint:
	mypy . --config-file=../pyproject.toml --strict

clean:
	find -depth -type d -name .mypy_cache -exec rm -r '{}' +
	pyclean . --debris

test:
	pytest tests/ -vs --cov=tgbot --cov-report=term-missing --cov-report=html

run:
	set -a; . ./.env; set +a; python -m tgbot.main
