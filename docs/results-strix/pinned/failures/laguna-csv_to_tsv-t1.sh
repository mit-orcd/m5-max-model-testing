csv_to_tsv() {
    local file="$1"
    local in_quotes=0
    local field=""
    local line=""
    local char
    local prev_char=""
    local crlf_seen=0

    while IFS= read -r line || [[ -n "$line" ]]; do
        # Remove any trailing CR (handle CRLF)
        line="${line%$'\r'}"
        
        for (( i=0; i<${#line}; i++ )); do
            char="${line:$i:1}"
            
            if [[ $in_quotes -eq 1 ]]; then
                if [[ "$char" == '"' ]]; then
                    if [[ "${line:$((i+1)):1}" == '"' ]]; then
                        # Escaped quote
                        field+='"'
                        ((i++))
                    else
                        # End of quoted field
                        in_quotes=0
                    fi
                else
                    field+="$char"
                fi
            else
                if [[ "$char" == '"' ]]; then
                    in_quotes=1
                elif [[ "$char" == ',' ]]; then
                    # Output field with tabs and newlines escaped
                    printf '%s' "${field//$'\t'/\\t}" | tr '\n' '\a' | sed 's/\a/\\n/g'
                    field=""
                elif [[ "$char" == $'\n' ]]; then
                    # End of record
                    printf '%s\n' "$(printf '%s' "${field//$'\t'/\\t}" | tr '\n' '\a' | sed 's/\a/\\n/g')"
                    field=""
                else
                    field+="$char"
                fi
            fi
        done
        
        # Handle any remaining field after line ends
        if [[ ${#field} -gt 0 ]] || [[ $in_quotes -eq 0 ]]; then
            printf '%s\n' "$(printf '%s' "${field//$'\t'/\\t}" | tr '\n' '\a' | sed 's/\a/\\n/g')"
            field=""
        fi
    done < "$file"
    
    # Handle any remaining field if file doesn't end with newline
    if [[ ${#field} -gt 0 ]] || [[ $in_quotes -eq 0 ]]; then
        printf '%s\n' "$(printf '%s' "${field//$'\t'/\\t}" | tr '\n' '\a' | sed 's/\a/\\n/g')"
    fi
}