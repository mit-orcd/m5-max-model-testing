find_dupes() {
    local dir="$1"
    local tmp
    tmp=$(mktemp) || return 1
    trap 'rm -f "$tmp"' RETURN

    find "$dir" -type f -exec md5 -r {} + > "$tmp" 2>/dev/null

    awk '
    {
        hash = $1
        sub(/^[^ ]*  */, "")
        paths[hash] = paths[hash] (paths[hash] ? " " : "") $0
        count[hash]++
    }
    END {
        for (h in paths) {
            if (count[h] >= 2) {
                n = split(paths[h], arr, " ")
                for (i = 1; i <= n; i++) {
                    for (j = i + 1; j <= n; j++) {
                        if (arr[i] > arr[j]) {
                            tmp = arr[i]; arr[i] = arr[j]; arr[j] = tmp
                        }
                    }
                }
                line = arr[1]
                for (i = 2; i <= n; i++) line = line " " arr[i]
                print line
            }
        }
    }' "$tmp" | sort
}