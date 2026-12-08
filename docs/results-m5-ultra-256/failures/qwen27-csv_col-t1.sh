csv_col() {
    local name="$1"
    local header
    header=$(read -r)
    IFS=',' read -ra cols <<< "$header"
    local idx=-1
    for i in "${!cols[@]}"; do
        # Trim whitespace
        local col="${cols[$i]# }"
        col="${col% }"
        if [[ "$col" == "$name" ]]; then
            idx=$i
            break
        fi
    done
    if [[ $idx -eq -1 ]]; then
        return 1
    fi
    while IFS= read -r line; do
        IFS=',' read -ra fields <<< "$line"
        printf '%s\n' "${fields[$idx]}"
    done
}