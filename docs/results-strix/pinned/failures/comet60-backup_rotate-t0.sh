backup_rotate() {
    local dir="$1"
    local keep="$2"
    local files
    mapfile -t files < <(find "$dir" -maxdepth 1 -type f -name 'backup-*.tar.gz' -printf '%f\n' | sort -r)
    local count=${#files[@]}
    if (( count > keep )); then
        for (( i=keep; i<count; i++ )); do
            printf '%s\n' "${files[$i]}"
            rm -f -- "$dir/${files[$i]}"
        done
    fi
}