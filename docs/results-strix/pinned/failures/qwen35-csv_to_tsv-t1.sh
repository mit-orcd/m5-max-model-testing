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
        fields_count = 0
        delete fields
    }

    function process_char(c) {
        if (in_quote) {
            if (c == "\"") {
                # Check for escaped quote ""
                if (next_char == "\"") {
                    fields[fields_count + 1] = fields[fields_count + 1] "\""
                    next_char = ""
                    return
                } else {
                    in_quote = 0
                    return
                }
            } else if (c == "\n") {
                # Newline inside quoted field -> escape as \n
                fields[fields_count + 1] = fields[fields_count + 1] "\\n"
                return
            } else if (c == "\t") {
                # Tab inside quoted field -> escape as \t
                fields[fields_count + 1] = fields[fields_count + 1] "\\t"
                return
            } else {
                fields[fields_count + 1] = fields[fields_count + 1] c
                return
            }
        } else {
            if (c == "\"") {
                in_quote = 1
                return
            } else if (c == ",") {
                fields_count++
                fields[fields_count] = ""
                return
            } else if (c == "\n") {
                # End of record
                fields_count++
                fields[fields_count] = ""
                output_record()
                return
            } else if (c == "\r") {
                # Handle CRLF, ignore CR
                return
            } else {
                fields_count++
                fields[fields_count] = c
                return
            }
        }
    }

    {
        # Remove trailing CR if present (CRLF handling)
        gsub(/\r$/, "")
        
        # Prepend newline if not first line of file (to handle records split across lines)
        # But we need to handle the state carefully.
        # We will accumulate characters into a buffer for the current record.
        # Since RS is \n, each line is a chunk.
        
        # If we are in the middle of a quoted field from previous line, we continue.
        # If we are not, and we have pending fields, we might need to finalize if we hit a newline?
        # Actually, the logic above handles newlines inside quotes.
        # But we need to handle the case where a record spans multiple lines.
        
        # Let's restart the logic to be more robust for multi-line records.
        # We will process the line character by character.
        
        line = $0
        len = length(line)
        
        for (i = 1; i <= len; i++) {
            c = substr(line, i, 1)
            next_char = (i < len) ? substr(line, i+1, 1) : ""
            
            if (in_quote) {
                if (c == "\"") {
                    if (next_char == "\"") {
                        fields[fields_count + 1] = fields[fields_count + 1] "\""
                        i++ # Skip next quote
                        next_char = (i < len) ? substr(line, i+1, 1) : ""
                    } else {
                        in_quote = 0
                    }
                } else if (c == "\n") {
                    # This should not happen inside a quoted field if RS is \n, 
                    # but if we are processing a multi-line record, the newline is part of the field.
                    # However, awk splits by RS. So if RS is \n, we get the line without \n.
                    # Wait, if RS is \n, then a newline inside a quoted field is NOT a record separator.
                    # But awk's default behavior with RS="\n" splits on every newline.
                    # We need to handle the multi-line case manually.
                    # Let's change approach: read whole file or handle line continuation.
                    # Actually, the standard way to handle CSV with newlines in awk is to read char by char or 
                    # accumulate lines until the quote count is balanced.
                    
                    # Since we are in a loop over lines, and RS is \n, we lost the newline info.
                    # We need to detect if we are inside a quote at the end of the line.
                    # If we are, we append a literal \n to the field and continue to next line.
                    # But we need to know if the next line is a continuation.
                    
                    # Let's restructure:
                    # We will maintain a buffer for the current record.
                    # If we finish a line and in_quote is true, we append "\n" to the current field and continue.
                    # If we finish a line and in_quote is false, we finalize the record.
                    
                    # But wait, the input line does not contain the newline character.
                    # So we need to add it back if we are in a quote.
                    
                    # Let's fix the logic:
                    # If in_quote is true at end of line, we add "\n" to the current field.
                    # Then we continue to next line.
                    
                    # But we need to handle the case where the line ends with a quote that is not escaped.
                    # That closes the quote.
                    
                    # Let's refine the loop.
                }
            }
        }
    }
    ' "$file"
}