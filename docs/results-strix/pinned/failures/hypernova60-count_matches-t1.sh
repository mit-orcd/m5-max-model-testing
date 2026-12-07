count_matches() {
    local pattern=$1
    local file=$2

    if [[ -r "$file" ]]; then
        # -F for fixed string, -c for count, -x to exit after count
        count=$(grep -F -c -- "$pattern" "$file" 2>/dev/null || echo 0)
    else
        count=0
    fi

    printf '%s\n' "$count"
}