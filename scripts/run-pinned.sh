#!/usr/bin/env bash
# Apples-to-apples rerun of one target on this machine.
#
# Everything the harness controls is held fixed, and identical on the Mac,
# the RTX PRO 6000 and Strix Halo:
#   - the selected GGUF and server build (default: the llama-k2 fork;
#     PINNED_SERVER_BIN can select another build, recorded in the results)
#   - -c 16384 --parallel 1 so the whole context is one slot, flash attention on
#   - every trial temperature 0, seed 42 (BENCH_PINNED=1 in bench.py)
#   - C compiled -std=gnu11 so strdup exists on glibc and Apple libc alike
#   - reasoning_effort=none sent on every request, not just the server line
# What it cannot hold fixed is recorded in each result's "harness" block:
# GPU backend (Metal / CUDA / Vulkan), cc, bash, Python.
#
#   scripts/run-pinned.sh mistral-small4
#
# Results: results/pinned/<target>-<suite>.json. Resume-safe.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/scripts/_ports.sh"
[[ -f "$ROOT/scripts/env-strix.sh" && -d /opt/rocm ]] && source "$ROOT/scripts/env-strix.sh"
PY="$ROOT/.venv/bin/python"
OUT="$ROOT/results/pinned"
mkdir -p "$OUT/failures"
cd "$ROOT"

t="${1:?target}"
export BENCH_PINNED=1
export BENCH_SEED="${BENCH_SEED:-42}"

model_of() { "$PY" -c "import sys; sys.path.insert(0,'$ROOT/scripts'); from bench import TARGETS; print(TARGETS['$1']['model'])"; }
port_of()  { "$PY" -c "import sys; sys.path.insert(0,'$ROOT/scripts'); from bench import TARGETS; print(TARGETS['$1']['port'])"; }

MODELS_DIR="${MODELS_DIR:-$HOME/models}"
export MODELS_DIR
shard="$("$PY" - "$t" <<'RESOLVE'
import glob
import os
import sys
sys.path.insert(0, "scripts")
from bench import LINUX, MODELS_DIR, TARGETS
name = sys.argv[1]
pattern = LINUX[name]["model"] if name in LINUX else TARGETS[name]["linux_model"]
hits = sorted(glob.glob(os.path.join(MODELS_DIR, pattern)))
first = [path for path in hits if "00001" in os.path.basename(path)]
print((first or hits or [""])[0])
RESOLVE
)" || exit $?
[[ -f "$shard" ]] || { echo "$t: no GGUF at $shard"; exit 1; }
bin="${PINNED_SERVER_BIN:-${LLAMA_K2_SERVER_BIN:-$HOME/llama-k2/build/bin/llama-server}}"
[[ -x "$bin" ]] || { echo "$t: no server at $bin"; exit 1; }
port="$(port_of "$t")"
alias="$("$PY" -c "import sys; sys.path.insert(0,'$ROOT/scripts'); from bench import pinned_model, TARGETS; print(pinned_model('$t', TARGETS['$t']['model']))")" || exit $?
extra=()
# Mistral and Inkling also set reasoning_effort per request in bench.py.
# Other models can supply a template file in extra_args.
if [[ "$t" == "mistral-small4" || "$t" == "inkling2-mini" ]]; then
  extra=(--chat-template-kwargs '{"reasoning_effort":"none"}')
else
  while IFS= read -r arg; do
    [[ -n "$arg" && "$arg" != "--jinja" ]] && extra+=("$arg")
  done < <("$PY" -c "import shlex,sys; sys.path.insert(0,'scripts'); from bench import LINUX, TARGETS; print('\n'.join(shlex.split(LINUX.get('$t', TARGETS['$t']).get('extra_args',''))))")
fi

echo "===== pinned $t ($(date +%H:%M:%S))"
echo "  server: $bin"
"$bin" --version 2>&1 | head -2 | sed 's/^/  /'
echo "  gguf:   $shard"
echo "  cc:     $(cc --version | head -1)"

if [[ -n "$(lsof -tiTCP:"$port" -sTCP:LISTEN 2>/dev/null)" ]]; then
  echo "  port $port already has a listener" >&2
  exit 1
fi
"$bin" -m "$shard" --alias "$alias" \
  --host 127.0.0.1 --port "$port" -ngl 99 -c 16384 --parallel 1 --flash-attn on \
  --jinja "${extra[@]}" \
  >"/tmp/pinned-$t.log" 2>&1 &
