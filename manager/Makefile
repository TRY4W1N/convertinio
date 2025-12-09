lint:
	mypy . --config-file=../pyproject.toml --strict

clean:
	find -depth -type d -name .mypy_cache -exec rm -r '{}' +
	pyclean . --debris

test:
	pytest tests/ -vs

run:
	export $$(grep -v '^#' .env | xargs); granian --interface asgi --factory manager.main:create_app --host 127.0.0.1 --port 8000
