top_errors() {
    local logfile="$1"
    local n="$2"
    grep 'ERROR: ' "$logfile" | \
    sed -n 's/.*ERROR: \(.*\)/\1/p' | \
    sed 's/[0-9]\+/#/g' | \
    sort | uniq -c | \
    sort -k1,1rn -k2 | \
    head -n "$n" | \
    awk '{print $1, $2}'
}