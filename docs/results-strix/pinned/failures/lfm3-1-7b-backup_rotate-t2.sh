backup_rotate() {
    local dir="$1"
    local keep="$2"
    # Find all files matching backup-*.tar.gz in $dir
    local -a files=()
    for f in "$dir"/*/backup-*.tar.gz; do
        [ -e "$f" ] && files+=("$f")
    done
    # If fewer than keep, nothing to delete
    if [ ${#files[@]} -le $keep ]; then
        return 0
    fi
    # Sort lexicographically descending (newest greatest)
    IFS=$'\n' sorted=($(ls -1 "$dir"/*/backup-*.tar.gz 2>/dev/null | sort -r))
    local count=0
    for f in "${sorted[@]}"; do
        if [ -e "$f" ]; then
            echo "$(basename "$f")"
            rm -f "$f"
            ((count++))
            if [ $count -ge $keep ]; then
                break
            fi
        fi
    done
}