retry3() {
    local i
    for i in 1 2 3; do
        if "$@"; then
            return 0
        fi
    done
    return $?
}