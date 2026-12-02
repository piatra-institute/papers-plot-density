# Simulation: plot density and closure on coded plot summaries

Three separate steps. Only the third is the recorded run.

1. `fetch_corpus.py` fetches the plot sections of the thirty works listed in `works.json` through the MediaWiki API (English current revision, English revision current on 1 December 2016, English episode-table summary for television, German current revision) and runtimes from Wikidata or article infoboxes. It writes `data/corpus/` (text, extracted HTML, page title, revision ID and timestamp per record) and `data/corpus/manifest.json` with SHA-256 hashes. Wikipedia text is CC BY-SA 4.0; Wikidata is CC0.
2. `code_events.py` sends each frozen summary to the `claude` CLI (pinned model, effort low, no tools, no session persistence, stdin closed) with the codebook in the script, and freezes the raw JSON output under `data/coding/<model>__<pass>/<source>/`. Passes used: `claude-opus-5-5__main` on all texts, `claude-sonnet-5-5__main` on the English current and episode-table texts, and `claude-opus-5-5__retest` on ten works drawn with `random.Random(20261202).sample` from the English current texts. An unparseable response is kept as `*.invalid-1.json` and recoded once. `data/spotcheck.json` holds the author's event-by-event check of two primary codings.
3. `run_all.py` reads only frozen files, verifies every coding against the SHA-256 of its summary, and writes `output/results.json`, `output/execution.json` and `output/fig_density.png`.

```sh
uv lock
uv run pytest -q tests
uv run python run_all.py
```

From the archive root the recorded run is:

```sh
./papers run plot-density --id analysis --cwd simulation --artifact simulation/output/results.json \
  --input simulation/data/corpus/manifest.json --input simulation/data/corpus/runtimes.json \
  --input simulation/data/coding/coding-manifest.json --input simulation/data/spotcheck.json \
  -- uv run python run_all.py
```
