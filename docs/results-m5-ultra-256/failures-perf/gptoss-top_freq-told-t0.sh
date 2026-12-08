top_freq() {
    awk '{count[$0]++} END {for (v in count) printf "%d %s\n", count[v], v}' "$1" |
    sort -nr |
    head -n 10
}