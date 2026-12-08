find_dupes() {
    local dir=${1:-.}
    declare -A hashes
    while IFS= read -r -d '' file; do
        local h
        h=$(md5 -q -- "$file")
        hashes["$h"]+="$file"$'\n'
    done < <(find "$dir" -type f -print0)

    for h in "${!hashes[@]}"; do
        local list=${hashes["$h"]}
        local cnt
        cnt=$(printf '%s' "$list" | grep -c '^')
        if (( cnt >= 2 )); then
            local sorted
            sorted=$(printf '%s' "$list" | sort)
            local group
            group=$(printf '%s\n' "$sorted" | paste -sd ' ')
            printf '%s\n' "$group"
        fi
    done | sort
}