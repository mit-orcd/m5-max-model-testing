total_size() {
    local dir=$1
    if [[ -z $dir ]]; then return; fi

    total=$(find "$dir" -type f -exec sh -c 'printf "%s\n" "$(stat -f -c%s "$1")"' {} \; |
            awk '{sum+=$1} END {print sum}')
    printf '%s\n' "$total"
}