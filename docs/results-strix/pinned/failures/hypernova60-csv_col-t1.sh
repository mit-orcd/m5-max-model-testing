csv_col() {
    local col_name="$1"
    local idx=$(awk -F',' -v name="$col_name" '
        NR==1 {
            for (i=1; i<=NF; i++) {
                if ($i == name) { print i; exit }
            }
        }
    ')

    if [ -z "$idx" ]; then
        echo "Column '$col_name' not found" >&2
        return 1
    fi

    awk -F',' -v col=$idx '
        NR>1 {
            for (i=1; i<=NF; i++) {
                if (i == col) { print $i; break }
            }
        }
    '
}