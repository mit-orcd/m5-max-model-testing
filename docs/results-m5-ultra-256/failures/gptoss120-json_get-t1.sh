json_get() {
    local key=$1
    python3 - "$key" <<'PY'
import sys, json
key = sys.argv[1]
try:
    obj = json.load(sys.stdin)
except json.JSONDecodeError:
    sys.exit(1)

value = obj.get(key)
if isinstance(value, (dict, list)):
    sys.stdout.write(json.dumps(value))
elif value is not None:
    sys.stdout.write(str(value))
# If the key is absent, output nothing
PY
}