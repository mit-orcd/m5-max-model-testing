find_dupes() {
  local dir=${1?Usage: find_dupes <dir>}
  local -A groups

  # Gather all regular files, compute their MD5, and group by hash
  while IFS= read -r -d '' file; do
    local hash
    hash=$(md5 -r "$file" | awk '{print $1}')
    groups["$hash"]+="$file"$'\n'
  done < <(find "$dir" -type f -print0)

  local output=()
  # For each hash, emit a line if there are at least two files
  for hash in "${!groups[@]}"; do
    local list=${groups[$hash]}
    local count
    count=$(printf '%s' "$list" | grep -c '^')
    (( count >= 2 )) || continue
    local sorted
    sorted=$(printf '%s' "$list" | sort | paste -sd ' ' -)
    output+=("$sorted")
  done

  # Sort groups by the first path in each group
  printf '%s\n' "${output[@]}" | sort
}