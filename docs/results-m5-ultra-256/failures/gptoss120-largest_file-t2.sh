largest_file() {
    local dir=${1:-.}
    local result

    # Find all regular files, print size and path separated by a space, NUL‑terminated
    result=$(find "$dir" -type f -printf '%s %p\0' 2>/dev/null |
             sort -z -n -r |
             head -z -n1 |
             cut -z -d' ' -f2-)

    # If a file was found, output its path (exactly one line)
    [[ -n $result ]] && printf '%s\n' "$result"
}