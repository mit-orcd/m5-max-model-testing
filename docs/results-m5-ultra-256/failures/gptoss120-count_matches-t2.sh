count_matches() {
    local pattern=$1
    local file=$2

    if [[ ! -r $file ]]; then
        printf '0\n'
        return
    fi

    # -F for fixed string, -c for count, -- to stop option parsing
    grep -F -c -- "$pattern" "$file" 2>/dev/null || printf '0\n'
}