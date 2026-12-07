csv_to_tsv() {
    local file="$1"
    local field=""
    local in_quotes=false
    local char=""
    local i=0

    # Read file byte by byte to handle all RFC-4180 cases
    while IFS= read -r -n1 char || [ -n "$char" ]; do
        if [ "$in_quotes" = true ]; then
            if [ "$char" = '"' ]; then
                # Peek next character for escaped quote ""
                if read -r -n1 next_char; then
                    if [ "$next_char" = '"' ]; then
                        field+='"'
                    else
                        in_quotes=false
                        # Put the peeked character back into the stream logic
                        # Since we can't truly "ungetc", we handle it by 
                        # processing the next_char immediately
                        if [ "$next_char" = ',' ]; then
                            printf "%s\t" "$field"
                            field=""
                        elif [ "$next_char" = $'\r' ]; then
                            # Handle CRLF
                            read -r -n1 next_next
                            if [ "$next_next" != $'\n' ]; then
                                # Not a newline, treat as data or handle
                                :
                            fi
                            printf "%s\n" "$field"
                            field=""
                        elif [ "$next_char" = $'\n' ]; then
                            printf "%s\n" "$field"
                            field=""
                        else
                            # Start of next field without comma (invalid CSV but handle)
                            field+="$next_char"
                        fi
                    fi
                else
                    in_quotes=false
                fi
            elif [ "$char" = $'\n' ]; then
                field+='\\n'
            elif [ "$char" = $'\t' ]; then
                field+='\\t'
            else
                field+="$char"
            fi
        else
            if [ "$char" = '"' ]; then
                in_quotes=true
            elif [ "$char" = ',' ]; then
                printf "%s\t" "$field"
                field=""
            elif [ "$char" = $'\r' ]; then
                # Ignore CR, wait for LF
                :
            elif [ "$char" = $'\n' ]; then
                printf "%s\n" "$field"
                field=""
            else
                field+="$char"
            fi
        fi
    done < "$file"

    # Handle last record
    if [ -n "$field" ] || [ "$in_quotes" = true ]; then
        printf "%s\n" "$field"
    elif [ ${#field} -eq 0 ]; then
        # Ensure output always ends with one newline if file was not empty
        [ -s "$file" ] && printf "\n"
    fi
}