include .env
export

lint:
	mypy . --config-file=../pyproject.toml --strict

clean:
	find -depth -type d -name .mypy_cache -exec rm -r '{}' +
	pyclean . --debris

run:
	python -m manager.main
