find_dupes() {
    local dir="$1"
    local tmpfile
    tmpfile=$(mktemp)
    trap 'rm -f "$tmpfile"' EXIT

    # Find all regular files, compute MD5, output "hash filepath"
    # On macOS, md5 -r outputs "hash  filepath" (two spaces)
    find "$dir" -type f -exec sh -c '
        for f do
            hash=$(md5 -r "$f" 2>/dev/null | cut -d" " -f1)
            if [ -n "$hash" ]; then
                printf "%s  %s\n" "$hash" "$f"
            fi
        done
    ' sh {} + > "$tmpfile"

    # Sort by hash, then by path
    sort -k1,1 -k2 "$tmpfile" | awk '
    {
        hash = $1
        path = $2
        for (i = 3; i <= NF; i++) {
            path = path " " $i
        }
        if (hash == prev_hash) {
            group = group " " path
            count++
        } else {
            if (count >= 2) {
                # Sort the group internally by path (space separated)
                n = split(group, paths, " ")
                # Simple bubble sort for small groups or use asorti if available (not in standard awk)
                # Re-sort using shell sort logic via array
                for (i = 1; i <= n; i++) {
                    for (j = i + 1; j <= n; j++) {
                        if (paths[i] > paths[j]) {
                            tmp = paths[i]
                            paths[i] = paths[j]
                            paths[j] = tmp
                        }
                    }
                }
                out = ""
                for (i = 1; i <= n; i++) {
                    out = out (i > 1 ? " " : "") paths[i]
                }
                print out
            }
            prev_hash = hash
            group = path
            count = 1
        }
    }
    END {
        if (count >= 2) {
            n = split(group, paths, " ")
            for (i = 1; i <= n; i++) {
                for (j = i + 1; j <= n; j++) {
                    if (paths[i] > paths[j]) {
                        tmp = paths[i]
                        paths[i] = paths[j]
                        paths[j] = tmp
                    }
                }
            }
            out = ""
            for (i = 1; i <= n; i++) {
                out = out (i > 1 ? " " : "") paths[i]
            }
            print out
        }
    }'
}