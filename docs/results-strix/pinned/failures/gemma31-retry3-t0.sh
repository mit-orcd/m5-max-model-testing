retry3() {
    local n=1
    until "$@"; do
        if (( n == 3 )); then
            return $?
        fi
        ((n++))
    done
}