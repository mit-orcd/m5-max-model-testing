csv_to_tsv() {
    local file="$1"
    local c="" field="" out="" in_quotes=0
    local first=1
    while IFS= read -r -d '' -t 999999 c 2>/dev/null || [ -n "$c" ]; do
        if [ "$in_quotes" -eq 1 ]; then
            case "$c" in
                '"') in_quotes=0 ;;
                $'\t') field+='\t' ;;
                $'\n') field+='\n' ;;
                *) field+="$c" ;;
            esac
        else
            case "$c" in
                '"') in_quotes=1 ;;
                ',')
                    if [ $first -eq 1 ]; then out+="$field"; first=0
                    else out+=$'\t'"$field"; field="" ; fi ;;
                $'\r') ;;
                $'\n')
                    if [ $first -eq 1 ]; then out+="$field"
                    else out+=$'\t'"$field"; fi
                    printf '%s\n' "$out"
                    out=""; field=""; first=1 ;;
                $'\t') field+='\t' ;;
                *) field+="$c" ;;
            esac
        fi
    done
    if [ $first -eq 0 ] || [ -n "$field" ]; then
        if [ $first -eq 1 ]; then out+="$field"
        else out+=$'\t'"$field"; fi
        printf '%s\n' "$out"
    fi
}