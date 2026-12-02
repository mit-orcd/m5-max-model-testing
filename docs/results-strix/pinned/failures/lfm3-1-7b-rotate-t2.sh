```bash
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
        #   if [ -f "${file}.1" ]; then
        #       mv "$file.1" "$file.2"
        #   fi
        #   Then rename $file -> $file.1 (overwrite old content)
        # However typical rotate command: shift existing logs down, new log appended to file.
        # But here they only ask for one level rotation.
        # We'll follow literal description:
        # 1) <file>.1 becomes <file>.2
        # 2) <file> becomes <file>.1 (i.e., move current file content to .1)
        # So steps:
        #   - If file.1 exists: rename it to file.2? That seems odd because we want file.2 to hold previous level.
        # Let's implement as:
        #   mv "$file" "$file.1"  # move current file content to .1
        #   if [ -f "${file}.1" ]; then
        #       mv "$file.1" "$file.2"
        #   fi? That would lose original.
        # Better: 
        #   We need to preserve old file.1 before overwriting.
        # Let's do:
        #   if [ -f "${file}.1" ]; then
        #       mv -t "$file" "$file.2"? Not needed.
        # Actually typical rotate: 
        #   cp "$file" "$file.1"
        #   shift? Hmm.
        # The simplest interpretation: They want to rotate logs one level:
        #   file.1 -> file.2 (i.e., move the existing .1 up)
        #   file -> file.1 (current content becomes new .1, pushing old .1 to .2 automatically by renaming?).
        # So we can just do: 
        #   mv -f "$file" "$file.1"
        #   if [ -f "${file}.1" ]; then
        #       mv -f "$file.1" "$file.2"? That would move old content to .2, but we already moved current file.
        # This is confusing.
        # Let's re-read: "Rotates logs one level: <file>.1 becomes <file>.2, then <file> becomes <file>.1. If <file>.1 does not exist, just rename <file> to <file>.1."
        # So they describe two steps:
        #   Step A: Move existing .1 to .2.
        #   Step B: Rename current file (without extension) to .1.
        # That implies we need to have a temporary copy of the current file before moving it? Because after step B, the original file is gone. But they want old content to become .1.
        # So maybe they intend:
        #   - If file.1 exists: rename file.1 -> file.2 (so .1 becomes .2)
        #   - Then rename file -> file.1 (current file's content goes to .1, overwriting previous .1? But we just moved it away.)
        # This seems contradictory.
        # Let's think of typical log rotation: you have logs/myapp.log, myapp.log.1, etc. Rotating one level means:
        #   - Move the oldest (myapp.log) to myapp.log.1
        #   - Shift others down: myapp.log.2 becomes myapp.log.3? Actually typical: new file .1 = current log, old .1 -> .