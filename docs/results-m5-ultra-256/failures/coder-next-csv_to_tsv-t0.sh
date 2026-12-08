csv_to_tsv() {
    local file="$1"
    local in_quotes=0
    local field=""
    local output=""
    local c prev_c
    local -i i=0
    local -i len
    local line
    local -a fields=()
    
    # Read entire file, handling CRLF
    while IFS= read -r -d '' -n 1 c || [[ -n "$c" ]]; do
        # Remove CR
        [[ "$c" == $'\r' ]] && continue
        
        if (( in_quotes )); then
            if [[ "$c" == '"' ]]; then
                # Check for escaped quote
                if [[ "${line:$((i+1)):1}" == '"' ]]; then
                    field+='"'
                    ((i++))
                    continue
                else
                    in_quotes=0
                    continue
                fi
            elif [[ "$c" == $'\n' ]]; then
                field+='\n'
            elif [[ "$c" == $'\t' ]]; then
                field+='\t'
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
                fields+=("$field")
                field=""
                # Output TSV line
                printf '%s\n' "$(IFS=$'\t'; echo "${fields[*]}")"
                fields=()
            else
                field+="$c"
            fi
        fi
        ((i++))
    done < "$file"
    
    # Handle last record without newline
    if [[ -n "$field" ]] || (( ${#fields[@]} > 0 )); then
        fields+=("$field")
        printf '%s\n' "$(IFS=$'\t'; echo "${fields[*]}")"
    fi
}