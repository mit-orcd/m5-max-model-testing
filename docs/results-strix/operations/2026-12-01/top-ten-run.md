# Top-ten operations follow-up

Selected from the Radeon 8060S coding-total ranking in commit c64e3c7. Full 48-case runs use temperature 0, seed 42, one 16,384-token slot and 4,096 completion tokens. Model response failures and truncations remain in the scores. No scores were selected or retried to improve ranking.

Exact Hugging Face revisions, file SHA256 values, server commands and runtime fingerprints are embedded in each result JSON. Laguna XS uses the Linux XS 2.1 weights, published as laguna21 to avoid confusing them with XS.2.

| Target | Outcome |
|---|---|
| gptoss | complete: 48 cases completed |
| gemma | complete: 48 cases completed |
| glm-flash | complete: 48 cases completed |
| qwen27 | complete: 48 cases completed |
| coder-next | failed: CalledProcessError: Command '['curl', '-fL', '--retry', '5', '--retry-delay', '5', '--connect-timeout', '30', '-C', '-', '-o', '/home/maik/tmp/m5-operations-top10.ssNzPOCh/models/coder-next/Qwen3-Coder-Next-Q4_K_M.partial', 'https://huggingface.co/unsloth/Qwen3-Coder-Next-GGUF/resolve/ce09c67b53bc8739eef83fe67b2f5d293c270632/Qwen3-Coder-Next-Q4_K_M.gguf']' returned non-zero exit status 92. |
| gptoss120 | complete: 48 cases completed |
| laguna | complete: 48 cases completed |
| laguna-s | failed: RuntimeError: server exited 1; see server log |
| nemotron3 | failed: CalledProcessError: Command '['curl', '-fL', '--retry', '5', '--retry-delay', '5', '--connect-timeout', '30', '-C', '-', '-o', '/home/maik/tmp/m5-operations-top10.ssNzPOCh/models/nemotron3/NVIDIA-Nemotron-3-Super-120B-A12B-UD-Q4_K_M-00003-of-00003.partial', 'https://huggingface.co/unsloth/NVIDIA-Nemotron-3-Super-120B-A12B-GGUF/resolve/036038fb30334a2d56a146c6f0d4871ab5edccbb/UD-Q4_K_M/NVIDIA-Nemotron-3-Super-120B-A12B-UD-Q4_K_M-00003-of-00003.gguf']' returned non-zero exit status 92. |
| qwen38flash | failed: CalledProcessError: Command '['curl', '-fL', '--retry', '5', '--retry-delay', '5', '--connect-timeout', '30', '-C', '-', '-o', '/home/maik/tmp/m5-operations-top10.ssNzPOCh/models/qwen38flash/Qwen3.8-Flash-Next-UD-Q2_K_XL-00002-of-00004.partial', 'https://huggingface.co/unsloth/qwen3.8-flash-next-GGUF/resolve/f5d175de2cf7f720d45d6064019a81fcf056e986/UD-Q2_K_XL/Qwen3.8-Flash-Next-UD-Q2_K_XL-00002-of-00004.gguf']' returned non-zero exit status 92. |
