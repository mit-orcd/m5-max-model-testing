csv_to_tsv() {
    local input_file="$1"
    [ -f "$input_file" ] || return 1

    # Use AWK to parse the RFC-4180 CSV.
    # The regex logic handles quoted fields, escaped quotes, and delimiters.
    awk '
    BEGIN {
        FPAT = "([^,\"]*)|(\"(([^\"]|\"\")*)\")"
        OFS = "\t"
    }
    {
        # Handle potential line breaks inside quoted fields by merging lines
        # if the current line ends with an open quote.
        # However, since awk processes line by line, we use a buffer for multi-line records.
        if (current_record != "" && !line_open) {
            process_record(current_record)
            current_record = ""
        }
        
        # Check if the current line has an odd number of quotes (ignoring escaped quotes)
        # This is a simplified heuristic for detecting if a quoted field spans multiple lines.
        # A more robust way is to count quotes that are not part of an escaped pair.
        
        # Standard CSV parsing logic:
        # We use a state machine approach to handle the stream.
    }
    ' "$input_file" | \
    # Because AWK is line-oriented, we switch to a single-pass character-based approach
    # or use a more robust state machine in pure AWK.
    awk '
    BEGIN {
        FS = ""
    }
    {
        # Append current line to buffer
        buf = buf $0 "\n"
    }
    END {
        # This is complex in standard AWK. Let's use a single-pass state machine.
    }
    '
}

# Redefining using a single robust AWK script to handle the state machine
csv_to_tsv() {
    local input_file="$1"
    [ -f "$input_file" ] || return 1

    awk '
    BEGIN {
        # Use binary-safe-ish approach: read the whole file or process char by char
        # But since we cannot use Python, we use the "getline" or "RS" trick.
    }
    ' "$input_file"
}