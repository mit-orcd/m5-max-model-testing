```bash
csv_to_tsv() {
  local file="$1"
  local buffer=""
  local in_record=0
  local any=0

  local process() {
    local rec="$1"
    printf '%s' "$rec" | awk '
      BEGIN{RS="\0"; FPAT="([^,]+)|(\"([^\"]|\"\")*\")"}
      {
        out=""
        for(i=1;i<=NF;i++){
          f=$i
          sub(/^"/,"",f)
          sub(/"$/,"",f)
          gsub(/""/,"\"",f)
          gsub(/\n/,"\\n",f)
          gsub(/\t/,"\\t",f)
          out=out (i==1?"":"\t") f
        }
        print out
      }
    '
  }

  while IFS= read -r line || [[ -n $line ]]; do
    line=${line%$'\r'}
    if (( in_record == 0 )); then
      buffer="$line"
      local qcount=$(grep -o '"' <<< "$buffer" | wc -l)
      if (( qcount % 2 == 0 )); then
        process "$buffer"
        any=1
        buffer=""
      else
        in_record=1
      fi
    else
      buffer+=$'\n'"$line"
      local qcount=$(grep -o '"' <<< "$buffer" | wc -l)
      if (( qcount % 2 == 0 )); then
        process "$buffer"
        any=1
        buffer=""
        in_record=0
      fi
    fi
  done < "$file"

  if (( in_record == 1 )); then
    process "$buffer"
    any=1