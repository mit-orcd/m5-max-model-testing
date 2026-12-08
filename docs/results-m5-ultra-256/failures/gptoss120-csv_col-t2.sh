csv_col() {
    local col="$1"
    awk -v col="$col" '
        BEGIN {
            # CSV field pattern: unquoted fields or double‑quoted fields (with "" escaped quotes)
            FPAT = "([^,]*|\"([^\"]|\"\")*\")"
        }
        NR == 1 {
            for (i = 1; i <= NF; i++) {
                name = $i
                if (name ~ /^".*"$/) {
                    sub(/^"/, "", name)
                    sub(/"$/, "", name)
                    gsub(/""/, "\"", name)
                }
                if (name == col) {
                    idx = i
                    break
                }
            }
            if (!idx) exit 1   # column not found
            next
        }
        {
            if (idx > NF) next
            field = $idx
            if (field ~ /^".*"$/) {
                sub(/^"/, "", field)
                sub(/"$/, "", field)
                gsub(/""/, "\"", field)
            }
            print field
        }
    '
}