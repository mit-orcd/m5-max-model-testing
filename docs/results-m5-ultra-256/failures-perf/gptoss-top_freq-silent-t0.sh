top_freq() {
    local file="$1"
    awk '{count[$0]++} END{for (i in count) print count[i], i}' "$file" \
        | sort -k1,1nr -k2,2 \
        | head -n10
}