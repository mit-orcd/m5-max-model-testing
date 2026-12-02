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
| laguna-s | failed: RuntimeError: server exited 1; see server log |
| nemotron3 | failed: RuntimeError: server exited 1; see server log |
| qwen38flash | failed: CalledProcessError: Command '['curl', '--http1.1', '--retry-all-errors', '-fL', '--retry', '5', '--retry-delay', '5', '--connect-timeout', '30', '-C', '-', '-o', '/home/maik/tmp/m5-operations-top10.ssNzPOCh/models/qwen38flash/Qwen3.8-Flash-Next-UD-Q2_K_XL-00002-of-00004.partial', 'https://huggingface.co/unsloth/qwen3.8-flash-next-GGUF/resolve/f5d175de2cf7f720d45d6064019a81fcf056e986/UD-Q2_K_XL/Qwen3.8-Flash-Next-UD-Q2_K_XL-00002-of-00004.gguf']' returned non-zero exit status 6. |
