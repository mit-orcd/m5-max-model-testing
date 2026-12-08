csv_to_tsv() {
    local file="$1"
    local record=""
    local field=""
    local in_quotes=0
    local char
    local next_char
    local i=0
    local len
    local c
    local output=""
    
    # Read entire file, normalize line endings, strip CR
    local content
    content=$(cat "$file" | tr -d '\r')
    
    len=${#content}
    
    while (( i < len )); do
        c="${content:i:1}"
        
        if (( i + 1 < len )); then
            next_char="${content:i+1:1}"
        else
            next_char=""
        fi
        
        if (( in_quotes == 0 )); then
            if [[ "$c" == '"' ]]; then
                in_quotes=1
            elif [[ "$c" == ',' ]]; then
                record+="$field"$'\t'
                field=""
            elif [[ "$c" == $'\n' ]]; then
                record+="$field"
                printf '%s\n' "$record"
                record=""
                field=""
            else
                field+="$c"
            fi
        else
            if [[ "$c" == '"' ]]; then
                if [[ "$next_char" == '"' ]]; then
                    field+='"'
                    (( i++ ))
                else
                    in_quotes=0
                fi
            else
                field+="$c"
            fi
        fi
        
        (( i++ ))
    done
    
    # Handle last record without newline
    if [[ -n "$record" || -n "$field" ]]; then
        record+="$field"
        printf '%s\n' "$record"
    fi
}