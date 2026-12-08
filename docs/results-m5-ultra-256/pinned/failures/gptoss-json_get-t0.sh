json_get() {
  local key="$1"
  python3 - "$key" <<'PY' <&0
import sys, json
data = json.load(sys.stdin)
value = data.get(sys.argv[1])
if value is None:
    sys.exit(0)
print(value)
PY
}