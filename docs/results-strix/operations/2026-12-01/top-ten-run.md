# Top-ten operations follow-up

Selected from the Radeon 8060S coding-total ranking in commit c64e3c7. Full 48-case runs use temperature 0, seed 42, one 16,384-token slot and 4,096 completion tokens. Model response failures and truncations remain in the scores. No scores were selected or retried to improve ranking.

Exact Hugging Face revisions, file SHA256 values, server commands and runtime fingerprints are embedded in each result JSON. Laguna XS uses the Linux XS 2.1 weights, published as laguna21 to avoid confusing them with XS.2.

| Target | Outcome |
|---|---|
| gptoss | complete: 48 cases completed |
| gemma | complete: 48 cases completed |
| glm-flash | complete: 48 cases completed |
| qwen27 | complete: 48 cases completed |
| coder-next | complete: 48 cases completed |
| gptoss120 | complete: 48 cases completed |
| laguna | complete: 48 cases completed |
| laguna-s | complete: 48 cases completed |
| nemotron3 | complete: 48 cases completed |
| qwen38flash | failed: RuntimeError: insufficient disk space with 20 GiB reserve |
