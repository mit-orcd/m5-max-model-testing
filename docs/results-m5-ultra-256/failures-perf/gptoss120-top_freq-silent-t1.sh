top_freq() {
    local file=$1
    [[ -r $file ]] || { echo "Cannot read $file" >&2; return 1; }

    sort -T "${TMPDIR:-/tmp}" -S 50% "$file" |
        uniq -c |
        sort -k1,1nr -k2,2 |
        head -n 10 |
        awk '{cnt=$1; $1=""; sub(/^ +/, ""); print cnt, $0}'
}