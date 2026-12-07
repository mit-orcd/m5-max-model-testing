find_dupes() {
    local search_dir="$1"
    find "$search_dir" -type f -exec md5 -r {} + | \
    awk '{
        hash = $1;
        $1 = "";
        sub(/^ /, "", $0);
        paths[hash] = paths[hash] (paths[hash] ? " " : "") $0;
        count[hash]++;
    }
    END {
        for (h in paths) {
            if (count[h] > 1) {
                split(paths[h], p, " ");
                asort(p);
                out = "";
                for (i=1; i<=length(p); i++) out = out (i==1 ? "" : " ") p[i];
                print out;
            }
        }
    }' | sort
}