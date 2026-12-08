csv_to_tsv() {
    local file="$1"
    local c="" field="" out="" in_quotes=0
    local first=1
    while IFS= read -r -d '' -t 1 c || [ -n "$c" ]; do
        if (( in_quotes )); then
            if [[ $c == '"' ]]; then
                if IFS= read -r -d '' -t 1 c && [[ $c == '"' ]]; then
                    field+='"'
                else
                    in_quotes=0
                fi
            elif [[ $c == $'\r' ]]; then
                :
            elif [[ $c == $'\n' ]]; then
                field+='\n'
            else
                field+="$c"
            fi
        else
            case $c in
                '"') in_quotes=1 ;;
                ',')
                    if (( first )); then out=""; first=0
                    else out+=$'\t'; fi
                    out+="$field"; field=""
                    ;;
                $'\t') field+='\\t' ;;
                $'\r') : ;;
                $'\n')
                    if (( first )); then out=""; first=0
                    else out+=$'\t'; fi
                    out+="$field"
                    printf '%s\n' "$out"
                    out=""; field=""
                    ;;
                *) field+="$c" ;;
            esac
        fi
    done
    if (( first )) || [[ -n $field ]]; then
        if (( first )); then out=""; first=0
        else out+=$'\t'; fi
        out+="$field"
        printf '%s\n' "$out"
    fi
}