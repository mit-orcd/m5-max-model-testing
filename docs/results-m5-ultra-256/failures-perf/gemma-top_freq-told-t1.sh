top_freq() {
    sort "$1" | uniq -c | sort -rn | head -n 10 | sed 's/^[[:space:]]*//'
}