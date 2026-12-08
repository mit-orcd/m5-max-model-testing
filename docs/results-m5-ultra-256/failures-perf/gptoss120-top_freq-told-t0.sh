top_freq() {
    local file=$1
    [[ -r $file ]] || return 1

    # Use a temporary directory for sort's temporary files
    local tmpdir
    tmpdir=$(mktemp -d) || return 1

    LC_ALL=C \
    sort -S 50% -T "$tmpdir" "$file" |
    uniq -c |
    sort -nr |
    head -n 10 |
    awk '{cnt=$1; $1=""; sub(/^ +/, ""); print cnt, $0}'

    rm -rf "$tmpdir"
}