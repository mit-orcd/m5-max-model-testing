backup_rotate() {
    local dir=$1 keep=$2
    [[ -d $dir ]] || return 1

    # Collect matching files, sorted lexicographically (oldest first)
    local files=()
    while IFS= read -r -d '' f; do
        files+=("$f")
    done < <(find "$dir" -maxdepth 1 -type f -name 'backup-*.tar.gz' -printf '%f\0' | sort -z)

    local total=${#files[@]}
    local del=$(( total - keep ))
    (( del <= 0 )) && return 0

    for ((i=0; i<del; i++)); do
        local file="${files[i]}"
        rm -f -- "$dir/$file"
        printf '%s\n' "$file"
    done
}