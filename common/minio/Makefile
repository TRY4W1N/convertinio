clean:
	find -depth -type d -name .mypy_cache -exec rm -r '{}' +
	pyclean . --debris

test:
	pytest tests/ -vs
