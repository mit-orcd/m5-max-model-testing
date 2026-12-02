top_errors() {
    local logfile="$1"
    local n="$2"
    # Extract lines containing 'ERROR: '
    local error_lines=()
    grep -E '^.*ERROR: ' "$logfile" | while IFS= read -r line; do
        # Remove leading whitespace? Keep as is after colon space.
        # Signature is text after 'ERROR: ' (including possible spaces)
        # We need to get substring after "ERROR: "
        local sig=""
        # Find position of 'ERROR: '
        local pos=$(grep -n -F 'ERROR: ' "$logfile" | head -1 | cut -d: -f1)  # not reliable
    done
}