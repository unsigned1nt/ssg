import re
from pathlib import Path

import yaml


FRONTMATTER_RE = re.compile(r'\A---\s*\n(.*?)\n---\s*\n?', re.DOTALL)


def parse_source(path: Path) -> tuple[dict, str]:
    text = path.read_text(encoding='utf-8')
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text

    metadata = yaml.safe_load(match.group(1)) or {}
    if not isinstance(metadata, dict):
        raise ValueError(f'Frontmatter in {path} must be a YAML mapping')
    return metadata, text[match.end():]
