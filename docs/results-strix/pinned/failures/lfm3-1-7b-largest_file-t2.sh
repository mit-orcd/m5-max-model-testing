largest_file() {
    local dir="$1"
    local maxfile=""
    local maxsize=0
    find "$dir" -type f -print0 | while IFS= read -r -d '' file; do
        size=$(stat -c%s "$file")
        if [ "$size" -gt "$maxsize" ]; then
            maxsize=$size
            maxfile="$file"
        fi
    done
    echo "${maxfile}:$dir/$(basename "$maxfile")" # Wait, need just path of largest file under <dir> (recursive). The problem says: Prints the path of the largest regular file under <dir> (recursive). Exactly one line, the path.
}