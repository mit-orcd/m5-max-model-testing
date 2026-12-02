# Nemotron 3.5 Super VL operations evaluation

NVIDIA Nemotron 3.5 Super VL 120B-A12B, Unsloth UD-Q4_K_XL, evaluated on AMD after a successful text-response compatibility probe. This tests text-only operations capabilities, not vision. Results join the existing comparison batch; actual start and finish timestamps are in the raw JSON. Full 48-case runs use temperature 0, seed 42, one 16,384-token slot and 4,096 completion tokens. Model response failures and truncations remain in the scores. No scores were selected or retried to improve ranking.

Exact Hugging Face revisions, file SHA256 values, server commands and runtime fingerprints are embedded in each result JSON.

| Target | Outcome |
|---|---|
| nemotron35-super-vl | complete: 48 cases completed |
