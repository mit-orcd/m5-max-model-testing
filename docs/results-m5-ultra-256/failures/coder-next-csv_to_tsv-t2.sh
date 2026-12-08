csv_to_tsv() {
    local file="$1"
    awk '
    BEGIN {
        RS = ""
        FS = "\n"
        ORS = "\n"
    }
    {
        # Remove any carriage returns
        gsub(/\r/, "", $0)
        input = $0
        len = length(input)
        fields = 0
        i = 1
        
        while (i <= len) {
            field = ""
            # Check if field is quoted
            if (substr(input, i, 1) == "\"") {
                i++
                while (i <= len) {
                    c = substr(input, i, 1)
                    if (c == "\"") {
                        # Check for escaped quote ""
                        if (substr(input, i+1, 1) == "\"") {
                            field = field "\""
                            i += 2
                        } else {
                            # End of quoted field
                            i++
                            break
                        }
                    } else if (c == "\n") {
                        field = field "\\n"
                        i++
                    } else if (c == "\t") {
                        field = field "\\t"
                        i++
                    } else {
                        field = field c
                        i++
                    }
                }
            } else {
                # Unquoted field
                while (i <= len) {
                    c = substr(input, i, 1)
                    if (c == "," || c == "\n") {
                        break
                    }
                    field = field c
                    i++
                }
            }
            # Split by comma if not at end
            if (i <= len && substr(input, i, 1) == ",") {
                i++
            }
            fields++
            result[fields] = field
            # Skip trailing newline
            if (i <= len && substr(input, i, 1) == "\n") {
                i++
                break
            }
        }
        
        # Output as TSV
        for (j = 1; j <= fields; j++) {
            printf "%s", result[j]
            if (j < fields) {
                printf "\t"
            }
        }
        printf "\n"
    }
    ' "$file"
}