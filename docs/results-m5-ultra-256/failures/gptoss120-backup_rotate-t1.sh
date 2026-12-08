backup_rotate() {
    local dir=$1 keep=$2
    (( keep >= 0 )) || return 0
    [[ -d $dir ]] || return 0

    # Gather matching files
    shopt -s nullglob dotglob
    local -a files=("$dir"/backup-*.tar.gz)
    shopt -u nullglob dotglob

    (( ${#files[@]} <= keep )) && return 0

    # Sort lexicographically (oldest → newest)
    LC_ALL=C IFS=$'\n' read -r -d '' -a sorted < <(
        printf '%s\0' "${files[@]}" | sort -z
    )

    local to_del=$(( ${#sorted[@]} - keep ))
    for ((i=0; i<to_del; i++)); do
        local f="${sorted[i]}"
        echo "$(basename "$f")"
        rm -f -- "$f"
    done
}