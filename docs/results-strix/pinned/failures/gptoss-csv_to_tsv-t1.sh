csv_to_tsv() {
    local file="$1"
    local buf=""
    local line
    local -i qcnt=0

    # Read file line by line, normalizing CRLF to LF
    while IFS= read -r -d '' line || [ -n "$line" ]; do
        # Remove trailing CR if present
        line=${line%$'\r'}
        buf+="$line"$'\n'
        # Count quotes in the added line
        qcnt=$((qcnt + $(printf '%s' "$line" | grep -o '"' | wc -l)))
        # If quote count is even, we have a complete record
        if (( qcnt % 2 == 0 )); then
            # Process the record
            printf '%s' "$buf" | awk '
                BEGIN {
                    FS=","; OFS="\t"
                    # Field pattern: quoted or unquoted
                    FPAT="([^,]+)|(\"([^\"]|\"\")*\")"
                }
                {
                    for (i=1; i<=NF; i++) {
                        field=$i
                        # Remove surrounding quotes if present
                        if (field ~ /^"/ && field ~ /"$/) {
                            sub(/^"/, "", field)
                            sub(/"$/, "", field)
                            # Replace escaped double quotes
                            gsub(/""/, "\"", field)
                        }
                        # Replace literal tab and newline with escaped sequences
                        gsub(/\t/, "\\t", field)
                        gsub(/\n/, "\\n", field)
                        printf "%s%s", field, (i==NF?ORS:OFS)
                    }
                }
            '
            buf=""
            qcnt=0
        fi
    done < "$file"

    # If buffer is not empty (last record without trailing newline)
    if [ -n "$buf" ]; then
        printf '%s' "$buf" | awk '
            BEGIN {
                FS=","; OFS="\t"
                FPAT="([^,]+)|(\"([^\"]|\"\")*\")"
            }
            {
                for (i=1; i<=NF; i++) {
                    field=$i
                    if (field ~ /^"/ && field ~ /"$/) {
                        sub(/^"/, "", field)
                        sub(/"$/, "", field)
                        gsub(/""/, "\"", field)
                    }
                    gsub(/\t/, "\\t", field)
                    gsub(/\n/, "\\n", field)
                    printf "%s%s", field, (i==NF?ORS:OFS)
                }
            }
        '
    fi
}