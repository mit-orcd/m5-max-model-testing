csv_to_tsv() {
    local file="$1"
    local state=0
    local field=""
    local line=""
    local c
    local next

    while IFS= read -r -n1 c || [[ -n "$c" ]]; do
        case $state in
            0)
                case "$c" in
                    '"') state=1 ;;
                    ',') line+=$'\t'; state=0 ;;
                    $'\r') ;;
                    $'\n') printf '%s\n' "$line"; line=""; state=0 ;;
                    *) line+="$c"; state=0 ;;
                esac
                ;;
            1)
                case "$c" in
                    '"')
                        IFS= read -r -n1 next || next=""
                        if [[ "$next" == '"' ]]; then
                            line+='"'
                        else
                            state=2
                            [[ -n "$next" ]] && {
                                case "$next" in
                                    ',') line+=$'\t'; state=0 ;;
                                    $'\r') state=3 ;;
                                    $'\n') printf '%s\n' "$line"; line=""; state=0 ;;
                                    *) line+="$next"; state=0 ;;
                                esac
                            }
                        fi
                        ;;
                    $'\n') line+=$'\\n'; state=1 ;;
                    $'\r') state=4 ;;
                    *) line+="$c"; state=1 ;;
                esac
                ;;
            2)
                case "$c" in
                    ',') line+=$'\t'; state=0 ;;
                    $'\r') state=3 ;;
                    $'\n') printf '%s\n' "$line"; line=""; state=0 ;;
                    *) line+="$c"; state=0 ;;
                esac
                ;;
            3)
                case "$c" in
                    $'\n') printf '%s\n' "$line"; line=""; state=0 ;;
                    *) printf '%s\n' "$line"; line=""; state=0; {
                        case "$c" in
                            ',') line+=$'\t'; state=0 ;;
                            '"') state=1 ;;
                            $'\r') ;;
                            $'\n') printf '%s\n' "$line"; line=""; state=0 ;;
                            *) line+="$c"; state=0 ;;
                        esac
                    } ;;
                esac
                ;;
            4)
                case "$c" in
                    '"') state=1 ;;
                    $'\n') state=4 ;;
                    *) line+=$'\\t'; state=0; {
                        case "$c" in
                            ',') line+=$'\t'; state=0 ;;
                            '"') state=1 ;;
                            $'\r') ;;
                            $'\n') printf '%s\n' "$line"; line=""; state=0 ;;
                            *) line+="$c"; state=0 ;;
                        esac
                    } ;;
                esac
                ;;
        esac
    done < "$file"

    if [[ -n "$line" || $state -eq 1 || $state -eq 4 ]]; then
        printf '%s\n' "$line"
    elif [[ $state -eq 0 && -z "$line" ]]; then
        :
    fi
}