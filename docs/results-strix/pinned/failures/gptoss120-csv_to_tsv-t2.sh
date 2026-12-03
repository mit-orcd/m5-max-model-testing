csv_to_tsv() {
    local file="${1:-/dev/stdin}"
    local record='' line cr
    while IFS= read -r line || [[ -n $line ]]; do
        # strip trailing CR (handle CRLF)
        line=${line%$'\r'}
        record+=$line$'\n'

        # count unescaped double quotes in the accumulated record
        cr=$(awk -v rec="$record" '
            BEGIN{
                gsub(/""/,"",rec)      # remove escaped quotes
                n = gsub(/"/,"",rec)   # count remaining quotes
                print n
            }')
        # if quotes are balanced, we have a complete record
        if (( cr % 2 == 0 )); then
            # remove the final newline we added for processing
            record=${record%$'\n'}

            printf "%s" "$record" | awk -v OFS="\t" '
                function unquote(s,   i) {
                    if (s ~ /^".*"$/) {
                        sub(/^"/, "", s); sub(/"$/, "", s);
                        gsub(/""/, "\"", s);
                        gsub(/\t/, "\\\\t", s);
                        gsub(/\r?\n/, "\\\\n", s);
                    }
                    return s;
                }
                {
                    line = $0;
                    field = ""; inquote = 0; fcnt = 0;
                    for (i = 1; i <= length(line); i++) {
                        c = substr(line, i, 1);
                        if (c == "\"") {
                            if (inquote && substr(line, i+1, 1) == "\"") {
                                field = field "\"";
                                i++;
                            } else {
                                inquote = !inquote;
                            }
                        } else if (c == "," && !inquote) {
                            ++fcnt; out[fcnt] = field; field = "";
                        } else {
                            field = field c;
                        }
                    }
                    ++fcnt; out[fcnt] = field;
                    for (i = 1; i <= fcnt; i++) out[i] = unquote(out[i]);
                    for (i = 1; i <= fcnt; i++) {
                        printf "%s", out[i];
                        if (i < fcnt) printf "\t";
                    }
                    printf "\n";
                }'
            record=''
        fi
    done <"$file"
    # ensure output ends with a newline (awk already prints one per record)
}