server_pid=$!
profile=""
trap 'kill $server_pid 2>/dev/null || true; [[ -z "$profile" ]] || rm -f -- "$profile"' EXIT
wait_http "http://127.0.0.1:$port/v1/models" 1800 "$server_pid" || { echo "  $t FAILED to serve"; exit 1; }

# Match saved results to the server that is actually running, including seed,
# compiler/runtime versions, model path, build, context, slots and template.
profile="$(mktemp "$OUT/.profile.XXXXXXXX")" || exit $?
"$PY" "$ROOT/scripts/check-pinned-result.py" capture "$port" "$profile" || exit $?

# The first Metal decode compiles kernels and can emit an empty special token.
# A plain completion finishes that compile before the smoke check.
curl -sf --max-time 180 "http://127.0.0.1:$port/completion" \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"The capital of France is","n_predict":8,"temperature":0}' >/dev/null || true

reply="$(curl -sf --max-time 300 "http://127.0.0.1:$port/v1/chat/completions" \
  -H 'Content-Type: application/json' \
  -d "{\"model\":\"$alias\",\"messages\":[{\"role\":\"user\",\"content\":\"say ok\"}],\"max_tokens\":32,\"temperature\":0,\"chat_template_kwargs\":{\"enable_thinking\":false}}")"
# Harmony models (gpt-oss) often leave content empty and put the text in a channel.
printf '%s' "$reply" | grep -qE '"content"[[:space:]]*:[[:space:]]*"[^"]|"reasoning_content"[[:space:]]*:[[:space:]]*"[^"]|"reasoning"[[:space:]]*:[[:space:]]*"[^"]' \
  || { echo "$t EMPTY reply — refusing to score a runtime bug"; echo "$reply" | head -c 400; exit 1; }

run() (  # run <suite-file> <script> <args...>
  local suite="$1" script="$2" f="$OUT/$t-$1.json" tmp status trials=3
  shift 2
  if "$PY" "$ROOT/scripts/check-pinned-result.py" "$f" "$t" "$suite" "$trials" --profile "$profile"; then
    echo "  $t $f already done"
    return 0
  fi
  echo "  ##### $(basename "$f" .json) ($(date +%H:%M:%S))"
  tmp="$(mktemp "$f.tmp.XXXXXXXX")" || return
  trap 'rm -f -- "$tmp"' EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  "$PY" "$ROOT/scripts/$script.py" --target "$t" "$@" --trials "$trials" --json > "$tmp" || {
    status=$?
    echo "  $t $suite evaluator failed (exit $status)" >&2
    return "$status"
  }
  if ! "$PY" "$ROOT/scripts/check-pinned-result.py" "$tmp" "$t" "$suite" "$trials" --profile "$profile"; then
    echo "  $t $suite produced incomplete or invalid results" >&2
    return 1
  fi
  # Preserve previous evidence, including partial output from an interrupted run.
  if [[ -s "$f" ]]; then
    archive="$(mktemp -d "$OUT/../history-XXXXXXXX")" || return
    cp -p -- "$f" "$archive/$(basename "$f")" || return
  fi
  mv -f -- "$tmp" "$f"
)

if [[ "${BENCH_SPEED_ONLY:-}" != "1" ]]; then
  failures=(--dump-failures "$OUT/failures")
  run ceval   eval_code   --set easy --timeout 600 "${failures[@]}" || exit $?
  run chard   eval_code   --set hard --timeout 900 "${failures[@]}" || exit $?
  run python  eval_python --set easy --timeout 600 "${failures[@]}" || exit $?
  run pyhard  eval_python --set hard --timeout 900 "${failures[@]}" || exit $?
  run bash    eval_bash   --set easy --timeout 600 "${failures[@]}" || exit $?
  run shhard  eval_bash   --set hard --timeout 900 "${failures[@]}" || exit $?
  run research eval_research --timeout 600 "${failures[@]}" || exit $?
fi

# Same server, same request pin. 2048-token MIT essay, 3 trials, plus prefill.
# 1200s covers a slow decode; the old default of 180s cut the run short.
run speed bench --case both --timeout 1200 || exit $?

kill "$server_pid" 2>/dev/null || true
"$PY" "$ROOT/scripts/results_db.py" --local "$ROOT/results" --output "$ROOT/local-results.sqlite" || exit $?
echo "PINNED DONE $t ($(date +%H:%M:%S))"
