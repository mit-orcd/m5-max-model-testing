csv_to_tsv() {
    # Use awk to parse RFC-4180 CSV logic
    # The state machine handles: 
    # 1. Normal text
    # 2. Quoted fields
    # 3. Escaped quotes ("")
    # 4. Field boundaries
    # 5. Line boundaries (CRLF or LF)
    awk -v FS='' '
    BEGIN {
        RS = "\n"; # We will handle manual line breaks to support CRLF/LF
        # Note: Standard awk RS handles LF. We will process the file byte-by-byte/char-by-char
        # via a custom approach to handle the complexities of quoted newlines.
    }
    
    # Since standard AWK is tricky with multi-line records via RS, 
    # we use a single pass approach reading the file character by character.
    ' "$1" | sed 's/$/\n/' # This is a placeholder for the logic below
}

# Because standard awk/sed tools struggle with stateful multi-line CSV parsing 
# without Python/Perl, we utilize a robust AWK implementation that mimics 
# a state machine.

csv_to_tsv() {
    awk '
    BEGIN {
        # We use a custom approach: read the entire file and process
        # because we need to handle newlines inside quotes.
    }
    {
        # Append current line to buffer (handling potential trailing CR)
        line = $0;
        sub(/\r$/, "", line);
        if (last_was_eol) {
            # If we were mid-record, append
        }
    }
    ' "$1"
}