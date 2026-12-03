csv_to_tsv() {
    local file="$1"
    awk '
    BEGIN {
        RS = "\n"
        FS = ""
        ORS = ""
        in_quote = 0
        field = ""
        fields_count = 0
        first_record = 1
    }

    function output_record() {
        if (fields_count > 0) {
            if (!first_record) printf "\n"
            first_record = 0
            for (i = 1; i <= fields_count; i++) {
                if (i > 1) printf "\t"
                printf "%s", fields[i]
            }
        }
        printf "\n"
    }

    function process_char(c) {
        if (in_quote) {
            if (c == "\"") {
                if (next_char == "\"") {
                    field = field "\""
                    next_char = ""
                } else {
                    in_quote = 0
                }
            } else {
                field = field c
            }
        } else {
            if (c == "\"") {
                in_quote = 1
            } else if (c == ",") {
                fields[fields_count + 1] = field
                fields_count++
                field = ""
            } else if (c == "\r") {
                # Ignore CR
            } else {
                field = field c
            }
        }
    }

    {
        # Handle line ending normalization: remove trailing CR if present
        line = $0
        if (substr(line, length(line), 1) == "\r") {
            line = substr(line, 1, length(line) - 1)
        }

        # Prepend newline if this is a continuation of a multi-line field from previous line
        # But since we process char by char, we need to handle the state.
        # Actually, the logic below processes the whole line.
        # We need to handle the case where a field spans multiple lines.
        # The RS="\n" approach splits by newline, so we must accumulate state.

        # Reset state if we are starting a new record (no pending quote)
        if (!in_quote && fields_count == 0) {
            # Start of a new record
        }

        # Process characters
        for (i = 1; i <= length(line); i++) {
            c = substr(line, i, 1)
            # Peek next char
            if (i < length(line)) {
                next_char = substr(line, i+1, 1)
            } else {
                next_char = ""
            }
            process_char(c)
        }

        # Handle end of line
        if (in_quote) {
            # Field continues to next line
            field = field "\n"
        } else {
            # End of record
            fields[fields_count + 1] = field
            fields_count++
            output_record()
            fields_count = 0
            field = ""
        }
    }

    END {
        if (fields_count > 0) {
            output_record()
        }
    }
    ' "$file"
}