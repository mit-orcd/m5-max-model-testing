top_errors() {
    local logfile=$1
    local n=$2
    awk '
        /ERROR: / {
            pos = index($0, "ERROR: ")
            if (pos > 0) {
                sig = substr($0, pos + 6)
                gsub(/[0-9]+/, "#", sig)
                print sig
            }
        }
    ' "$logfile" |
    sort |
    uniq -c |
    sort -k1,1nr -k2,2 |
    head -n "$n"
}