extract_urls() {
    local line
    while IFS= read -r line; do
        [[ $line =~ ^(http://|https://) ]] && echo "$line"
    done <<< "$@"
}