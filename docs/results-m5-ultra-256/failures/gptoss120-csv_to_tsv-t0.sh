csv_to_tsv() {
    local file="${1:-/dev/stdin}"
    # Read whole input, strip CR characters
    local data
    data=$(tr -d '\r' < "$file")
    local i=0 len=${#data}
    local c next field out_line in_quotes=0

    while (( i < len )); do
        c="${data:i:1}"

        if (( in_quotes )); then
            if [[ $c == '"' ]]; then
                next="${data:i+1:1}"
                if [[ $next == '"' ]]; then
                    field+='"'
                    (( i++ ))               # skip escaped quote
                else
                    in_quotes=0            # closing quote
                fi
            elif [[ $c == $'\n' ]]; then
                field+='\\n'               # preserve line break
            elif [[ $c == $'\t' ]]; then
                field+='\\t'               # preserve tab
            else
                field+="$c"
            fi
        else
            case "$c" in
                ',')
                    # end of field
                    field=${field//$'\t'/\\t}
                    out_line+="${out_line:+$'\t'}$field"
                    field=''
                    ;;
                $'\n')
                    # end of record
                    field=${field//$'\t'/\\t}
                    out_line+="${out_line:+$'\t'}$field"
                    printf '%s\n' "$out_line"
                    out_line=''
                    field=''
                    ;;
                '"')
                    in_quotes=1               # start quoted field
                    ;;
                *)
                    field+="$c"
                    ;;
            esac
        fi
        (( i++ ))
    done

    # Handle final record (may lack trailing newline)
    if [[ -n $field || -n $out_line ]]; then
        field=${field//$'\t'/\\t}
        out_line+="${out_line:+$'\t'}$field"
        printf '%s\n' "$out_line"
    fi
}