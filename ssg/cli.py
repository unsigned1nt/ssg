import argparse
from pathlib import Path

from .build import build_site
from .config import load_config


def main() -> None:
    parser = argparse.ArgumentParser(description='Build Markdown pages into HTML')
    parser.add_argument('--config', default='ssg.yml', help='YAML configuration file')
    parser.add_argument('--pages')
    parser.add_argument('--static')
    parser.add_argument('--template')
    parser.add_argument('--output')
    args = parser.parse_args()

    config = load_config(Path(args.config))

    def override(value: str | None, fallback: Path) -> Path:
        if value is None:
            return fallback
        path = Path(value)
        return path if path.is_absolute() else Path(args.config).parent / path

    build_site(
        config.site,
        override(args.pages, config.pages),
        override(args.static, config.static),
        override(args.template, config.template),
        override(args.output, config.output),
    )
