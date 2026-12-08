top_errors() {
    local logfile="$1"
    local n="$2"

    [ ! -f "$logfile" ] && return

    grep "ERROR: " "$logfile" | \
    sed 's/.*ERROR: \(.*\)/\1/' | \
    sed 's/[0-9]\+/#/g' | \
    sort | \
    uniq -c | \
    sort -k1,1nr -k2,2 | \
    head -n "$n" | \
    awk '{print $1, $2}' | \
    sed 's/^\([0-9]*\) \(.*\)/\1 \2/' | \
    while read -r count sig; do
        echo "$count $sig"
    done
}