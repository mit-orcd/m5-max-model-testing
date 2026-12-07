top_freq() {
    local file="$1"
    if [[ -z $file ]]; then return; fi
    sort "$file" | uniq -c | sort -k1,1nr | head -n 10 | awk '{printf "%s %s\n", $1, $2}'
}