csv_to_tsv() {
    awk '
    BEGIN {
        in_quote = 0
        fcount = 0
    }
    {
        line = $0
        sub(/\r$/, "", line)          # strip CR
        field = ""
        for (i = 1; i <= length(line); i++) {
            c = substr(line, i, 1)
            if (c == "\"") {
                if (in_quote && i < length(line) && substr(line, i + 1, 1) == "\"") {
                    field = field "\""
                    i++                     # skip escaped quote
                } else {
                    in_quote = !in_quote
                }
            } else if (c == "," && !in_quote) {
                fields[++fcount] = field
                field = ""
            } else {
                field = field c
            }
        }
        if (in_quote) {
            field = field "\\n"          # literal newline inside quoted field
        } else {
            fields[++fcount] = field
            # output the record
            out = ""
            for (j = 1; j <= fcount; j++) {
                gsub(/""/, "\"", fields[j])   # unescape double quotes
                gsub(/\t/, "\\t", fields[j])   # escape literal tabs
                out = out fields[j]
                if (j < fcount) out = out "\t"
            }
            print out
            fcount = 0
            field = ""
        }
    }
    END {
        # handle last record if file ends without a newline
        if (fcount > 0) {
            out = ""
            for (j = 1; j <= fcount; j++) {
                gsub(/""/, "\"", fields[j])
                gsub(/\t/, "\\t", fields[j])
                out = out fields[j]
                if (j < fcount) out = out "\t"
            }
            print out
        }
    }
    ' "$1"
}