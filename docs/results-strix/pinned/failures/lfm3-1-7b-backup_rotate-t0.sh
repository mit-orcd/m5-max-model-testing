backup_rotate() {
    local dir="$1"
    local keep="$2"
    # Find all files matching backup-*.tar.gz in $dir
    local -a files=()
    for f in "$dir"/*/backup-*.tar.gz; do
        [ -e "$f" ] && files+=("$f")
    done
    # If fewer than keep, nothing to delete
    if [ ${#files[@]} -le $keep ]; then
        return 0
    fi
    # Sort lexicographically descending (newest greatest)
    IFS=$'\n' sorted=($(ls -1 "$dir"/*/backup-*.tar.gz 2>/dev/null | sort -r))
    # Actually we need to preserve original order? Let's just get list and then reverse
    local deleted=()
    for f in "${files[@]}"; do
        # Determine if it should be kept: keep the newest (lexicographically greatest) among all.
        # Since we have sorted descending, first $keep entries are the newest? Wait: "newest = lexicographically greatest names". So highest alphabetical order is newest. We need to delete all but the <keep> newest files. That means we keep the top <keep> elements when sorted by name (lexicographically). But they say "newest = lexicographically greatest names". So we treat that as: among matching files, sort by name descending; the first <keep> entries are the most recent? Actually if newest has highest lexical order, then sorting descending gives newest first. We need to keep only one copy of each file? The command deletes all but the <keep> newest files. So we should delete all files except the top <keep> in that sorted list.
        # For each file in original list (maybe unsorted), check if it's among the kept ones: if its position <= ${#files[@]} - keep? Let's implement simpler:
    fi
}