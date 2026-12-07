top_errors() {
    local logfile=$1 n=$2
    if [[ -z $logfile || -z $n ]]; then return; fi
    awk -v n="$n" '
        {
            if (match($0, /ERROR: /)) {
                s = substr($0, RSTART + 7);               # text after "ERROR: "
                while (match(s, /[0-9]+/)) {             # replace digit runs with #
                    s = substr(s,1,RSTART-1) "#" substr(s,RSTART+length(s),)
                }
                cnt[s]++
            }
        }
        END{
            for (sig in cnt) {
                printf "%s %s\n", cnt[sig], sig
            }
        }
    ' "$logfile" | sort -k1,1nr -k2,2 | head -n "$n"
}