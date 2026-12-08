top_freq() {
    local file="$1"
    awk '{count[$0]++} END {for (val in count) print count[val], val}' "$file" | sort -k1,1nr -k2,2 | head -n 10
}