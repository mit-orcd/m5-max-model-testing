top_errors() {
    local logfile="$1"
    local n="$2"
    # Extract lines containing 'ERROR: '
    local error_lines
    error_lines=$(grep -i '^ERROR:' "$logfile" 2>/dev/null)
    
    if [[ -z "$error_lines" ]]; then
        return
    fi
    
    # Process each line to get signature after 'ERROR: '
    # Remove the prefix and capture the rest, replace digits with '#'
    local signatures
    signatures=$(echo "$error_lines" | grep -i '^ERROR:' | sed 's/^[[:space:]]*ERROR:[[:space:]]*//' | tr -d '\r\n')
    
    # Replace each digit run with '#'
    # Use regex to replace digits sequences; but we can do per line
    local count_map
    while IFS= read -r line; do
        # Remove leading/trailing whitespace? Already stripped.
        # Extract signature: everything after 'ERROR:' (already removed prefix)
        # Actually we have the whole line without prefix. Need to get text after 'ERROR: '
        # Simpler: from original lines, use grep -i '^ERROR:' and then cut after that.
    done
}