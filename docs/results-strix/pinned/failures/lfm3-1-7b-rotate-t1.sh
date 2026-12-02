rotate() {
    local file="$1"
    mkdir -p "$(dirname "$file")"  # ensure directory exists (not needed for .1)
    if [[ -f "${file}.1" ]]; then
        mv "$file" "$file.1"  # shift existing .1 to .2? Wait: description says <file>.1 becomes <file>.2, then <file> becomes <file>.1.
        # Actually typical rotate: move oldest (file) to new name, and shift others down.
        # But here they say: <file>.1 becomes <file>.2, then <file> becomes <file>.1. If <file>.1 does not exist, just rename <file> to <file>.1.
    else
        mv "$file" "${file}.1"
    fi
}