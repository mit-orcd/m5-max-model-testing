csv_to_tsv() {
    local file="$1"
    awk '
    BEGIN{RS=""; FS=""}
    {
        text=$1
        gsub("\r","",text)
        out=""
        field=""
        record=""
        in_quotes=0
        for(i=1;i<=length(text);i++){
            c=substr(text,i,1)
            if(in_quotes){
                if(c=="\""){
                    nextc=substr(text,i+1,1)
                    if(nextc=="\""){
                        field=field "\""
                        i++
                    } else {
                        in_quotes=0
                    }
                    next
                } else if(c=="\n"){
                    field=field "\\n"
                } else if(c=="\t"){
                    field=field "\\t"
                } else {
                    field=field c
                }
            } else {
                if(c==","){
                    record=record field "\t"
                    field=""
                } else if(c=="\""){
                    in_quotes=1
                } else if(c=="\n"){
                    record=record field "\t"
                    record=substr(record,1,length(record)-1)
                    out=out record "\n"
                    record=""
                    field=""
                } else if(c=="\t"){
                    field=field "\\t"
                } else {
                    field=field c
                }
            }
        }
        if(field!="" || record!~""){
            record=record field "\t"
            record=substr(record,1,length(record)-1)
            out=out record "\n"
        }
        print out
    }
    ' "$file"
}