find_dupes() {
    local dir="$1"
    local tmp
    tmp=$(mktemp -d) || return 1
    trap 'rm -rf "$tmp"' RETURN

    find "$dir" -type f -exec md5 -r {} \; > "$tmp/all" 2>/dev/null

    awk '{print $4, $1}' "$tmp/all" | sort -k1,1 > "$tmp/sorted"

    local prev_hash="" prev_path="" first="" count=0
    while read -r hash path; do
        if [[ "$hash" == "$prev_hash" ]]; then
            if [[ $count -eq 1 ]]; then
                printf '%s %s\n' "$first" "$path"
            else
                printf ' %s' "$path"
            fi
            count=$((count + 1))
        else
            if [[ $count -ge 2 ]]; then
                printf '\n'
            fi
            first="$path"
            count=1
        fi
        prev_hash="$hash"
        prev_path="$path"
    done < "$tmp/sorted"

    if [[ $count -ge 2 ]]; then
        printf '\n'
    fi
}