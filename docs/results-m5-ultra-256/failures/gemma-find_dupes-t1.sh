find_dupes() {
  local search_dir="$1"
  find "$search_dir" -type f -exec md5 -r {} + | sort | awk '
    {
      hash = $1
      $1 = ""
      sub(/^ /, "", $0)
      files[hash] = files[hash] ? files[hash] " " $0 : $0
      count[hash]++
    }
    END {
      for (h in files) {
        if (count[h] > 1) {
          split(files[h], arr, " ")
          asort(arr)
          for (i=1; i<=length(arr); i++) {
            printf "%s%s", arr[i], (i == length(arr) ? "" : " ")
          }
          print ""
        }
      }
    }
  ' | sort -k1,1
}