csv_col() {
    local target_col="$1"
    local -a header
    IFS=',' read -r -a header

    # Find the index of the column
    local col_idx=-1
    for i in "${!header[@]}"; do
        if [[ "${header[$i]}" == "$target_col" ]]; then
            col_idx=$i
            break
        fi
    done

    if [[ $col_idx -eq -1 ]]; then
        return 1
    fi

    # Print the column values
    # We use awk to handle potential empty lines or trailing newlines
    awk -F',' -v idx="$((col_idx + 1))" 'NR > 1 { print $idx }'
}