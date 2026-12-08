retry3() {
    local max_attempts=3
    local attempt=1
    while [ $attempt -le $max_attempts ]; do
        "$@" && return 0
        ((attempt++))
    done
    return $?
}