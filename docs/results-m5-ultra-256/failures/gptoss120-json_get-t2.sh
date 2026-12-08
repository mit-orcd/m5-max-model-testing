json_get() {
    local key=$1
    python3 - "$key" <<'PY'
import sys, json
key = sys.argv[1]
try:
    obj = json.load(sys.stdin)
except json.JSONDecodeError as e:
    sys.exit(f"Invalid JSON: {e}")
val = obj.get(key)
if isinstance(val, str):
    sys.stdout.write(val)
elif val is not None:
    sys.stdout.write(json.dumps(val))
PY
}