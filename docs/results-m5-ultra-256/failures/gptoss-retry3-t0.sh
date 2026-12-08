retry3() {
  local attempts=3
  local i
  for ((i=1; i<=attempts; i++)); do
    "$@" && exit 0
  done
  exit $?
}