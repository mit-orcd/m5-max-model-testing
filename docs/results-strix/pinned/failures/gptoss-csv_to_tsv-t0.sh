csv_to_tsv() {
  local file=$1
  awk '
  BEGIN {
    # Use a record separator that never occurs
    RS = "\0"
    # Field pattern: either a quoted field or an unquoted field
    FPAT = "([^,]+|\"([^\"]|\"\")*\")"
    # Output field separator
    OFS = "\t"
  }
  {
    # Remove CR characters
    gsub(/\r/, "", $0)

    # Accumulate lines until we have a balanced number of quotes
    buffer = $0
    # Count quotes that are not part of a double-quote escape
    tmp = buffer
    gsub(/""/, "", tmp)
    quote_count = gsub(/"/, "", tmp)

    # If the number of quotes is odd, keep reading more lines
    while (quote_count % 2 == 1) {
      if (getline line < ARGV[1] <= 0) break
      gsub(/\r/, "", line)
      buffer = buffer "\n" line
      tmp = line
      gsub(/""/, "", tmp)
      quote_count += gsub(/"/, "", tmp)
    }

    # Now split the buffer into fields
    n = split(buffer, fields, FPAT)

    # Process each field
    for (i = 1; i <= n; i++) {
      f = fields[i]
      # Remove surrounding quotes if present
      if (f ~ /^"/ && f ~ /"$/) {
        sub(/^"/, "", f)
        sub(/"$/, "", f)
        # Replace escaped double quotes
        gsub(/""/, "\"", f)
        # Replace literal tab and newline with escaped sequences
        gsub(/\t/, "\\t", f)
        gsub(/\n/, "\\n", f)
      }
      fields[i] = f
    }

    # Print the record
    for (i = 1; i <= n; i++) {
      printf "%s%s", fields[i], (i < n ? OFS : "\n")
    }
  }
  ' "$file"
}