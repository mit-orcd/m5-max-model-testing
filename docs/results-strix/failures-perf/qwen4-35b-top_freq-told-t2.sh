top_freq() {
    sort "$1" | uniq -c | sort -rn | head -10 | while read count value; do
        printf '%s %s\n' "$count" "$value"
    done
}