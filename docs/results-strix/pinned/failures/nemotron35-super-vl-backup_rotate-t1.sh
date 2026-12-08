backup_rotate() {
    local dir="$1"
    local keep="$2"
    local file
    for file in $(ls -1 "$dir"/backup-*.tar.gz 2>/dev/null | sort -r | tail -n +$((keep + 1))); do
        basename "$file"
        rm -f "$file"
    done
}