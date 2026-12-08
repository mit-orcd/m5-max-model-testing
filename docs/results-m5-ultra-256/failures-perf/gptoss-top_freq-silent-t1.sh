top_freq() {
  local file="$1"
  awk '{count[$0]++} END {for (v in count) print count[v], v}' "$file" | sort -k1,1nr | head -n10
}