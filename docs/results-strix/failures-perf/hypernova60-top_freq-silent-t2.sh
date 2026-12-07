top_freq() {
    local file=$1
    if [[ -z $file ]]; then
        echo "Usage: top_freq <file>" >&2
        return 1
    fi
    if [[ ! -r $file ]]; then
        echo "Cannot read $file" >&2
        return 1
    fi
    sort "$file" | uniq -c |
        sort -k1,1nr |
        head -n 10 |
        sed -E 's/^ *//'
}