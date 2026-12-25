# Development

Requires Python 3.10+. Runtime dependencies are standard-library only.

Create a virtual environment, install with the dev extra, then run:

~~~bash
ruff check .
ruff format --check .
pytest
python -m build
~~~

The project is editor-independent and can be opened in any Python-capable editor. Tests use synthetic fixtures. Do not commit personal data, credentials, or private case material. Keep core operations network-free and preserve explicit provenance and uncertainty.
