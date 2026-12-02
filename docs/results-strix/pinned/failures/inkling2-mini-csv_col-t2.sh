csv_col() {
  local name=$1
  python3 - "$name" <<'PY'
import csv, sys
name = sys.argv[1]
rows = list(csv.reader(sys.stdin))
if not rows:
    sys.exit(0)
header = rows[0]
try:
    idx = header.index(name)
except ValueError:
    sys.stderr.write(f"csv_col: no column named {name!r}\n")
    sys.exit(1)
for row in rows[1:]:
    print(row[idx] if idx < len(row) else "")
PY
}