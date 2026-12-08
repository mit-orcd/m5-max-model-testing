extract_urls() {
    # Read from stdin, extract http/https URLs, one per line, preserving order
    grep -oE 'https?://[^[:space:]]+' || true
}