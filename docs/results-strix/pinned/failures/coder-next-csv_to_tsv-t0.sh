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
    
    while [ $i -lt $len ]; do
        c="${content:$i:1}"
        
        case "$state" in
            "field")
                if [ "$c" = '"' ]; then
                    state="quoted"
                elif [ "$c" = ',' ]; then
                    # Process tab and newline in field
                    field="${field//\\t/\\\\t}"
                    field="${field//$'\n'/\\\\n}"
                    output="${output}${field}"
                    field=""
                    if [ $((i+1)) -lt $len ]; then
                        output="${output}"$'\t'
                    fi
                elif [ "$c" = $'\n' ]; then
                    # Process tab and newline in field
                    field="${field//\\t/\\\\t}"
                    field="${field//$'\n'/\\\\n}"
                    output="${output}${field}"
                    field=""
                    output="${output}"$'\n'
                else
                    field="${field}${c}"
                fi
                ;;
            "quoted")
                if [ "$c" = '"' ]; then
                    # Check for escaped quote
                    if [ $((i+1)) -lt $len ] && [ "${content:$((i+1)):1}" = '"' ]; then
                        field="${field}\""
                        i=$((i+1))
                    else
                        state="field"
                    fi
                else
                    field="${field}${c}"
                fi
                ;;
        esac
        i=$((i+1))
    done
    
    # Handle last field if not newline-terminated
    if [ "$state" = "field" ] && [ -n "$field" ]; then
        field="${field//\\t/\\\\t}"
        field="${field//$'\n'/\\\\n}"
        output="${output}${field}"
    fi
    
    # Ensure final newline
    if [ -n "$output" ]; then
        printf '%s\n' "$output"
    else
        printf '\n'
    fi
}