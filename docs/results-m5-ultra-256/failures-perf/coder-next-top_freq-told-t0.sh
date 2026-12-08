top_freq() {
    local file="$1"
    sort "$file" | uniq -c | sort -k1,1nr -k2,2 | head -n 10 | awk '{print $1, $2}'
}