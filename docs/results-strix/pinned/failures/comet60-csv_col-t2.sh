csv_col() {
    local name="$1"
    local header
    IFS=',' read -r header
    local cols=()
    local i=0
    local col
    for col in $header; do
        cols+=("$col")
        if [[ "$col" == "$name" ]]; then
            break
        fi
        ((i++))
    done
    local line
    while IFS= read -r line; do
        local vals=()
        IFS=',' read -r -a vals <<< "$line"
        echo "${vals[$i]}"
    done
}