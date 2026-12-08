top_freq() {
    sort "$1" | uniq -c | sort -rn | awk '{print $1, $2}' | head -n 10
}