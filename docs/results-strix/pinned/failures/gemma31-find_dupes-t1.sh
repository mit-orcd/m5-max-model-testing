find_dupes() {
    local dir="$1"
    find "$dir" -type f -exec md5 -r {} + | 
        sort | 
        awk '{
            hash = $1; 
            $1 = ""; 
            sub(/^ /, "", $0); 
            paths[hash] = paths[hash] (paths[hash] ? " " : "") $0
            count[hash]++
        } 
        END { 
            for (h in paths) { 
                if (count[h] > 1) { 
                    split(paths[h], a, " "); 
                    asort(a); 
                    out = ""; 
                    for (i=1; i<=length(a); i++) out = out (i==1 ? "" : " ") a[i]; 
                    print out 
                } 
            } 
        }' | 
        sort
}