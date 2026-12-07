extract_urls() {
    local IFS=
    while IFS= read -r line; do
        # Print each http:// or https:// URL on its own line
        echo "$line" | grep -oE 'https?://[^[:space:]]+'
    done
}