import html
import re
from pathlib import Path


KATEX_HEAD = '''
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"
    onload="renderMathInElement(document.body, {
        delimiters: [
            {left: '$$', right: '$$', display: true},
            {left: '\\\\[', right: '\\\\]', display: true},
            {left: '\\\\(', right: '\\\\)', display: false},
            {left: '$', right: '$', display: false}
        ]
    });"></script>
'''


def metadata_value(metadata: dict, key: str, default: str = '') -> str:
    value = metadata.get(key, default)
    if isinstance(value, (list, tuple)):
        return ', '.join(str(item) for item in value)
    return str(value)


INCLUDE_RE = re.compile(r'\{\{\s*include\s+"(?P<path>[^"]+)"\s*\}\}')
EXPRESSION_RE = re.compile(r'\{\{\s*(?P<name>[A-Za-z][\w.]*)\s*\}\}')


def expand_includes(
    template_text: str,
    include_root: Path,
    include_stack: tuple[Path, ...] = (),
) -> str:
    def include(match: re.Match) -> str:
        relative_path = Path(match.group('path'))
        path = (include_root / relative_path).resolve()
        root = include_root.resolve()
        if path != root and root not in path.parents:
            raise ValueError(f'Template include escapes site directory: {path}')
        if path in include_stack:
            chain = ' -> '.join(
                str(item.relative_to(root)) for item in (*include_stack, path)
            )
            raise ValueError(f'Include cycle detected: {chain}')
        try:
            included_text = path.read_text(encoding='utf-8')
        except OSError as error:
            chain = ' -> '.join(
                str(item.relative_to(root)) for item in (*include_stack, path)
            )
            raise ValueError(f'Unable to read included template: {chain}') from error
        return expand_includes(included_text, root, (*include_stack, path))

    return INCLUDE_RE.sub(include, template_text)


def expand_expressions(template_text: str, values: dict[str, str]) -> str:
    def expression(match: re.Match) -> str:
        name = match.group('name')
        if name not in values:
            raise ValueError(f'Unknown template expression: {name}')
        return values[name]

    return EXPRESSION_RE.sub(expression, template_text)


def metadata_fragment(metadata: dict) -> str:
    date = metadata_value(metadata, 'date', metadata_value(metadata, 'published'))
    author = metadata_value(metadata, 'author')
    reading_time = metadata_value(
        metadata, 'read_time', metadata_value(metadata, 'reading_time')
    )
    tags = metadata.get('tags', metadata.get('tag', []))
    if isinstance(tags, str):
        tags = [tags]
    if not isinstance(tags, (list, tuple)):
        tags = []

    detail_items = ''.join(
        f'<span class="page-meta-item">{html.escape(value)}</span>'
        for value in (date, f'by {author}' if author else '', reading_time)
        if value
    )
    tag_markup = ''.join(
        f'<li>{html.escape(str(tag))}</li>'
        for tag in tags
        if str(tag).strip()
    )
    details = ''
    if tag_markup:
        details += (
            f'<div class="page-tags"><ul class="page-tag-list">{tag_markup}</ul></div>'
        )
    if detail_items:
        details = f'<div class="page-meta-details">{detail_items}</div>' + details
    return f'<div class="page-meta">{details}</div>' if details else ''


def fill_template(
    template_text: str,
    metadata: dict,
    title: str,
    content: str,
    include_root: Path | None = None,
    site_root: str = '',
) -> str:
    if include_root is not None:
        template_text = expand_includes(template_text, include_root)

    values = {
        'TITLE': title,
        'DATE': metadata_value(metadata, 'date', metadata_value(metadata, 'published')),
        'TAG': metadata_value(metadata, 'tag', metadata_value(metadata, 'tags')),
        'AUTHOR': metadata_value(metadata, 'author'),
        'READ_TIME': metadata_value(
            metadata, 'read_time', metadata_value(metadata, 'reading_time')
        ),
    }
    template_values = {
        'site_root': site_root,
        'meta': metadata_fragment(metadata),
        'title': html.escape(values['TITLE']),
        'date': html.escape(values['DATE']),
        'tag': html.escape(values['TAG']),
        'author': html.escape(values['AUTHOR']),
        'read_time': html.escape(values['READ_TIME']),
        'content': content,
    }
    template_values.update(
        {
            f'metadata.{key}': html.escape(metadata_value(metadata, key))
            for key in metadata
            if re.fullmatch(r'[A-Za-z]\w*', str(key))
        }
    )
    output = expand_expressions(template_text, template_values)

    output = re.sub(
        r'<title>.*?</title>',
        lambda _: f'<title>{html.escape(title)}</title>',
        output,
        count=1,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if '{{ content }}' not in template_text:
        output = re.sub(r'</body>', lambda _: content + '\n</body>', output, count=1)
    if 'katex' not in output.lower():
        output = re.sub(r'</head>', lambda _: KATEX_HEAD + '</head>', output, count=1)
    return output
