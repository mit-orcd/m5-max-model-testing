top_freq() {
    local file=${1:?Usage: top_freq <file>}
    LC_ALL=C sort -S 50% "$file" |
        uniq -c |
        sort -nr |
        head -n 10 |
        awk '{cnt=$1; $1=""; sub(/^ +/, ""); print cnt " " $0}'
}