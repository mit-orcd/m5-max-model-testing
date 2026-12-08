csv_to_tsv() {
    local file="$1"
    local in_field=0
    local in_quote=0
    local field=""
    local line=""
    local char
    local prev_char=""
    local IFS=""

    # Read file character by character, handling CRLF
    while IFS= read -r -d '' -n 1 char || [[ -n "$char" ]]; do
        if [[ $in_quote -eq 1 ]]; then
            if [[ "$char" == '"' ]]; then
                if [[ "$prev_char" == '"' ]]; then
                    # Escaped quote ""
                    field+='"'
                    in_quote=0
                else
                    # End of quoted field
                    in_quote=0
                fi
            else
                field+="$char"
            fi
        else
            if [[ "$char" == '"' ]]; then
                if [[ -z "$field" ]]; then
                    in_quote=1
                else
                    # Quote in middle of unquoted field (invalid per RFC but handle gracefully)
                    field+="$char"
                fi
            elif [[ "$char" == $'\n' ]]; then
                # End of record
                # Replace embedded newline with \n and tab with \t
                field="${field//	/\\t}"
                field="${field//$'\n'/\\n}"
                if [[ -n "$line" ]]; then
                    line+=$'\t'"$field"
                else
                    line="$field"
                fi
                echo "$line"
                line=""
                field=""
                prev_char=""
                continue
            elif [[ "$char" == $'\r' ]]; then
                # Skip CR (CRLF handling)
                prev_char="$char"
                continue
            elif [[ "$char" == $'\t' ]]; then
                # Tab in unquoted field -> escape it
                field+="\\t"
            else
                field+="$char"
            fi
        fi
        prev_char="$char"
    done < "$file"

    # Handle last record if no trailing newline
    if [[ -n "$field" ]] || [[ -n "$line" ]]; then
        field="${field//	/\\t}"
        field="${field//$'\n'/\\n}"
        if [[ -n "$line" ]]; then
            line+=$'\t'"$field"
        else
            line="$field"
        fi
        echo "$line"
    fi
}