from pathlib import Path
import shutil
import html
import re
from dataclasses import dataclass
from datetime import date, datetime

from .frontmatter import parse_source
from .markdown import render_markdown
from .template import expand_expressions, expand_includes, fill_template, metadata_value


def should_skip(path: Path, metadata: dict | None = None) -> bool:
    """Return whether a source path should be ignored by the build."""
    if any(part.startswith('.') for part in path.parts if part not in {'.', '..'}):
        return True
    if metadata is None:
        return False

    draft = metadata.get('draft', False)
    if isinstance(draft, str):
        draft = draft.strip().lower() in {'true', 'yes', 'on', '1'}
    if draft:
        return True

    published = metadata.get('published')
    return isinstance(published, bool) and not published


def page_paths(pages_dir: Path) -> list[Path]:
    paths = []
    for path in pages_dir.rglob('*.md'):
        if should_skip(path):
            continue
        metadata, _ = parse_source(path)
        if not should_skip(path, metadata):
            paths.append(path)
    return sorted(paths)


def build_post(
    md_path: Path,
    pages_dir: Path,
    template_text: str,
    output_dir: Path,
    template_dir: Path,
    written_paths: set[Path],
) -> None:
    metadata, source = parse_source(md_path)
    title = metadata_value(metadata, 'title', md_path.stem)
    content = render_markdown(source)
    relative_path = md_path.relative_to(pages_dir).with_suffix('.html')
    output_path = _reserve_output_path(output_dir, relative_path, written_paths)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    depth = len(relative_path.parent.parts)
    site_root = '../' * depth
    output_path.write_text(
        fill_template(template_text, metadata, title, content, template_dir, site_root),
        encoding='utf-8',
    )
    print(f'  wrote {output_path}')


def page_date(metadata: dict, source_path: Path) -> tuple[datetime, str]:
    value = metadata.get('date', metadata.get('published'))
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, date):
        parsed = datetime.combine(value, datetime.min.time())
    else:
        text = str(value or '')
        parsed = None
        for format_string in ('%Y-%m-%d', '%d %b %Y', '%b %d, %Y'):
            try:
                parsed = datetime.strptime(text, format_string)
                break
            except ValueError:
                continue
        if parsed is None:
            parsed = datetime.fromtimestamp(source_path.stat().st_mtime)
    return parsed, metadata_value(metadata, 'date', metadata_value(metadata, 'published'))


@dataclass(frozen=True)
class Article:
    title: str
    url: str
    parsed_date: datetime
    display_date: str
    excerpt: str
    tags: tuple[str, ...]


def article_entries(pages_dir: Path) -> list[Article]:
    articles = []
    for path in page_paths(pages_dir):
        metadata, source = parse_source(path)
        parsed_date, display_date = page_date(metadata, path)
        excerpt = metadata_value(metadata, 'excerpt')
        if not excerpt:
            paragraph = re.search(
                r'(?ms)^(?!#|>|```)(\S.*?)(?:\n\s*\n|$)', source
            )
            excerpt = (
                re.sub(r'\s+', ' ', paragraph.group(1)).strip()
                if paragraph else ''
            )
        excerpt = re.sub(r'\[([^]]+)\]\([^)]*\)', r'\1', excerpt)
        excerpt = re.sub(r'[*_`~]', '', excerpt)
        if len(excerpt) > 160:
            excerpt = excerpt[:157].rsplit(' ', 1)[0].rstrip() + '...'
        raw_tags = metadata.get('tags', metadata.get('tag', []))
        if isinstance(raw_tags, str):
            raw_tags = [raw_tags]
        if not isinstance(raw_tags, (list, tuple)):
            raw_tags = []
        tags = tuple(
            str(tag) for tag in raw_tags
            if str(tag).strip()
        )
        articles.append(
            Article(
                title=metadata_value(metadata, 'title', path.stem),
                url=output_url(path.relative_to(pages_dir).with_suffix('.html')),
                parsed_date=parsed_date,
                display_date=display_date,
                excerpt=excerpt,
                tags=tags,
            )
        )
    return sorted(articles, key=lambda article: article.parsed_date, reverse=True)


