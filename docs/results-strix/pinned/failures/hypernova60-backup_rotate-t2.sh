backup_rotate() {
    local dir=$1
    local keep=$2
    local -i
    local files

    # Gather sorted list of backup files (lexicographically)
    mapfile -t files < <(ls -1 "$dir"/backup-*.tar.gz 2>/dev/null | sort)

    total=${#files[@]}

    # Nothing to do if there are not more than $keep backups
    if (( total <= keep )); then return; fi

    # Delete older files, printing their names (oldest first)
    for (( i=0; i<entire - keep; i++ )); do
        local file="${files[i]}"
        if [[ -e "$dir/$file" ]]; then
            rm -f -- "$dir/$file"
            printf '%s\n' "$file"
        fi
    done
}