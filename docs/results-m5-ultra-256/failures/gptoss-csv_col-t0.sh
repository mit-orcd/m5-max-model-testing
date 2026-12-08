csv_col() {
  local col="$1"
  awk -v col="$col" '
  BEGIN{FPAT="([^,]+)|(\"[^\"]*\")"}
  NR==1{
    for(i=1;i<=NF;i++){
      gsub(/^"|"$/,"", $i)
      if($i==col){colnum=i}
    }
    if(!colnum){exit 1}
    next
  }
  {
    gsub(/^"|"$/,"", $colnum)
    print $colnum
  }
  '
}