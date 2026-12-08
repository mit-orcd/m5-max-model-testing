csv_to_tsv() {
    local file="$1"
    local state=0
    local field=""
    local line=""
    local c
    local prev=""
    local in_quote=0
    local i

    while IFS= read -r line || [ -n "$line" ]; do
        # Handle CRLF
        line="${line%$'\r'}"
        
        for (( i=0; i<${#line}; i++ )); do
            c="${line:$i:1}"
            
            if [ "$in_quote" -eq 1 ]; then
                if [ "$c" = '"' ]; then
                    # Check for escaped quote
                    if [ $((i+1)) -lt ${#line} ] && [ "${line:$((i+1)):1}" = '"' ]; then
                        field+='"'
                        i=$((i+1))
                    else
                        in_quote=0
                    fi
                elif [ "$c" = $'\n' ]; then
                    field+=$'\\n'
                elif [ "$c" = $'\t' ]; then
                    field+=$'\\t'
                else
                    field+="$c"
                fi
            else
                if [ "$c" = '"' ]; then
                    in_quote=1
                elif [ "$c" = ',' ]; then
                    if [ -n "$line" ]; then
                        printf '%s\t' "$field"
                    fi
                    field=""
                elif [ "$c" = $'\n' ]; then
                    field+=$'\\n'
                elif [ "$c" = $'\t' ]; then
                    field+=$'\\t'
                else
                    field+="$c"
                fi
            fi
        done
        
        # End of line (outside quotes)
        if [ "$in_quote" -eq 0 ]; then
            if [ -n "$field" ] || [ -n "$line" ]; then
                printf '%s\n' "$field"
            fi
            field=""
        fi
    done < "$file"
    
    # Handle last field if file ends without newline and we're in a field
    if [ -n "$field" ]; then
        printf '%s\n' "$field"
    fi
}