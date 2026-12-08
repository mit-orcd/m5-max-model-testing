# AMD top 13 coverage run

The ranking was frozen from the AMD coding results at commit `761a9b3`. The model manifest records each revision and weight checksum. The evaluator scripts used that same repository commit.

Brutal prompt framing uses six tasks, four conditions and four samples per task. Each condition uses the same four seeds (42 through 45) at temperature 0.7. Basic quality uses its existing three-trial schedule. Laguna-S concurrency uses eight server slots with 16,384 tokens per slot. Perplexity uses 50 chunks of the WikiText-2 raw test split, context 512 and seed 0. The result logs include the corpus checksum.

[AMD top 13 coverage](https://mit-orcd.github.io/m5-max-model-testing/results-strix/coverage.html#top13)
