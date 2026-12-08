backup_rotate() {
    local dir="$1"
    local keep="$2"
    [[ -d "$dir" ]] || return

    local -a files
    mapfile -t files < <(find "$dir" -maxdepth 1 -type f -name 'backup-*.tar.gz' -printf '%f\n' | sort)

    local total=${#files[@]}
    (( total <= keep )) && return

    local delete_count=$(( total - keep ))
    for (( i=0; i<delete_count; i++ )); do
        local file="${files[i]}"
        rm -f "$dir/$file"
        printf '%s\n' "$file"
    done
}