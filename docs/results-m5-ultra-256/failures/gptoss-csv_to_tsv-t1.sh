csv_to_tsv() {
    local file="$1"
    # Read the file, strip CRs (handle CRLF)
    local content
    content=$(sed -e 's/\r$//' "$file" | tr -d '\r')
    local len=${#content}
    local i=0
    local inq=0
    local field=""
    local -a fields=()

    while [ $i -lt $len ]; do
        local c=${content:$i:1}
        if [ $inq -eq 0 ]; then
            case "$c" in
                '"')
                    inq=1
                    ;;
                ',')
                    fields+=("$field")
                    field=""
                    ;;
                $'\n')
                    fields+=("$field")
                    printf '%s\t' "${fields[@]}" | sed 's/\t$//'
                    echo
                    fields=()
                    field=""
                    ;;
                *)
                    field+="$c"
                    ;;
            esac
        else
            if [ "$c" = '"' ]; then
                local next=${content:$((i+1)):1}
                if [ "$next" = '"' ]; then
                    field+='"'
                    i=$((i+1))
                else
                    inq=0
                fi
            elif [ "$c" = $'\n' ]; then
                field+='\\n'
            elif [ "$c" = $'\t' ]; then
                field+='\\t'
            else
                field+="$c"
            fi
        fi
        i=$((i+1))
    done

    # Handle last record if file does not end with a newline
    if [ -n "$field" ] || [ ${#fields[@]} -gt 0 ]; then
        fields+=("$field")
        printf '%s\t' "${fields[@]}" | sed 's/\t$//'
        echo
    fi
}