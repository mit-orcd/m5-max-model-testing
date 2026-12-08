find_dupes() {
    local dir="$1"
    local -a files=()
    local -A md5_to_files=()
    local -a md5s=()

    # Find all regular files recursively
    while IFS= read -r -d '' file; do
        files+=("$file")
    done < <(find "$dir" -type f -print0)

    # Compute MD5 for each file and group by hash
    local file md5
    for file in "${files[@]}"; do
        md5=$(md5 -r "$file" | awk '{print $1}')
        if [[ -n "${md5_to_files[$md5]+x}" ]]; then
            md5_to_files[$md5]+=" $file"
        else
            md5_to_files[$md5]="$file"
            md5s+=("$md5")
        fi
    done

    # Collect groups with 2+ files
    local -a groups=()
    local md5 group
    for md5 in "${md5s[@]}"; do
        group="${md5_to_files[$md5]}"
        # Count files in group
        local -a group_files=()
        read -ra group_files <<< "$group"
        if (( ${#group_files[@]} >= 2 )); then
            # Sort the files in this group
            local sorted
            sorted=$(printf '%s\n' "${group_files[@]}" | sort)
            groups+=("$sorted")
        fi
    done

    # Sort groups by their first path
    if (( ${#groups[@]} > 0 )); then
        printf '%s\n' "${groups[@]}" | sort -k1,1
    fi
}