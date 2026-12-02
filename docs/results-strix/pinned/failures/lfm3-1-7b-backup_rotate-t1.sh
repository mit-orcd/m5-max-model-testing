backup_rotate() {
    local dir="$1"
    local keep="$2"
    # Find all files matching backup-*.tar.gz in $dir
    local -a files=()
    for f in "$dir"/*/backup-*.tar.gz; do
        [ -e "$f" ] && files+=("$f")
    done

    if [ ${#files[@]} -le $keep ]; then
        return 0
    fi

    # Sort lexicographically descending to get newest first (greatest name)
    IFS=$'\n' sorted=($(ls -1 "$dir"/*/backup-*.tar.gz 2>/dev/null | sort -r))
    local count=0
    for file in "${sorted[@]}"; do
        # Get basename without path? The problem says prints each deleted file's name (not path)
        # So we need just the filename, not full path.
        local name=$(basename "$file")
        if [ -f "$file" ]; then
            echo "$name"
            rm -f "$file"
            ((count++))
            if [ $count -ge $keep ]; break
        fi
    done
}