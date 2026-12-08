csv_col() {
    local col="$1"
    awk -v col="$col" '
        BEGIN {
            # FPAT matches CSV fields, handling quoted fields with escaped double quotes
            FPAT = "([^,]*|\"([^\"]|\"\")*\")*"
        }
        NR == 1 {
            for (i = 1; i <= NF; i++) {
                hdr = $i
                if (hdr ~ /^".*"$/) {
                    hdr = substr(hdr, 2, length(hdr) - 2)
                    gsub(/""/, "\"", hdr)
                }
                if (hdr == col) {
                    idx = i
                    break
                }
            }
            if (!idx) exit 1   # column not found
            next
        }
        {
            if (idx > NF) next
            val = $idx
            if (val ~ /^".*"$/) {
                val = substr(val, 2, length(val) - 2)
                gsub(/""/, "\"", val)
            }
            print val
        }
    '
}