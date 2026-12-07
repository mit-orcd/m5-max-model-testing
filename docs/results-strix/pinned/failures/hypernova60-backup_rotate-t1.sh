backup_rotate() {
    local dir=$1; local keep=$2

    # Validate arguments
    [[ -z $dir || -z $keep ]] && return
    [[ $keep =~ ^[0-9]+$ ]] || return

    # Gather and sort backup files (oldest first)
    mapfile -t files < <(ls -1 "$dir"/backup-*.tar.gz 2>/dev/null | sort)

    local total=${#files[@]}
    if (( total <= keep )); then return; fi

    local to_delete=$(( total - keep ))

    for (( i=0; i<to_delete; i++ )); do
        local fname=${files[i]}
        printf '%s\n' "$fname"
        # Delete the file (use full path)
        [[ -e "$dir/$fname" ]] && rm -f -- "$dir/$fname"
    done
}