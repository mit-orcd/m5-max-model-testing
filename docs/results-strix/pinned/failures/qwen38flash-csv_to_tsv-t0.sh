csv_to_tsv() {
    local file="$1"
    local line
    local field=""
    local in_quotes=0
    local first_field=1
    local output_line=""
    local i char prev_char
    local len

    # Read the entire file into a variable to handle records spanning multiple lines
    # We need to process character by character to handle quoted fields with newlines
    local content
    content=$(cat "$file")
    # cat strips trailing newlines, but we need to preserve structure.
    # Better approach: read line by line but accumulate records.
    
    # Reset variables
    field=""
    in_quotes=0
    first_field=1
    output_line=""
    
    # We'll process the file line by line, but a record may span multiple lines if inside quotes.
    # We need to detect if we are inside a quoted field when a line ends.
    
    local record=""
    local in_record_quotes=0
    
    # Read lines, preserving trailing newlines is tricky with read.
    # Let's use a different approach: read the whole file and process chars.
    
    # Actually, let's stick to line-by-line but track quote state across lines.
    # We need to handle CRLF.
    
    local line
    local record_buffer=""
    local in_quotes=0
    local first_field_in_record=1
    local output=""
    
    # Read file line by line. Note: read strips trailing newline.
    # We need to know if the original line ended with \n or \r\n.
    # Since we're converting to TSV where newlines in fields become \n, 
    # and record separators are newlines, we can process line by line.
    
    # However, if a quoted field contains a newline, the "line" in the file is part of the field.
    # So we need to accumulate lines until the quote state returns to 0 at the end of a line.
    
    # Let's read the file character by character using a loop.
    # This is slow in bash but correct.
    
    # Alternative: use awk? The problem says Python, Perl, Ruby, PHP, Node are not available.
    # Awk is typically available in bash environments. But the prompt says "Implement in bash".
    # Let's assume pure bash is preferred, or at least standard tools.
    # Let's try a pure bash approach with careful handling.
    
    # Read entire file into an array of characters? Too slow for large files.
    # Let's read line by line and manage state.
    
    # State:
    # - current_field: string being built
    # - in_quotes: 0 or 1
    # - record_fields: array of completed fields for current record
    # - We need to detect end of record. A record ends when we hit a newline outside of quotes.
    
    # Problem: read strips the newline. We need to know if the line ended with a newline.
    # In bash, `read` returns non-zero if EOF is reached without a newline.
    
    local line
    local fields=()
    local current_field=""
    local in_quotes=0
    local first_field=1
    
    # We need to handle the case where the last line has no trailing newline.
    # We'll read line by line. Each line from `read` does NOT include the trailing newline.
    # But if we are inside quotes, the newline is part of the field.
    
    # Let's process the file using a while loop reading lines.
    # We need to append a newline to each line we read, unless it's the last line and there was no newline.
    # Actually, simpler: process character by character from the file.
    
    # Let's use a different strategy: read the whole file, replace CRLF with LF, then process.
    # But reading whole file into a variable might be memory intensive.
    
    # Let's try a robust line-based approach.
    # We read lines. For each line, we process characters.
    # If we are in_quotes at the end of a line, we append a literal newline to current_field and continue to next line.
    # If we are not in_quotes at the end of a line, the line ends the current record.
    
    # But `read` strips the trailing newline. So we don't know if the original had a newline.
    # However, if we are not in quotes, the newline is a record separator.
    # If we are in quotes, the newline is part of the field.
    
    # The issue is: how do we know if the last line had a trailing newline?
    # If the file ends without a newline, the last `read` returns non-zero.
    
    # Let's implement:
    
    local line
    local fields=()
    local current_field=""
    local in_quotes=0
    local first_field=1
    local output=""
    
    # Read lines. Note: IFS= to prevent splitting, -r to prevent backslash interpretation.
    while IFS= read -r line || [[ -n "$line" ]]; do
        # Process each character in the line
        local i=0
        local len=${#line}
        while (( i < len )); do
            char="${line:i:1}"
            if (( in_quotes )); then
                if [[ "$char" == '"' ]]; then
                    # Check if next char is also a quote
                    if (( i + 1 < len )) && [[ "${line:i+1:1}" == '"' ]]; then
                        current_field+='"'
                        (( i += 2 ))
                        continue
                    else
                        # End of quoted field
                        in_quotes=0
                        (( i += 1 ))
                        continue
                    fi
                else
                    current_field+="$char"
                    (( i += 1 ))
                fi
            else
                if [[ "$char" == '"' ]]; then
                    # Start of quoted field
                    in_quotes=1
                    (( i += 1 ))
                elif [[ "$char" == ',' ]]; then
                    # End of field
                    fields+=("$current_field")
                    current_field=""
                    (( i += 1 ))
                else
                    current_field+="$char"
                    (( i += 1 ))
                fi
            fi
        done
        
        # End of line
        if (( in_quotes )); then
            # The newline is part of the field
            current_field+=$'\n'
        else
            # End of record
            fields+=("$current_field")
            current_field=""
            
            # Output the record
            local out_line=""
            local j=0
            local num_fields=${#fields[@]}
            for (( j=0; j<num_fields; j++ )); do
                if (( j > 0 )); then
                    out_line+=$'\t'
                fi
                # Escape tabs and newlines in the field
                local f="${fields[j]}"
                # Replace \ with \\, then \t with \\t, then \n with \\n
                # Order matters: escape backslash first
                f="${f//\\//\\\\}"
                f="${f//$'\t'/\\t}"
                f="${f//$'\n'/\\n}"
                out_line+="$f"
            done
            output+="$out_line"$'\n'
            
            # Reset for next record
            fields=()
            first_field=1
        fi
    done
    
    # Handle case where file ends without newline and we were not in quotes
    # The loop above handles this because of `|| [[ -n "$line" ]]`
    # But if the last line ended a record, it was already output.
    # If the file ends while in_quotes, that's an error in CSV, but we should handle gracefully.
    # If the file ends and current_field is not empty and fields is not empty, we might have an incomplete record.
    # According to RFC 4180, records should be complete.
    
    # If we exit the loop and there's still data in current_field or fields, it means the last record wasn't terminated by a newline.
    # But our loop outputs the record when we hit a newline outside quotes.
    # If the file ends without a trailing newline, the last `read` gets the last line, processes it, and since in_quotes is 0, it outputs the record.
    
    # Wait, there's a bug: if the last line has no trailing newline, `read` still reads it.
    # The `|| [[ -n "$line" ]]` ensures we process it.
    # After processing the last line, if in_quotes is 0, we output the record.
    # So it should be fine.
    
    # But what if the file is empty?
    # If file is empty, the loop doesn't execute, output is empty.
    # The problem says "the output always ends with one [newline]".
    # If there are no records, should we output nothing or a single newline?
    # "Each CSV record becomes one output line". If no records, no output lines.
    # But "the output always ends with one [newline]". This might imply if there's any output, it ends with newline.
    # If no output, no newline.
    
    printf '%s' "$output"
}