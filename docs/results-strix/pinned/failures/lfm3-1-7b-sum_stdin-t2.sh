sum_stdin() {
    local total=0
    while IFS= read -r line; do
        [[ -z "$line" ]] && continue
        total=$((total + number $line))
    done < /dev/stdin
    echo "$total"
}