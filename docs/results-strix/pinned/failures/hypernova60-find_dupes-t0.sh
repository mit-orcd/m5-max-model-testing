find_dupes() {
    local dir="${1:?missing directory}"
    declare -A files_by_hash

    # Gather files and their MD5 hashes
    while IFS= read -r -d '' file; do
        hash=$(md5 -r "$file" | awk '{print $3}')
        files_by_hash["$hash"]+="$file"$'\n'
    done < <(find "$dir" -type f -print0)

    # Build groups of identical files (2+ members)
    declare -A groups
    for hash in "${!files_by_hash[@]}"; do
        IFS=$'\n' read -d '' -r -a arr <<< "${files_by_hash[$hash]}"
        if (( ${#arr[@]} > 1 )); then
            IFS=$'\n' read -r -d '' sorted <<< "$(printf '%s\n' "${arr[@]}" | sort)"
            groups["$hash"]=$(printf '%s ' "${sorted[@]}" | sed 's/ $//')
        fi
    done

    # Output groups sorted by the first path in each group
    printf '%s\n' "${groups[@]}" | sort -k1,1
}