csv_to_tsv() {
    local src="${1:-/dev/stdin}"
    awk '
    BEGIN{
        OFS="\t"
        inquote=0
        field=""
        fc=0
    }
    {
        # Process the whole input as a single record
        line=$0
        n=length(line)
        for(i=1;i<=n;i++){
            c=substr(line,i,1)
            if(inquote){
                if(c=="\""){
                    nxt=substr(line,i+1,1)
                    if(nxt=="\""){
                        field=field"\""
                        i++                     # skip escaped quote
                    } else {
                        inquote=0              # end of quoted field
                    }
                } else if(c=="\r"){
                    # ignore CR
                } else if(c=="\n"){
                    field=field"\\n"          # literal \n inside quoted field
                } else if(c=="\t"){
                    field=field"\\t"          # literal \t inside quoted field
                } else {
                    field=field c
                }
            } else {
                if(c==","){
                    fields[fc++]=field
                    field=""
                } else if(c=="\""){
                    inquote=1
                } else if(c=="\r"){
                    # ignore CR
                } else if(c=="\n"){
                    fields[fc++]=field
                    # output the record
                    for(j=0;j<fc;j++){
                        printf "%s", fields[j]
                        if(j<fc-1) printf OFS
                    }
                    printf "\n"
                    # reset for next record
                    delete fields
                    fc=0
                    field=""
                } else if(c=="\t"){
                    field=field"\\t"
                } else {
                    field=field c
                }
            }
        }
    }
    END{
        # handle possible final record without trailing newline
        if(inquote){
            # malformed CSV – treat remaining as a field
            fields[fc++]=field
        } else if(field!="" || fc>0){
            fields[fc++]=field
        }
        if(fc>0){
            for(j=0;j<fc;j++){
                printf "%s", fields[j]
                if(j<fc-1) printf OFS
            }
            printf "\n"
        }
    }' "$src"
}