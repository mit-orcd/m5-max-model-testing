retry3() {
    local i=0 rc
    while (( i++ < 3 )); do
        "$@" || rc=$?
        if (( rc == 0 )); then
            return 0
        fi
    done
    return $rc
}