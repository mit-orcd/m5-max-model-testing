top_errors() {
    local logfile=$1 n=$2
    awk '
    {
        if (match($0, /ERROR: /)) {
            sig = substr($0, RSTART + RLENGTH)
            gsub(/[0-9]+/, "#", sig)
            cnt[sig]++
        }
    }
    END {
        for (s in cnt) {
            printf "%d\t%s\n", cnt[s], s
        }
    }' "$logfile" |
    sort -k1,1nr -k2,2 |
    head -n "$n"
}