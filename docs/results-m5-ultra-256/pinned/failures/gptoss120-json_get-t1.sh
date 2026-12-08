json_get() {
    local key=$1
    python3 - "$key" <<'PY'
import sys, json
key = sys.argv[1]
obj = json.load(sys.stdin)
val = obj.get(key)
if isinstance(val, (dict, list)):
    print(json.dumps(val))
elif val is None:
    print('null')
elif isinstance(val, str):
    print(val)
else:
    print(val)
PY
}