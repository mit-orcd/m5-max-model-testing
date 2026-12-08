find_dupes() {
  local search_dir="$1"
  find "$search_dir" -type f -exec md5 -r {} + | \
    sort | \
    awk '{
      hash = $1;
      $1 = "";
      sub(/^ /, "", $0);
      path = $0;
      
      # Store paths associated with each hash
      # Since we need groups of 2+, we track them in a map
      if (hash in group_count) {
        group_count[hash]++;
        groups[hash] = groups[hash] " " path;
      } else {
        group_count[hash] = 1;
        groups[hash] = " " path;
      }
    }
    END {
      # Collect valid groups
      for (h in group_count) {
        if (group_count[h] > 1) {
          # Extract paths, sort them, and print
          split(groups[h], paths, " ");
          # In bash/awk, we can't easily re-sort an array easily here, 
      }
    }' 
    # The above logic is complex for single-pass. Let's use a more robust approach:
}