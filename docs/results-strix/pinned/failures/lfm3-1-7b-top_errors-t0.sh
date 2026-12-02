top_errors() {
    local logfile="$1"
    local n="$2"
    # Extract lines containing 'ERROR: '
    local error_lines=()
    grep -E '^.*ERROR: ' "$logfile" | while IFS= read -r line; do
        # Remove leading whitespace and extract after 'ERROR: '
        local sig=$(echo "$line" | sed -n 's/^.*ERROR: *\(.*\)$/\1/p' | tr -d '[:space:]')
        # Replace every run of digits with '#'
        sig=$(echo "$sig" | sed 's/[0-9]*//g')
        error_lines+=("$sig")
    done
    # Count frequencies
    declare -A counts
    for sig in "${error_lines[@]}"; do
        # Skip empty signatures?
        if [[ -n "$sig" ]]; then
            ((counts["$sig"]++))
        fi
    done
    # If no error lines, print nothing and return
    if [[ ${#error_lines[@]} -eq 0 ]]; then
        return
    fi
    # Build list of signatures with counts
    local -A sig_counts
    for sig in "${!counts[@]}"; do
        sig_counts["$sig"]=$counts["$sig"]
    done
    # Sort by count descending, then signature ascending
    # Use awk to sort: first field is count, second is signature
    # We'll create a temporary file with entries "count signature"
    local -A temp_counts
    for sig in "${!sig_counts[@]}"; do
        temp_counts["$sig"]=$sig_counts["$sig"]
    done
    # Actually we need to sort the signatures based on counts and then name.
    # Simpler: use 'sort' with custom fields. We'll create array of "signature count".
    # Let's just iterate and output lines sorted using bash sort -t ' ' -k1,1,1nr -k2,2,2? Not straightforward.
    # Instead, we can generate a list of signatures and counts, then use sort.
    # We'll do: for each sig, echo "$sig $sig_counts[$sig]"
    > /tmp/top_errors_list
    for sig in "${!sig_counts[@]}"; do
        echo "$sig ${sig_counts[$sig]}"
    done
    # Sort by count descending (second field) then signature ascending (first field? Wait: we have "signature count". Actually we want output "<count> <signature>"
    # So line is count signature. Sorted by count desc, then signature asc.
    sort -t ' ' -k2,2nr -k1,1 /tmp/top_errors_list
    # Now extract first and second fields? The above sorts on whitespace; but we have two spaces between number and signature? No: "count signature" separated by space. So field2 is count, field1 is signature. That's wrong.
    # Let's restructure: output as "<signature> <count>"? Problem says: Output one per line as '<count> <signature>', sorted by count descending, then signature ascending.
    # So we need lines: count signature. So first field = count, second = signature.
    # We'll generate "count sig" and sort accordingly.
    > /tmp/top_errors_list
    for sig in "${!sig_counts[@]}"; do
        echo "${sig_counts[$sig]} ${sig}"
    done
    sort -t ' ' -k1,1nr -k2,2 /tmp/top_errors_list
    # Now print each line
    while IFS=' ' read -r cnt sig; do
        printf '%s %s\n' "$cnt" "$sig"
    done < /tmp/top_errors_list
    rm -f /tmp/top_errors_list
}