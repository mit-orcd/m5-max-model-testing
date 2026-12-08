find_dupes() {
    local dir="$1"
    local tmpfile
    tmpfile=$(mktemp)
    trap 'rm -f "$tmpfile"' RETURN

    # Find all regular files, compute md5, sort by md5 then path
    # Use find -type f, then md5 -r for each file
    while IFS= read -r -d '' file; do
        local md5
        md5=$(md5 -r "$file" | awk '{print $1}')
        printf '%s %s\n' "$md5" "$file"
    done < <(find "$dir" -type f -print0 | sort -z) > "$tmpfile"

    # Sort by md5, then by path
    sort -k1,1 -k2 "$tmpfile" | awk '
        {
            md5 = $1
            path = $2
            if (md5 == prev_md5) {
                if (count == 1) {
                    printf "%s", prev_path
                }
                printf " %s", path
                count++
            } else {
                if (count >= 2) {
                    print prev_line
                }
                prev_md5 = md5
                prev_path = path
                prev_line = path
                count = 1
            }
        }
        END {
            if (count >= 2) {
                print prev_line
            }
        }
    ' | sort
}