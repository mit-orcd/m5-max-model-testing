total_size() {
  local dir="$1"
  find -- "$dir" -type f -print0 | while IFS= read -r -d '' file; do
    stat -f %z "$file"
  done | awk 'END{print s+0}'
}