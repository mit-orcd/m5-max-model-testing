retry3() {
    local attempts=0
    local last_exit=0
    while (( attempts < 3 )); do
        "$@" && return 0
        last_exit=$?
        ((attempts++))
    done
    exit "$last_exit"
}