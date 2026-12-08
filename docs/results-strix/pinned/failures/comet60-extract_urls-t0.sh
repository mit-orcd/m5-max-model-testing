extract_urls() {
    grep -oE 'https?://[^[:space:]]+' | tr '[:upper:]' '[:lower:]'
}