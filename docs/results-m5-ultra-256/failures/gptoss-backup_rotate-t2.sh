backup_rotate() {
    local dir="$1"
    local keep="$2"

    # Get matching files (empty array if none)
    shopt -s nullglob
    local files=("$dir"/backup-*.tar.gz)
    shopt -u nullglob

    local total=${#files[@]}
    (( total <= keep )) && return

    # Sort filenames lexicographically
    local sorted
    readarray -t sorted < <(printf '%s\n' "${files[@]}" | sort)

    local delete_count=$(( total - keep ))
    local i
    for (( i = 0; i < delete_count; i++ )); do
        local file="${sorted[i]}"
        echo "$(basename -- "$file")"
        rm -f -- "$file"
    done
}