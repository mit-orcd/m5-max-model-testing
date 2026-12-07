csv_to_tsv() {
    local file=$1
    awk -v RS='' '
    BEGIN{
        data = ""
        while ((getline line) > 0) {
            data = data line "\n"
        }
        # strip any carriage‑return characters
        gsub(/\r/, "", data)

        i = 1
        field = ""
        out = ""
        inquote = 0

        while (i <= length(data)) {
            c = substr(data, i, 1)

            if (inquote) {
                if (c == "\"") {
                    nextc = substr(data, i+1, 1)
                    if (nextc == "\"") {
                        field = field "\""
                        i++                     # skip escaped quote
                    } else {
                        inquote = 0
                    }
                } else if (c == "\n") {
                    field = field "\\n"
                } else if (c == "\t") {
                    field = field "\\t"
                } else {
                    field = field c
                }
            } else {
                if (c == "\"") {
                    inquote = 1
                } else if (c == ",") {
                    out = out field "\t"
                    field = ""
                } else if (c == "\n") {
                    out = out field "\n"
                    field = ""
                } else {
                    field = field c
                }
            }
            i++
        }
        out = out field "\n"
        print out
    }
    ' "$file"
}