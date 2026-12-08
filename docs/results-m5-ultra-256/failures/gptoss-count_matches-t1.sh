count_matches() {
    local pat="$1"
    local file="$2"
    local res=$(grep -F -c "$pat" "$file" 2>/dev/null || echo 0)
    echo "$res"
}