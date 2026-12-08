csv_to_tsv() {
    local file="${1:-/dev/stdin}"
    local line buffer record qcount i len c next field in_quotes
    local -a fields

    # read file line‑by‑line, handling CRLF
    while IFS= read -r line || [[ -n $line ]]; do
        line=${line%$'\r'}                 # strip possible CR
        if [[ -z $buffer ]]; then
            buffer=$line
        else
            buffer=$buffer$'\n'$line
        fi

        # count double quotes in the accumulated buffer
        qcount=${#buffer//[^"]/}
        if (( qcount % 2 == 0 )); then   # record is complete
            record=$buffer
            buffer=
            # ---- parse one CSV record ---------------------------------
            fields=()
            field=
            in_quotes=0
            i=0
            len=${#record}
            while (( i < len )); do
                c="${record:i:1}"
                if (( in_quotes )); then
                    if [[ $c == '"' ]]; then
                        next="${record:i+1:1}"
                        if [[ $next == '"' ]]; then
                            field+='"'
                            ((i++))
                        else
                            in_quotes=0
                        fi
                    elif [[ $c == $'\t' ]]; then
                        field+='\\t'
                    elif [[ $c == $'\n' ]]; then
                        field+='\\n'
                    else
                        field+="$c"
                    fi
                else
                    case $c in
                        ',')
                            fields+=("$field")
                            field=
                            ;;
                        '"')
                            in_quotes=1
                            ;;
                        $'\t')
                            field+='\\t'
                            ;;
                        *)
                            field+="$c"
                            ;;
                    esac
                fi
                ((i++))
            done
            fields+=("$field")   # last field

            # output as TSV
            printf '%s' "${fields[0]}"
            for ((i=1; i<${#fields[@]}; i++)); do
                printf '\t%s' "${fields[i]}"
            done
            printf '\n'
            # ----------------------------------------------------------------
        fi
    done

    # handle a possible final record without trailing newline
    if [[ -n $buffer ]]; then
        record=$buffer
        # ---- same parsing code as above (duplicate for brevity) ----------
        fields=()
        field=
        in_quotes=0
        i=0
        len=${#record}
        while (( i < len )); do
            c="${record:i:1}"
            if (( in_quotes )); then
                if [[ $c == '"' ]]; then
                    next="${record:i+1:1}"
                    if [[ $next == '"' ]]; then
                        field+='"'
                        ((i++))
                    else
                        in_quotes=0
                    fi
                elif [[ $c == $'\t' ]]; then
                    field+='\\t'
                elif [[ $c == $'\n' ]]; then
                    field+='\\n'
                else
                    field+="$c"
                fi
            else
                case $c in
                    ',')
                        fields+=("$field")
                        field=
                        ;;
                    '"')
                        in_quotes=1
                        ;;
                    $'\t')
                        field+='\\t'
                        ;;
                    *)
                        field+="$c"
                        ;;
                esac
            fi
            ((i++))
        done
        fields+=("$field")
        printf '%s' "${fields[0]}"
        for ((i=1; i<${#fields[@]}; i++)); do
            printf '\t%s' "${fields[i]}"
        done
        printf '\n'
        # ----------------------------------------------------------------
    fi
}