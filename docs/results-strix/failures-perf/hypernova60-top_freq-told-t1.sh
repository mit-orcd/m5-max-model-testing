top_freq() {
    local file="$1"
    [[ -z "$file" ]] && { echo "Usage: top_freq <file>" >&2; return 1; }

    if [[ ! -r "$file" ]]; then
        echo "Cannot read file: $file" >&2
        return 2
    fi

    LC_ALL=C sort -C "$file" \
        | uniq -c \
        | sort -k1,1nr -k2,2 \
        | head -n 10
}