csv_to_tsv() {
    local file="$1"
    local state="field"
    local field=""
    local c prev_c
    local i=0
    local len
    local output=""
    
    # Read entire file into variable, handling CRLF and missing final newline
    local content
    content=$(cat "$file" | tr -d '\r')
    len=${#content}
    
    # Process character by character
    while [ $i -lt $len ]; do
        c="${content:$i:1}"
        
        case "$state" in
            "field")
                if [ "$c" = '"' ]; then
                    state="quoted"
                elif [ "$c" = ',' ]; then
                    # Process tab and newline in field
                    field=$(printf '%s' "$field" | sed 's/\t/\\t/g; s/$/\\n/' | sed '$ s/\\n$//')
                    output="${output}${field}"
                    field=""
                    state="field"
                elif [ "$c" = $'\n' ]; then
                    # Process tab and newline in field
                    field=$(printf '%s' "$field" | sed 's/\t/\\t/g')
                    output="${output}${field}"
                    field=""
                    state="field"
                    output="${output}"$'\n'
                else
                    field="${field}${c}"
                fi
                ;;
            "quoted")
                if [ "$c" = '"' ]; then
                    # Check for escaped quote
                    if [ "${content:$((i+1)):1}" = '"' ]; then
                        field="${field}\""
                        i=$((i+1))
                    else
                        state="quoted_end"
                    fi
                else
                    field="${field}${c}"
                fi
                ;;
            "quoted_end")
                if [ "$c" = ',' ]; then
                    # Process tab and newline in field
                    field=$(printf '%s' "$field" | sed 's/\t/\\t/g; s/$/\\n/' | sed '$ s/\\n$//')
                    output="${output}${field}"
                    field=""
                    state="field"
                elif [ "$c" = $'\n' ]; then
                    # Process tab and newline in field
                    field=$(printf '%s' "$field" | sed 's/\t/\\t/g')
                    output="${output}${field}"
                    field=""
                    state="field"
                    output="${output}"$'\n'
                elif [ "$c" = '"' ]; then
                    # Another quote, go back to quoted state
                    state="quoted"
                else
                    # Invalid state - treat as part of field
                    field="${field}${c}"
                    state="quoted"
                fi
                ;;
        esac
        i=$((i+1))
    done
    
    # Handle last field
    case "$state" in
        "field")
            field=$(printf '%s' "$field" | sed 's/\t/\\t/g')
            output="${output}${field}"
            ;;
        "quoted")
            field=$(printf '%s' "$field" | sed 's/\t/\\t/g; s/$/\\n/' | sed '$ s/\\n$//')
            output="${output}${field}"
            ;;
        "quoted_end")
            field=$(printf '%s' "$field" | sed 's/\t/\\t/g')
            output="${output}${field}"
            ;;
    esac
    
    # Output with final newline
    printf '%s\n' "$output"
}