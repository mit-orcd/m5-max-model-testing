top_freq() {
    local file=$1
    if [[ -z $file || ! -r $file ]]; then
        echo "Usage: top_freq <file>" >&2
        return 1
    fi
    sort "$file" |
        uniq -c |
        sort -nr |
        head -n 10 |
        awk '{cnt=$1; $1=""; sub(/^ +/, "", $0); print cnt, $0}'
}