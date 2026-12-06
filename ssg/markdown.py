import html
import re
import xml.etree.ElementTree as etree

import markdown
from markdown.blockprocessors import BlockProcessor
from markdown.extensions import Extension
from markdown.preprocessors import Preprocessor
from markdown.postprocessors import Postprocessor


MD_EXTENSIONS = ['fenced_code', 'tables', 'toc', 'sane_lists']
LIST_ITEM_RE = re.compile(r'^(?P<indent> {0,3})(?:[-+*]|\d+[.)])\s+')

MATH_RE = re.compile(
    r'(?P<display_dollar>\$\$.+?\$\$)'
    r'|(?P<display_bracket>\\\[.+?\\\])'
    r'|(?P<inline_paren>\\\(.+?\\\))'
    r'|(?P<inline_dollar>(?<![\\$])\$(?!\$)(?:\\.|[^$\\\n])+?(?<!\\)\$(?!\$))',
    re.DOTALL,
)


class MathPreprocessor(Preprocessor):
    def run(self, lines: list[str]) -> list[str]:
        store: list[str] = []

        def replace(match: re.Match) -> str:
            store.append(html.escape(match.group(0), quote=False))
            return f'@@MATH{len(store) - 1}@@'

        self.md._ssg_math = store
        return MATH_RE.sub(replace, '\n'.join(lines)).split('\n')


class MathPostprocessor(Postprocessor):
    def run(self, text: str) -> str:
        for index, value in enumerate(getattr(self.md, '_ssg_math', [])):
            text = text.replace(f'@@MATH{index}@@', value)
        return text


class MathExtension(Extension):
    def extendMarkdown(self, md: markdown.Markdown) -> None:
        md.preprocessors.register(MathPreprocessor(md), 'ssg-math', 35)
        md.postprocessors.register(MathPostprocessor(md), 'ssg-math', 5)


class ListBoundaryPreprocessor(Preprocessor):
    """Allow a list to start immediately after a paragraph."""

    def run(self, lines: list[str]) -> list[str]:
        normalized: list[str] = []
        in_fence = False

        for line in lines:
            if re.match(r'^\s*(```|~~~)', line):
                in_fence = not in_fence

            item = LIST_ITEM_RE.match(line)
            if (
                item
                and not in_fence
                and item.group('indent') == ''
                and normalized
                and normalized[-1].strip()
                and not LIST_ITEM_RE.match(normalized[-1])
            ):
                normalized.append('')
            normalized.append(line)

        return normalized


class ListExtension(Extension):
    def extendMarkdown(self, md: markdown.Markdown) -> None:
        md.preprocessors.register(
            ListBoundaryPreprocessor(md),
            'ssg-list-boundaries',
            40,
        )


ADMONITION_START = re.compile(
    r'^>\s*\[!(?P<type>[A-Za-z][\w-]*)\](?:[ \t]+(?P<title>[^\n]*))?$'
)


class AdmonitionProcessor(BlockProcessor):
    def test(self, parent: etree.Element, block: str) -> bool:
        return bool(ADMONITION_START.match(block.split('\n', 1)[0]))

    def run(self, parent: etree.Element, blocks: list[str]) -> bool:
        block = blocks.pop(0)
        lines = block.splitlines()
        match = ADMONITION_START.match(lines[0])
        if not match:
            return False

        body = '\n'.join(re.sub(r'^>[ \t]?', '', line) for line in lines[1:])
        admonition = etree.SubElement(
            parent,
            'div',
            {'class': f"admonition {match.group('type').lower()}"},
        )
        title = etree.SubElement(admonition, 'div', {'class': 'admonition-title'})
        title.text = match.group('title') or match.group('type').capitalize()

        nested = markdown.Markdown(
            extensions=[AdmonitionExtension(), ListExtension(), MathExtension(), *MD_EXTENSIONS]
        )
        nested.convert(body)
        for child in list(nested.parser.root):
            admonition.append(child)
        return True


class AdmonitionExtension(Extension):
    def extendMarkdown(self, md: markdown.Markdown) -> None:
        md.parser.blockprocessors.register(
            AdmonitionProcessor(md.parser),
            'ssg-admonition',
            175,
        )


def render_markdown(source: str) -> str:
    return markdown.markdown(
        source,
        extensions=[AdmonitionExtension(), ListExtension(), MathExtension(), *MD_EXTENSIONS],
    )
