csv_to_tsv() {
    # If an argument is given, read that file; otherwise read stdin.
    if [ -n "$1" ]; then
        awk -v RS='' -v ORS='' '
        # Split the whole input into an array of characters.
        split($0, chars, "")

        in_quotes = 0               # are we inside a quoted field?
        field = ""                  # current field content
        fcount = 0                  # number of fields in the current record

        i = 1
        n = asort(chars)[n]        # length of the character array

        while (i <= n) {
            c = chars[i]

            # Discard carriage returns (CR) from CRLF line endings.
            if (c == "\r") { i++; next; }

            if (in_quotes) {
                if (c == "\"") {
                    # Two consecutive quotes represent a literal quote.
                    if (i < n && chars[i+1] == "\"") {
                        field = field "\""
                        i++                     # skip the escaped quote
                    } else {
                        in_quotes = 0          # closing quote
                    }
                } else if (c == "\t") {
                    field = field "\\t"        # escape tab
                } else if (c == "\n") {
                    field = field "\\n"        # escape newline
                } else {
                    field = field c
                }
            } else {
                if (c == "\"") {
                    in_quotes = 1               # opening quote
                } else if (c == ",") {
                    fields[++fcount] = field   # field ends
                    field = ""
                } else if (c == "\n") {
                    fields[++fcount] = field   # record ends
                    # output the record as TSV
                    out = ""
                    for (j = 1; j <= fcount; j++) {
                        out = out fields[j] (j == fcount ? "" : "\t")
                    }
                    print out
                    fcount = 0
                    field = ""
                } else {
                    field = field c
                }
            }
            i++
        }

        # If the file does not end with a newline, flush the last record.
        if (in_quotes == 0) {
            fields[++fcount] = field
            out = ""
            for (j = 1; j <= fcount; j++) {
                out = out fields[j] (j == fcount ? "" : "\t")
            }
            print out
        }
        ' "$1"
    else
        awk -v RS='' -v ORS='' '
        split($0, chars, "")

        in_quotes = 0
        field = ""
        fcount = 0

        i = 1
        n = asort(chars)[n]

        while (i <= n) {
            c = chars[i]

            if (c == "\r") { i++; next; }

            if (in_quotes) {
                if (c == "\"") {
                    if (i < n && chars[i+1] == "\"") {
                        field = field "\""
                        i++
                    } else {
                        in_quotes = 0
                    }
                } else if (c == "\t") {
                    field = field "\\t"
                } else if (c == "\n") {
                    field = field "\\n"
                } else {
                    field = field c
                }
            } else {
                if (c == "\"") {
                    in_quotes = 1
                } else if (c == ",") {
                    fields[++fcount] = field
                    field = ""
                } else if (c == "\n") {
                    fields[++fcount] = field
                    out = ""
                    for (j = 1; j <= fcount; j++) {
                        out = out fields[j] (j == fcount ? "" : "\t")
                    }
                    print out
                    fcount = 0
                    field = ""
                } else {
                    field = field c
                }
            }
            i++
        }

        if (in_quotes == 0) {
            fields[++fcount] = field
            out = ""
            for (j = 1; j <= fcount; j++) {
                out = out fields[j] (j == fcount ? "" : "\t")
            }
            print out
        }
        ' 
    fi
}