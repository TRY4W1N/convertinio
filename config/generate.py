import argparse
import shutil
from pathlib import Path
from typing import Any

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT_DIR = Path(__file__).resolve().parents[1]
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
VALUE_ENV = Environment(undefined=StrictUndefined)


def _load_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError("Config must be a YAML mapping at top-level")
    return data


def _merge_common(common: dict[str, Any], overrides: dict[str, Any]) -> dict[str, Any]:
    merged = dict(common)
    merged.update(overrides)
    return merged


def _render_value(value: Any, context: dict[str, Any]) -> Any:  # noqa: ANN401
    if isinstance(value, str) and "{{" in value:
        return VALUE_ENV.from_string(value).render(context)
    return value


def _render_data(data: Any, context: dict[str, Any]) -> Any:  # noqa: ANN401
    if isinstance(data, dict):
        return {key: _render_data(value, context) for key, value in data.items()}
    if isinstance(data, list):
        return [_render_data(item, context) for item in data]
    return _render_value(data, context)


def _format_env_value(value: Any) -> str:  # noqa: ANN401
    if isinstance(value, bool):
        return "true" if value else "false"
    text = str(value)
    if any(ch in text for ch in (" ", "\t")):
        escaped = text.replace('"', '\\"')
        return f'"{escaped}"'
    return text


def _render_env(path: Path, items: dict[str, Any]) -> None:
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
    template = env.get_template("env.j2")
    rendered = template.render(
        items=[(key, _format_env_value(items[key])) for key in items]
    )
    path.write_text(rendered + "\n", encoding="utf-8")


def _ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _build_service_envs(config: dict[str, Any], build_dir: Path) -> None:
    common = config.get("common", {}) or {}
    services = config.get("services", {}) or {}
    infrastructure = config.get("infrastructure", {}) or {}
    if not isinstance(common, dict) or not isinstance(services, dict):
        raise ValueError("common and services must be YAML mappings")

    common = _render_data(common, {"common": common})
    common = _render_data(common, {"common": common})

    for service_name, overrides in services.items():
        if not isinstance(overrides, dict):
            raise ValueError(f"services.{service_name} must be a mapping")
        render_context = {
            "common": common,
            "service": overrides,
            "services": services,
            "infrastructure": infrastructure,
        }
        overrides = _render_data(overrides, render_context)
        merged = _merge_common(common, overrides)
        merged.setdefault("SERVICE_NAME", service_name)
        merged = _render_data(
            merged,
            {
                "common": common,
                "service": merged,
                "services": services,
                "infrastructure": infrastructure,
            },
        )
        _render_env(build_dir / f".env.{service_name}", merged)


def _build_infra_envs(config: dict[str, Any], build_dir: Path) -> None:
    common = config.get("common", {}) or {}
    infrastructure = config.get("infrastructure", {}) or {}
    if not isinstance(common, dict) or not isinstance(infrastructure, dict):
        raise ValueError("common and infrastructure must be YAML mappings")

    common = _render_data(common, {"common": common})
    common = _render_data(common, {"common": common})

    for infra_name, values in infrastructure.items():
        if not isinstance(values, dict):
            raise ValueError(f"infrastructure.{infra_name} must be a mapping")
        values = _render_data(
            values,
            {
                "common": common,
                "infrastructure": infrastructure,
                "infra": values,
            },
        )
        _render_env(build_dir / f".env.{infra_name}", values)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config",
        default=str(Path(__file__).resolve().parent / "config.yaml"),
        help="Path to config.yaml",
    )
    parser.add_argument(
        "--output",
        default=str(ROOT_DIR / "build"),
        help="Output directory for generated files",
    )
    args = parser.parse_args()

    config = _load_config(Path(args.config))
    build_dir = Path(args.output)
    if build_dir.exists():
        shutil.rmtree(build_dir)
    _ensure_dir(build_dir)

    _build_service_envs(config, build_dir)
    _build_infra_envs(config, build_dir)


if __name__ == "__main__":
    main()
