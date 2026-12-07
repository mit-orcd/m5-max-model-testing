csv_to_tsv() {
    local file=$1
    # Read file, strip CR characters (CRLF -> LF)
    local data
    data=$(tr -d '\r' < "$file")
    # Ensure there is a trailing newline to process the last record
    data+=$'\n'

    local field='' record='' result=''
    local i len
    inside_quotes=false

    len=${#data}
    i=0
    while (( i < len )); do
        local ch=${data:i:1}

        if $inside_quotes; then
            case "$ch" in
                \")
                    # Handle escaped quote or closing quote
                    if (( i + 1 < len )) && ${data:i+1:1} == \"; then
                        field+='"'
                        (( i++ ))               # skip the escaped quote
                    else
                        inside_quotes=false    # closing quote
                    fi
                    continue
                    ;;
                $'\t')
                    field+='\t'               # literal tab -> \t
                    ;;
                $'\n')
                    field+='\n'               # literal newline -> \n
                    ;;
                *)
                    field+=$ch
                    ;;
            esac
        else
            case "$ch" in
                \")
                    inside_quotes=true
                    ;;
                ',')
                    record+=$field
                    field=''
                    (( i++ ))                 # skip the comma
                    continue
                    ;;
                $'\n')
                    record+=$field
                    result+=$record$'\n'
                    field=''
                    record=''
                    ;;
                *)
                    field+=$ch
                    ;;
            esac
        fi
        (( i++ ))
    done

    printf '%s' "$result"
}