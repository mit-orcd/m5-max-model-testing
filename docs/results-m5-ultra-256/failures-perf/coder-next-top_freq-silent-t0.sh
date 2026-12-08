top_freq() {
    sort "$1" | uniq -c | sort -nr | head -n 10 | awk '{print $1, $2}'
}