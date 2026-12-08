top_freq() {
  local file="$1"
  awk '
    { freq[$0]++ }
    END {
      for (v in freq) {
        print freq[v], v
      }
    }
  ' "$file" | sort -nr | head -10
}