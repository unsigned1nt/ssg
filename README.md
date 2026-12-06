# Python Static Site Generator

A small Python tool that converts Markdown pages into a static HTML site. It
supports YAML front matter, reusable templates and includes, and copying static
assets into the build output. Very much *work in progress*.

## Requirements

Python 3, Markdown, and PyYAML:

```sh
python3 -m pip install Markdown PyYAML
```

## Usage

Build the site using the settings in `ssg.yml`:

```sh
python3 ssg.py
```

The default build writes to `public/`, replacing its contents on each run.
Paths and the output directory can be changed in `ssg.yml`; the CLI also
supports `--config`, `--pages`, `--static`, `--template`, and `--output`.

## Layout

- `ssg/` — generator implementation
- `site/pages/` — Markdown input pages
- `site/static/` — static files copied to the output
- `site/templates/` — HTML page templates
- `ssg.yml` — build configuration