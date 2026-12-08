find_dupes() {
  local dir="$1"
  find "$dir" -type f -print0 | while IFS= read -r -d '' f; do
    md5 -r "$f"
  done | sort | awk '
    {
      hash = $1
      path = substr($0, length(hash) + 2)
      if (hash in paths) {
        paths[hash] = paths[hash] "\n" path
      } else {
        paths[hash] = path
      }
    }
    END {
      for (h in paths) {
        n = split(paths[h], arr, "\n")
        if (n >= 2) {
          # sort the paths
          for (i = 1; i <= n; i++)
            for (j = i + 1; j <= n; j++)
              if (arr[j] < arr[i]) {
                tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
              }
          line = arr[1]
          for (i = 2; i <= n; i++)
            line = line " " arr[i]
          result[++count] = arr[1] "\t" line
        }
      }
      # sort groups by first path
      for (i = 1; i <= count; i++)
        for (j = i + 1; j <= count; j++)
          if (result[j] < result[i]) {
            tmp = result[i]; result[i] = result[j]; result[j] = tmp
          }
      for (i = 1; i <= count; i++) {
        idx = index(result[i], "\t")
        print substr(result[i], idx + 1)
      }
    }
  '
}