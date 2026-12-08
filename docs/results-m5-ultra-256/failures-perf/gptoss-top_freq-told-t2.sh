top_freq() {
    local file="$1"
    awk '{c[$0]++} END {for (k in c) print c[k], k}' "$file" |
        sort -k1,1nr -k2,2 |
        head -n 10
}