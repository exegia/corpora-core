# Doc4CF tools

Run from the repository root with Python 3.13 and uv. Install the locked worker once:

```sh
uv sync --locked --project packages/doc4cf-tools
```

For a converted TEI bundle, pass its `tf` directory and a new output directory:

```sh
uv run --offline --locked --project packages/doc4cf-tools corpora-doc4cf validate-tei /path/to/bundle/tf /tmp/tei-report
```

`inventory.json` follows the upstream dataset inventory schema. `verdict.json` records
the source digest and reports observed versus expected coverage. Exit status 1
with a verdict means a TEI rule failed. Redirecting a local reference to a different
paragraph can preserve counts and endpoint types. Detecting that change requires
comparing the edge against the source XML in a source-fidelity check.

The same command accepts `inventory` for any TF dataset, `site` for the HTML
reference, audit and knowledge graph, and `markdown` for the site plus Markdown
feature pages. These operations run offline by default. `analyze` explicitly
requires a model and creates Doc4CF dataset context and feature-family analysis
files. Use `--provider`, `--model`, and a private `--cache` directory for repeat
model runs. Provider credentials come from the selected provider's environment
variable. The model receives corpus evidence.

The worker stages only regular TF files in a temporary directory and puts its
output outside the corpus. Its locked Doc4CF revision uses Context-Fabric
0.5.8. The TEI converter keeps its own interpreter and dependencies.

Run the converter and worker fixture checks together:

```sh
uv run --locked --project packages/doc4cf-tools python -m unittest discover -s packages/doc4cf-tools/tests
```
