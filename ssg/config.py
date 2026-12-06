from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Config:
    site: Path = Path('site')
    pages: Path = Path('site/pages')
    static: Path = Path('site/static')
    template: Path = Path('site/templates/page.html')
    output: Path = Path('public')


def load_config(path: Path) -> Config:
    if not path.exists():
        return Config()

    values = yaml.safe_load(path.read_text(encoding='utf-8')) or {}
    if not isinstance(values, dict):
        raise ValueError(f'Configuration in {path} must be a YAML mapping')

    def resolve(value: str) -> Path:
        candidate = Path(value)
        return candidate if candidate.is_absolute() else path.parent / candidate

    return Config(
        site=resolve(values.get('site', 'site')),
        pages=resolve(values.get('pages', 'site/pages')),
        static=resolve(values.get('static', 'site/static')),
        template=resolve(values.get('template', 'site/templates/page.html')),
        output=resolve(values.get('output', 'public')),
    )
