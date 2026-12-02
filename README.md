# Plot Density: Events and Closure in Public Plot Summaries

Defines plot density (events per unit of summary text or runtime) and closure (the share of opened narrative questions answered within a work) on a graph and category model of narrative, codes Wikipedia plot summaries of thirty television episodes, films and works of prose fiction with language models, and tests whether summary-based density is a property of the works or of the summaries.

[Read the paper](https://piatra.institute/papers/plot-density.pdf)

## Build

```bash
uv run build.py          # -> paper/PAPER.pdf
```

Requires `pandoc` and `xelatex` on PATH. From the workspace you can also run `papers build plot-density`.

The data fetch, model coding and recorded analysis are described in `simulation/README.md`. `scripts/audit_numbers.py` checks that every numeral in the manuscript lies inside a bound claim passage.
