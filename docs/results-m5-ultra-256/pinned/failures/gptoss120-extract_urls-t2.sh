extract_urls() {
    # Read from stdin (or from files passed as arguments)
    if [[ $# -gt 0 ]]; then
        cat "$@" |
        grep -oE 'https?://[^[:space:]<>"]+'
    else
        grep -oE 'https?://[^[:space:]<>"]+'
    fi
}