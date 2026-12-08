csv_to_tsv() {
    local file="$1"
    local line=""
    local field=""
    local in_quotes=0
    local record=""
    local first_field=1
    local c
    local i=0
    local len
    local -a fields=()

    # Read the entire file, handling CRLF and LF
    # We'll process character by character
    local content
    content=$(cat "$file" 2>/dev/null)
    # Add a sentinel newline to ensure the last record is processed
    content="${content}"$'\n'

    len=${#content}
    i=0
    in_quotes=0
    field=""
    fields=()
    first_field=1

    while (( i < len )); do
        c="${content:$i:1}"

        if (( in_quotes )); then
            if [[ "$c" == '"' ]]; then
                # Check if next char is also a quote (escaped quote)
                if (( i + 1 < len )) && [[ "${content:$((i+1)):1}" == '"' ]]; then
                    field+='"'
                    (( i++ ))
                else
                    # End of quoted field
                    in_quotes=0
                    fields+=("$field")
                    field=""
                fi
            elif [[ "$c" == $'\n' ]]; then
                field+=$'\\n'
            elif [[ "$c" == $'\t' ]]; then
                field+=$'\\t'
            else
                field+="$c"
            fi
        else
            if [[ "$c" == '"' ]]; then
                in_quotes=1
            elif [[ "$c" == ',' ]]; then
                fields+=("$field")
                field=""
            elif [[ "$c" == $'\n' ]]; then
                # End of record
                fields+=("$field")
                field=""
                # Join fields with tab
                local out=""
                local j
                for j in "${!fields[@]}"; do
                    if (( j > 0 )); then
                        out+=$'\t'
                    fi
                    out+="${fields[$j]}"
                done
                printf '%s\n' "$out"
                fields=()
            elif [[ "$c" == $'\r' ]]; then
                # Ignore CR (handle CRLF)
                :
            else
                field+="$c"
            fi
        fi
        (( i++ ))
    done

    # Handle case where file doesn't end with newline: the last record
    # Actually, we added a sentinel newline, so the last record should have been processed.
    # But if the file was empty, we might have an empty record. Let's check.
    # If fields is not empty, it means we have a record without a trailing newline in the original
    # But since we added a sentinel, it should be handled.
    # However, if the file is truly empty, we added a newline, so we'd output an empty line.
    # Let's handle: if the original file was empty, output nothing? Or one empty line?
    # The spec says "The last record may have no trailing newline; the output always ends with one."
    # If the file is empty, there are no records, so output should be empty.
    # But our sentinel approach would create one empty record.
    # Let's check if the original file was empty.
    if [[ ! -s "$file" ]]; then
        return 0
    fi
}