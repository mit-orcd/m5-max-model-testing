top_freq() {
    local file="${1:-/dev/stdin}"
    if [[ ! -e "$file" && "$file" != "/dev/stdin" ]]; then
        echo "File not found: $file" >&2
        return 1
    fi

    sort -T "${TMPDIR:-/tmp}" -S 50% "$file" 2>/dev/null |
        uniq -c |
        sort -k1,1nr -k2 |
        head -n 10 |
        sed -r 's/^ *([0-9]+) /\1 /'
}