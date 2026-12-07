top_freq() {
    local file="$1"
    if [[ -z $file ]]; then
        echo "Usage: top_freq <file>" >&2
        return 1
    fi
    LC_ALL=C sort "$file" | uniq -c | \
        sort -k1,1nr -k2,2 | head -n 10
}