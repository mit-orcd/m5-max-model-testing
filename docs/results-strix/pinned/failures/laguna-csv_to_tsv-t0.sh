csv_to_tsv() {
    local file="$1"
    local in_quotes=0
    local field=""
    local line=""
    local char
    local prev_char=""
    local crlf_seen=0

    # Read the file character by character
    while IFS= read -r -n1 char || [[ -n "$char" ]]; do
        # Handle CRLF line endings
        if [[ "$char" == $'\r' ]]; then
            # Check if next character is newline
            if [[ -n "$(head -c1 <(tail -c +2 "$file" 2>/dev/null))" ]] && [[ "$(head -c1 <(tail -c +2 "$file" 2>/dev/null))" == $'\n' ]]; then
                # Skip the CR, the LF will be handled in the next iteration
                continue
            else
                # Just a CR, skip it
                continue
            fi
        fi

        # Handle newline (end of record)
        if [[ "$char" == $'\n' ]]; then
            if [[ $in_quotes -eq 1 ]]; then
                # Inside quoted field, add as \n
                field+='\\n'
            else
                # End of record, output the line
                line+="$field"
                echo "$line"
                line=""
                field=""
            fi
            prev_char=""
            continue
        fi

        # Handle tab
        if [[ "$char" == $'\t' ]]; then
            if [[ $in_quotes -eq 1 ]]; then
                # Inside quoted field, add as \t
                field+='\\t'
            else
                # Outside quotes, this is a field separator
                line+="$field"$'\t'
                field=""
            fi
            prev_char=""
            continue
        fi

        # Handle quotes
        if [[ "$char" == '"' ]]; then
            if [[ $in_quotes -eq 1 ]]; then
                if [[ "$prev_char" == '"' ]]; then
                    # Escaped quote, add one quote
                    field+='"'
                    prev_char=""
                    continue
                else
                    # End of quoted field
                    in_quotes=0
                    prev_char=""
                    continue
                fi
            else
                # Start of quoted field
                in_quotes=1
                prev_char=""
                continue
            fi
        fi

        # Regular character
        field+="$char"
        prev_char="$char"
    done < "$file"

    # Handle last field/record if file doesn't end with newline
    if [[ -n "$field" ]] || [[ -n "$line" ]]; then
        line+="$field"
        echo "$line"
    fi
}