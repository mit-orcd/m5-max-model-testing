backup_rotate() {
    local dir="$1"
    local keep="$2"

    # Expand the glob safely
    shopt -s nullglob
    local files=( "$dir"/backup-*.tar.gz )
    shopt -u nullglob

    local total=${#files[@]}
    (( total <= keep )) && return

    # Sort lexicographically (ascending)
    local sorted
    sorted=$(printf "%s\n" "${files[@]}" | sort)

    local deleteCount=$(( total - keep ))
    readarray -t sortedFiles <<< "$sorted"

    for (( i=0; i<deleteCount; i++ )); do
        local file="${sortedFiles[i]}"
        echo "$(basename "$file")"
        rm -f "$file"
    done
}