csv_to_tsv() {
    local file="$1"
    local in_quote=0
    local field=""
    local output=""
    local c

    while IFS= read -r -n 1 c || [[ -n $c ]]; do
        if [[ $in_quote -eq 1 ]]; then
            if [[ $c == '"' ]]; then
                # Peek next char
                local next
                if IFS= read -r -n 1 next; then
                    if [[ $next == '"' ]]; then
                        field+='"'
                        continue
                    else
                        in_quote=0
                        output+="$field$c"
                        field=""
                        continue
                    fi
                fi
            fi
            field+="$c"
        else
            if [[ $c == '"' ]]; then
                in_quote=1
            elif [[ $c == $'\t' ]]; then
                output+="$field"$'\t'
                field=""
            elif [[ $c == $'\n' ]]; then
                output+="$field"$'\n'
                field=""
            elif [[ $c == $'\r' ]]; then
                continue
            else
                field+="$c"
            fi
        fi
    done < "$file"

    if [[ -n $field ]]; then
        output+="$field"$'\n'
    fi

    printf '%s' "$output"
}