def article_index_markup(articles: list[Article]) -> str:
    entries = []
    for article in articles:
        tag_markup = ', '.join(
            html.escape(tag) for tag in article.tags
        )
        entries.append(
            f'<li class="page-entry" data-title="{html.escape(article.title, quote=True)}" '
            f'data-search="{html.escape(" ".join(article.tags), quote=True)}">'
            f'<span class="page-entry-date">{html.escape(article.display_date)}</span>'
            f'<a class="page-title" href="{html.escape(article.url, quote=True)}">'
            f'{html.escape(article.title)}</a>'
            f'<p class="page-entry-excerpt">{html.escape(article.excerpt)}</p>'
            f'<span class="page-entry-tags">{tag_markup}</span></li>'
        )
    items = ''.join(entries)
    return f'<ul class="page-list">{items}</ul>' if items else ''


def build_article_index(
    site_dir: Path,
    static_dir: Path,
    output_dir: Path,
    written_paths: set[Path],
    articles: list[Article],
) -> None:
    map_template = static_dir / 'map.html'
    if not map_template.exists():
        raise SystemExit(f'Article index template not found: {map_template}')

    map_page = fill_template(
        map_template.read_text(encoding='utf-8'),
        {'title': 'Articles'},
        'Articles',
        article_index_markup(articles),
        site_dir,
        '',
    )
    output_path = _reserve_output_path(output_dir, Path('map.html'), written_paths)
    output_path.write_text(map_page, encoding='utf-8')


def build_index(
    site_dir: Path,
    static_dir: Path,
    output_dir: Path,
    written_paths: set[Path],
    articles: list[Article],
) -> None:
    source = static_dir / 'index.html'
    index = expand_includes(source.read_text(encoding='utf-8'), site_dir)
    index = expand_expressions(
        index,
        {
            'site_root': '',
            'articles': article_index_markup(articles),
        },
    )
    output_path = _reserve_output_path(output_dir, Path('index.html'), written_paths)
    output_path.write_text(index, encoding='utf-8')


def output_url(relative_path: Path) -> str:
    """Serialize an output-relative path as a browser URL."""
    return relative_path.as_posix()


def _safe_output_path(output_dir: Path, relative_path: Path) -> Path:
    output_path = (output_dir / relative_path).resolve()
    output_root = output_dir.resolve()
    if output_path != output_root and output_root not in output_path.parents:
        raise SystemExit(f'Source path escapes output directory: {relative_path}')
    return output_path


def _reserve_output_path(
    output_dir: Path,
    relative_path: Path,
    written_paths: set[Path],
) -> Path:
    output_path = _safe_output_path(output_dir, relative_path)
    if output_path in written_paths or any(
        parent in written_paths for parent in output_path.parents
    ):
        raise SystemExit(f'Output path collision: {output_path}')
    if any(path.is_relative_to(output_path) for path in written_paths):
        raise SystemExit(f'Output path collision: {output_path}')
    written_paths.add(output_path)
    return output_path


def copy_static(
    site_dir: Path,
    static_dir: Path,
    output_dir: Path,
    written_paths: set[Path],
) -> None:
    for source in sorted(static_dir.rglob('*')):
        if source.is_dir() or source.name.startswith('.'):
            continue
        relative_path = source.relative_to(static_dir)
        if relative_path in {Path('index.html'), Path('map.html')}:
            continue
        output_path = _reserve_output_path(output_dir, relative_path, written_paths)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix.lower() == '.html':
            depth = len(relative_path.parent.parts)
            content = expand_includes(source.read_text(encoding='utf-8'), site_dir)
            content = expand_expressions(
                content,
                {'site_root': '../' * depth},
            )
            output_path.write_text(content, encoding='utf-8')
        else:
            shutil.copy2(source, output_path)


def build_site(
    site_dir: Path,
    pages_dir: Path,
    static_dir: Path,
    template_path: Path,
    output_dir: Path,
) -> None:
    if not template_path.exists():
        raise SystemExit(f'Template not found: {template_path}')
    if not static_dir.is_dir():
        raise SystemExit(f'Static directory not found: {static_dir}')
    pages = page_paths(pages_dir)
    if not pages:
        raise SystemExit(f'No .md files found in {pages_dir}')

    shutil.rmtree(output_dir, ignore_errors=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    written_paths: set[Path] = set()
    copy_static(site_dir, static_dir, output_dir, written_paths)
    template_text = template_path.read_text(encoding='utf-8')
    print(f'Building {len(pages)} page(s)...')
    for page in pages:
        build_post(page, pages_dir, template_text, output_dir, site_dir, written_paths)
    articles = article_entries(pages_dir)
    build_index(site_dir, static_dir, output_dir, written_paths, articles)
    build_article_index(site_dir, static_dir, output_dir, written_paths, articles)
