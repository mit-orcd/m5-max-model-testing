json_get() {
    local key=$1
    python3 - "$key" <<'PY'
import sys, json
key = sys.argv[1]
data = json.load(sys.stdin)
val = data.get(key)
if isinstance(val, str):
    print(val)
elif val is not None:
    print(json.dumps(val))
# if val is None (missing key), print nothing
PY
}