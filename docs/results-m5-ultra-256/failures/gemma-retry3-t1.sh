retry3() {
    local exit_code=0
    for i in {1..3}; do
        if "$@"; then
            return 0
        fi
        exit_code=$?
    done
    return $exit_code
}