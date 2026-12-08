find_dupes() {
    # Verify argument
    [[ -d $1 ]] || { echo "Usage: find_dupes <dir>" >&2; return 1; }

    # Associative array: hash -> NUL‑separated list of files
    declare -A hash_map

    # Gather hashes
    while IFS= read -r -d '' file; do
        # md5 -q prints only the hash (macOS)
        hash=$(md5 -q "$file")
        if [[ -z ${hash_map[$hash]} ]]; then
            hash_map[$hash]="$file"
        else
            hash_map[$hash]+=$'\0'"$file"
        fi
    done < <(find "$1" -type f -print0)

    # Build groups with 2+ members
    declare -a groups
    for hash in "${!hash_map[@]}"; do
        IFS=$'\0' read -r -a files <<< "${hash_map[$hash]}"
        (( ${#files[@]} < 2 )) && continue

        # Sort paths within the group
        sorted=$(printf '%s\n' "${files[@]}" | sort)

        # Join with spaces
        line=$(printf '%s ' $sorted)
        groups+=("${line% }")   # strip trailing space
    done

    # Sort groups by their first path and output
    printf '%s\n' "${groups[@]}" | sort -k1,1
}