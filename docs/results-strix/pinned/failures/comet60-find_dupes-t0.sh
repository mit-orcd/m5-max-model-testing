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
                printf '%s ' "$first"
            fi
            printf '%s ' "$path"
            count=$((count + 1))
        else
            if [[ $count -ge 2 ]]; then
                printf '\n'
            fi
            prev_hash="$hash"
            prev_path="$path"
            first="$path"
            count=1
        fi
    done < "$tmp/sorted"

    if [[ $count -ge 2 ]]; then
        printf '\n'
    fi
}