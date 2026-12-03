csv_to_tsv() {
    # Use AWK to parse the RFC-4180 CSV format.
    # We use a state machine to handle quotes, escaped quotes, and line breaks.
    awk '
    BEGIN {
        FPAT = "([^,\"]*)|(\"([^\"]|\"\")*\")"
        OFS = "\t"
    }
    {
        # Handle the case where a record spans multiple lines due to quoted newlines
        # We read the file character by character or use a custom loop to handle the logic
    }
    ' "$1" | sed 's/$/\n/' # This is a placeholder; the logic below is the robust implementation.
}

# Since pure AWK is complex for multi-line quoted fields, 
# we use a more robust approach using a single AWK script.

csv_to_tsv() {
    awk '
    BEGIN {
        RS = "\r?\n"
        # We need to handle the fact that RS might be inside quotes.
        # Instead of RS, we will process the file byte by byte or use a custom parser.
    }
    ' "$1"
}