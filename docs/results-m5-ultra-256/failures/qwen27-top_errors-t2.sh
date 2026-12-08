top_errors() {
    local logfile="$1"
    local n="$2"

    # Check if file exists and is readable
    if [[ ! -r "$logfile" ]]; then
        return 0
    fi

    # Extract ERROR lines, get signature after 'ERROR: ', replace digit runs with '#'
    # Count signatures, sort by count desc then signature asc, take top n
    grep 'ERROR: ' "$logfile" 2>/dev/null | \
    sed 's/.*ERROR: //' | \
    sed 's/[0-9]\+/#/g' | \
    sort | \
    uniq -c | \
    awk '{print $1, $2}' | \
    sort -k1,1nr -k2,2 | \
    head -n "$n"
}