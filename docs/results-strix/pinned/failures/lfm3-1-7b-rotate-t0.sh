rotate() {
    local file="$1"
    mkdir -p "$(dirname "$file")"  # ensure directory exists (not needed for .1)
    if [[ -f "${file}.1" ]]; then
        mv "$file" "$file.1"  # shift existing .1 to .2? Wait: description says <file>.1 becomes <file>.2, then <file> becomes <file>.1.
        # Actually typical rotate: move oldest (file) to new name, and shift others down.
        # But here they say: "<file>.1 becomes <file>.2, then <file> becomes <file>.1."
        # So we need to create .2 from existing? Let's parse:
        # Initially file has logs. We want after rotation:
        #   old content of file (which was at level N) goes to file.1
        #   previous file.1 (if existed) becomes file.2, etc.
        # But they only mention one step: <file>.1 becomes <file>.2, then <file> becomes <file>.1.
        # That suggests we need to rename:
        # - If file.1 exists, move it to file.2? Or just shift?
        # Let's implement simple: 
        #   if [ -f "$file.1" ]; then mv "$file.1" "$file.2"; fi
        #   Then mv "$file" "$file.1"
        # But they said <file>.1 becomes <file>.2, meaning the existing .1 moves to .2.
        # So we need to handle both cases: if file.1 exists, rename it to file.2; then rename file to file.1.
    fi
}