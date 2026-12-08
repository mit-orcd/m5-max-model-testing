top_errors() {
    local logfile="$1"
    local n="$2"
    grep -h 'ERROR:' "$logfile" \
        | sed -n 's/.*ERROR: //p' \
        | sed 's/[0-9]\+/#/g' \
        | sort \
        | uniq -c \
        | sort -k1,1nr -k2,2 \
        | head -n "$n" \
        | awk '{printf "%s %s\n", $1, substr($0, index($0,$2))}'
}