top_freq() {
    sort "$1" | uniq -c | sort -rn | head -n 10 | while read -r count value; do
        echo "$count $value"
    done
}