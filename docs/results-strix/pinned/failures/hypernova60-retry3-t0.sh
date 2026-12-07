retry3() {
    local rc
    for i in 1 2 3; do
        "$@" || rc=$?
        if [ "$rc" -eq 0 ]; then
            return 0
        fi
    done
    return "$rc"
}