largest_file() {
    local dir=$1 maxsize=-1 maxfile=
    local IFS=$'\t'
    while IFS=$'\t' read -r -d '' size path; do
        if (( size > maxsize )); then
            maxsize=$size
            maxfile=$path
        fi
    done < <(find "$dir" -type f -printf '%s\t%p\0')
    printf '%s\n' "$maxfile"
}