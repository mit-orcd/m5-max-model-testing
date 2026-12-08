find_dupes() {
    local dir="$1"
    if [[ ! -d "$dir" ]]; then
        echo "find_dupes: $dir: No such directory" >&2
        return 1
    fi

    find "$dir" -type f -print0 | while IFS= read -r -d '' file; do
        local hash
        hash=$(md5 -r "$file" | awk '{print $1}')
        printf "%s\x1f%s\n" "$hash" "$file"
    done | sort -t$'\x1f' -k1,1 -k2,2 | awk -F'\x1f' '
        { files[$1] = files[$1] " " $2 }
        END {
            for (h in files) {
                sub(/^ /, "", files[h])
                split(files[h], arr, " ")
                if (length(arr) > 1) print files[h]
            }
        }
    ' | sort -k1,1
}