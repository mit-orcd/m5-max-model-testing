csv_col() {
    local name="$1"
    awk -F',' 'NR==1 {for(i=1;i<=NF;i++) col[i]=$i; next} {print col[argindex]}'
}