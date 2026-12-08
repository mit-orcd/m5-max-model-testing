backup_rotate() {
    local dir=$1 keep=$2
    # Ensure keep is a non‑negative integer
    (( keep = keep < 0 ? 0 : keep ))

    # Gather matching files (nullglob avoids literal pattern when no match)
    shopt -s nullglob
    local -a files=("$dir"/backup-*.tar.gz)
    shopt -u nullglob

    (( ${#files[@]} <= keep )) && return 0

    # Sort lexicographically (oldest first)
    LC_ALL=C mapfile -t sorted < <(printf '%s\n' "${files[@]}" | sort)

    local del=$(( ${#sorted[@]} - keep ))
    for ((i=0; i<del; i++)); do
        local f="${sorted[i]}"
        echo "$(basename "$f")"
        rm -f -- "$f"
    done
}