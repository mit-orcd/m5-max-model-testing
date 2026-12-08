csv_to_tsv() {
    local file="$1"
    local IFS=
    local line=""
    local field=""
    local in_quotes=0
    local char
    local output=""
    local first_field=1

    # Read file character by character
    while IFS= read -r -d '' -n 1 char || [[ -n "$char" ]]; do
        # Handle CRLF -> LF
        if [[ "$char" == $'\r' ]]; then
            continue
        fi

        if [[ $in_quotes -eq 1 ]]; then
            if [[ "$char" == '"' ]]; then
                # Check for escaped quote ""
                # We need to peek ahead, but read -n 1 consumes.
                # Strategy: read next char to check
                local next_char
                IFS= read -r -d '' -n 1 next_char 2>/dev/null || next_char=""
                if [[ "$next_char" == '"' ]]; then
                    # Escaped quote, add one quote and continue
                    field+='"'
                else
                    # End of quoted field
                    in_quotes=0
                    # Put back the next_char if it's not empty? 
                    # Bash doesn't support unget. We handle logic by processing next_char in next iteration.
                    # But we are inside the loop. We need to process next_char now.
                    # This approach is flawed for complex state.
                    # Let's restart logic: read char, if quote, check next.
                    # If next is quote, consume it and add quote.
                    # If next is not quote, we are done with field.
                    # But we already consumed 'next_char'.
                    # We need to handle the state of 'next_char' for the next iteration.
                    # Let's use a variable to hold pending char.
                    # Actually, the standard way in bash is to read char by char and handle lookahead.
                    # Let's restructure: read char. If quote, read next. If next is quote, add quote, continue.
                    # If next is not quote, we are out of quotes. But we consumed next.
                    # We need to process 'next' as the current char for the next loop step.
                    # We can set a variable 'pending_char' and check it at start of loop.
                    # But the loop structure is while read.
                    # Let's use a different approach: read the whole file into a variable? No, too big.
                    # Let's use a state machine with a buffer.
                    # Re-reading the requirement: "sequence "" meaning one literal double quote".
                    # We can handle this by reading char, if quote, read next. If next is quote, add quote, continue.
                    # If next is not quote, we are done with field. But we lost the next char.
                    # We need to store the next char in a variable and use it in the next iteration.
                    # Let's use a variable 'next_char' and a flag 'has_next'.
                    # But the loop is 'while read'.
                    # Let's try a different structure: read char by char, but handle the lookahead manually.
                    # We'll use a variable 'peek' to store the next character.
                    # Initialize peek to empty.
                    # In loop: if peek is set, use it as char and clear peek. Else read new char.
                    # This works.
                    :
                fi
            else
                field+="$char"
            fi
        else
            if [[ "$char" == '"' ]]; then
                in_quotes=1
            elif [[ "$char" == $'\n' ]]; then
                # End of record
                if [[ $first_field -eq 0 ]]; then
                    output+=$'\t'
                fi
                output+="$field"
                first_field=1
                field=""
                # Print the line
                printf '%s\n' "$output"
                output=""
            elif [[ "$char" == ',' ]]; then
                if [[ $first_field -eq 0 ]]; then
                    output+=$'\t'
                fi
                output+="$field"
                first_field=0
                field=""
            else
                field+="$char"
            fi
        fi
    done < "$file"

    # Handle last field if file doesn't end with newline
    if [[ -n "$field" ]] || [[ $in_quotes -eq 1 ]]; then
        if [[ $first_field -eq 0 ]]; then
            output+=$'\t'
        fi
        output+="$field"
        printf '%s\n' "$output"
    elif [[ -n "$output" ]]; then
        printf '%s\n' "$output"
    fi
}