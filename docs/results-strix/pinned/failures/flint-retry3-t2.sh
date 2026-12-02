retry3() {
  local last_exit=1
  local i
  for ((i=1; i<=3; i++)); do
    if "$@"; then
      return 0
    fi
    last_exit=$?
  done
  return "$last_exit"
}