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
                        # Escaped quote, add one quote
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
                    # End of field
                    echo -e "${field//$'\t'/\\\\t}" | tr '\n' '\a'
                    field=""
                elif [[ "$char" == $'\t' ]]; then
                    # Tab in unquoted field (shouldn't happen per RFC, but handle)
                    field+='\t'
                else
                    field+="$char"
                fi
            fi
        done
        
        # Handle last field in line
        if [[ $in_quotes -eq 0 ]]; then
            echo -e "${field//$'\t'/\\\\t}" | tr '\n' '\a'
            field=""
        fi
    done < "$file"
    
    # Handle any remaining field (in case file doesn't end with newline)
    if [[ -n "$field" ]]; then
        echo -e "${field//$'\t'/\\\\t}" | tr '\n' '\a'
    fi
}