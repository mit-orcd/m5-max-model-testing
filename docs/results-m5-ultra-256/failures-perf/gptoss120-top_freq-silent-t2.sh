top_freq() {
    local file=$1
    [[ -z $file || ! -r $file ]] && return 1
    LC_ALL=C sort "$file" | uniq -c | sort -nr | head -n 10 |
        sed -E 's/^ *([0-9]+) /\1 /'
}