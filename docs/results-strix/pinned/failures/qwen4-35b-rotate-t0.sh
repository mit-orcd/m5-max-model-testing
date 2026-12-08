rotate() {
  local file="$1"
  local i=9
  while [ -e "${file}.$((i))" ]; do
    mv "${file}.$i" "${file}.$((i + 1))"
    i=$((i - 1))
  done
  [ -e "${file}" ] && mv "${file}" "${file}.1"
}