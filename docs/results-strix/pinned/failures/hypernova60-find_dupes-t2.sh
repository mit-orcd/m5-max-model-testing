find_dupes() {
    local dir="$1"
    declare -A map

    # Build a map from checksum to newline‑separated list of files
    while IFS= read -r -d '' file; do
        sum=$(md5 -r "$file" | awk '{print $3}')
        map["$sum"]+="$file"$'\n'
    done < <(find "$dir" -type f -print0)

    local groups
    for key in "${!map[@]}"; do
        # Extract the list of files for this checksum
        local group
        while IFS= read -r line; do
            group+="$line"$'\n'
        done <<< "${map[$key]}"
        group=${group%$'\n'}

        # Only keep groups with 2 or more files
        if [[ $(echo -n "$group" | wc -l) -ge 2 ]]; then
            # Sort files within the group
            group=$(printf "%s\n" "$group" | sort)

            # Convert the newline‑separated list to a space‑separated line
            group=$(printf "%s " "$group" | tr '\n' ' ')
            groups+="${group% }"$'\n'
        fi
    done

    # Output groups sorted by their first path
    printf "%s\n" "$groups" | sort
}