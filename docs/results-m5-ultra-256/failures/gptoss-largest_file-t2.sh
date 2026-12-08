largest_file() {
  local dir="$1"
  find "$dir" -type f -printf '%s\t%p\n' | sort -nrk1,1 | head -1 | cut -f2-
}