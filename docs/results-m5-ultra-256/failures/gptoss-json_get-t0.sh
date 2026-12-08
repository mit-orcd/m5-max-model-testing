json_get() {
  local key="$1"
  python3 - <<'PY' "$key"
import sys, json
key = sys.argv[1]
data = json.load(sys.stdin)
if key in data:
    val = data[key]
    if isinstance(val, str):
        print(val)
    else:
        print(json.dumps(val))
PY
}