backup_rotate() {
    local dir=$1 keep=$2
    if [[ -z $dir || -z $keep ]]; then
        echo "Usage: backup_rotate <dir> <keep>" >&2
        return 1
    fi
    if ! [[ $keep =~ ^[0-9]+$ ]]; then
        echo "keep must be a non‑negative integer" >&2
        return 1
    fi

    # Get sorted list of matching files (base names only)
    local -a files
    mapfile -t files < <(find "$dir" -maxdepth 1 -type f -name 'backup-*.tar.gz' -printf '%f\n' | sort)

    local total=${#files[@]}
    (( total <= keep )) && return 0

    local to_delete=$(( total - keep ))
    for (( i=0; i<to_delete; i++ )); do
        local f="${files[i]}"
        rm -f -- "$dir/$f"
        echo "$f"
    done
}