# Setup

[Download extension](https://marketplace.visualstudio.com/items?itemName=ms-python.mypy-type-checker)

## What is settings

Make settings folder & file

```bash
mkdir .vscode
code .vscode/settings.json
```

## Root settings

```json
{
    "mypy-type-checker.args": ["--config-file=pyproject.toml"],
    "mypy-type-checker.importStrategy": "fromEnvironment",
    "mypy-type-checker.reportingScope": "workspace",
    "python.analysis.typeCheckingMode": "off",
    "ruff.configuration": "pyproject.toml",
}
```

## Service settings

```json
{
    "mypy-type-checker.args": ["--config-file=../pyproject.toml"],
    "mypy-type-checker.importStrategy": "fromEnvironment",
    "mypy-type-checker.reportingScope": "workspace",
    "python.analysis.typeCheckingMode": "off",
    "ruff.configuration": "../pyproject.toml",
    "python.testing.pytestArgs": [
        "tests"
    ],
    "python.testing.unittestEnabled": false,
    "python.testing.pytestEnabled": true,
}
```

## Common libs settings

```json
{
    "mypy-type-checker.args": ["--config-file=../../pyproject.toml"],
    "mypy-type-checker.importStrategy": "fromEnvironment",
    "mypy-type-checker.reportingScope": "workspace",
    "python.analysis.typeCheckingMode": "off",
    "ruff.configuration": "../../pyproject.toml",
    "python.testing.pytestArgs": [
        "tests"
    ],
    "python.testing.unittestEnabled": false,
    "python.testing.pytestEnabled": true,
}
```
