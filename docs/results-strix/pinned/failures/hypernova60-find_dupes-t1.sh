find_dupes() {
    local dir="$1"
    declare -A map

    # Build a map: checksum -> NUL‑separated list of files
    while IFS= read -r -d '' file; do
        checksum=$(md5 -r "$file" | awk '{print $1}')
        map[$checksum]+=$'\0'"$file"
    done < <(find "$dir" -type f -print0)

    groups=()
    for key in "${!map[@]}"; do
        IFS=$'\0' read -ra arr <<< "${map[$key]}"
        # Remove possible empty first element (due to leading NUL)
        filtered=()
        for f in "${arr[@]}"; do
            [[ -n $f ]] && filtered+=("$f")
        done
        if (( ${#filtered[@]} >= 2 )); then
            # Sort the file paths within the group
            IFS=$'\n' sorted=$(printf "%s\n" "${filtered[@]}" | sort)
            # Join them with spaces
            line=$(printf "%s " "$sorted")
            line=${line% }   # trim trailing space
            groups+=("$line")
        fi
    done

    # Output groups sorted by their first path
    printf "%s\n" "${groups[@]}" | sort -k1,1
}