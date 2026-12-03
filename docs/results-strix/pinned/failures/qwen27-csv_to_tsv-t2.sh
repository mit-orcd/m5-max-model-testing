csv_to_tsv() {
    local file="$1"
    local line
    local record=""
    local field=""
    local in_quotes=0
    local prev_char=""
    local char
    local i
    local len
    local out=""
    local field_count=0

    # Read the entire file, stripping CR characters
    # We process character by character to handle quoted fields with newlines

    # Remove all CR characters from input
    local content
    content=$(tr -d '\r' < "$file")

    # If the file is empty, output a single newline
    if [[ -z "$content" ]]; then
        printf '\n'
        return
    fi

    # Process character by character
    local in_record=0
    local in_field=0
    local field_buf=""
    local record_buf=""
    local prev_was_quote=0

    len=${#content}
    for (( i=0; i<len; i++ )); do
        char="${content:i:1}"

        if (( in_quotes )); then
            if [[ "$char" == '"' ]]; then
                if (( prev_was_quote )); then
                    # Escaped quote: "" -> "
                    field_buf+="\""
                    prev_was_quote=0
                else
                    # End of quoted field
                    in_quotes=0
                    prev_was_quote=0
                fi
            else
                if [[ "$char" == $'\n' ]]; then
                    field_buf+="\\n"
                elif [[ "$char" == $'\t' ]]; then
                    field_buf+="\\t"
                else
                    field_buf+="$char"
                fi
                prev_was_quote=0
            fi
        else
            if [[ "$char" == '"' ]]; then
                if [[ -z "$field_buf" ]]; then
                    # Start of quoted field
                    in_quotes=1
                    prev_was_quote=0
                else
                    # Quote in middle of unquoted field - treat as literal
                    field_buf+="$char"
                    prev_was_quote=0
                fi
            elif [[ "$char" == ',' ]]; then
                # End of field
                if (( field_count > 0 )); then
                    record_buf+=$'\t'
                fi
                record_buf+="$field_buf"
                field_buf=""
                field_count=$((field_count + 1))
                prev_was_quote=0
            elif [[ "$char" == $'\n' ]]; then
                # End of record
                if (( field_count > 0 )); then
                    record_buf+=$'\t'
                fi
                record_buf+="$field_buf"
                field_buf=""
                field_count=0
                printf '%s\n' "$record_buf"
                record_buf=""
                prev_was_quote=0
            else
                field_buf+="$char"
                prev_was_quote=0
            fi
        fi
    done

    # Handle last record if no trailing newline
    if [[ -n "$field_buf" ]] || (( field_count > 0 )); then
        if (( field_count > 0 )); then
            record_buf+=$'\t'
        fi
        record_buf+="$field_buf"
        printf '%s\n' "$record_buf"
    fi
}