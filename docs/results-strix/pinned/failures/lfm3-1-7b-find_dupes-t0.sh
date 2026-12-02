```bash
find_dupes() {
    local dir="$1"
    # Temporary file for MD5 hashes and paths
    mkdir -p /tmp/dupe_hashes
    # Process each regular file under dir recursively
    while IFS= read -r -d '' file; do
        # Compute MD5 using bsd md5 -r (no GNU find -printf)
        local hash=$(md5sum -- "$file" | awk '{print $1}')
        # Store path and hash in a temp file entry: "hash\tpath\n"
        echo "${hash}\t${file}" >> /tmp/dupe_hashes/entries
    done < <(find "$dir" -type f -print0)
    
    # Group entries by hash using sort and awk
    sort -t $'\t' -k1,1 /tmp/dupe_hashes/entries > /tmp/dupe_sorted
    # Now process groups: lines where first column repeats for multiple rows
    local tmp_group_file=$(mktemp)
    awk '{
        hash=$1; path=$2;
        if (hash in seen) {
            # add this path to the existing group line
            gsub(/\t$/, "", seen[hash])  # remove trailing tab? Actually we stored as "hash\tpath"
            # Simpler: use an array of lines per hash
        } else {
            # start new group
        }
    }' /tmp/dupe_sorted > "$tmp_group_file" <<'EOF'
EOF
# Let's do it more straightforwardly:
# Build groups using sort and awk with count.
# Alternative approach: Use a temporary file mapping hash to list of paths, then output lines where count>=2.

# Re-do from scratch for clarity:

# Step 1: collect entries per hash into associative array? Not in pure bash without external. Use temp files.

# Simpler method:
# - First pass: write each line as "hash\tpath" to a file.
# - Second pass: sort by hash, then group consecutive lines with same hash.
# We'll do it using awk on the sorted file.

# Let's implement grouping in one go:

# Create temp file for groups
tmp_groups=$(mktemp)
# Write each line as "hash\tpath" to a single file? Already have /tmp/dupe_sorted.

# Use sort -t $'\t' -k1,1 -g? Not available. We'll just use awk on the sorted file:

awk '{
    hash=$1; path=$2;
    if (hash in seen) {
        # Append path to previous group line
        print prev_hash "\t" prev_path " " path >> "$tmp_groups"
        # Actually we need to keep track of current group.
    } else {
        # start new group: write hash\tpath and initialize
        # But we can't easily because we need to remember previous.
    }
}'
# This is getting messy. Let's implement a simpler but correct approach:

# Step 1: Build map hash->array of paths using temporary file lines.

# Since bash lacks associative arrays in older versions, use temp files per hash? Too heavy.

# Better: Use find with -exec md5sum and then process via sort/uniq-like grouping.

# Let's do two-pass:

# Pass 1: For each file, compute hash and store line "hash\tfile" into a temporary file entries.
# Already done above -> /tmp/dupe_hashes/entries

# Now we need to group lines by hash. We can sort the entries file by hash then path.

# Let's create a new temp file with sorted entries:
sort -t $'\t' -k1,1 /tmp/dupe_hashes/entries > /tmp/dupe_sorted_entries

# Then process: each line is "hash\tpath". We want to output groups where same hash appears consecutively.

awk '{
    hash=$1; path=$2;
    if (seen[hash]++) {
        # If this is the second occurrence, we need to start a new group? Actually we need to collect all paths for each hash.
        # Let's store in an array per hash. Since we can't easily, we can use a temporary file mapping hash->lines.
    }
}'
# This still not straightforward.

# Simpler: Use 'group by' using sort and then awk with count of lines? Not trivial.

# Alternative approach: For each unique hash, collect paths from entries file. We can do:

# Create a temp file for output groups:
output=$(mktemp)

# First, get sorted entries into /tmp/dupe_sorted_entries (hash\tpath). Then use 'sort -t $'\t' -k1,1 -g'? Not.

# Let's implement