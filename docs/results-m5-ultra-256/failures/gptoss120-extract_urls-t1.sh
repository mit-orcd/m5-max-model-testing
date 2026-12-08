extract_urls() {
    perl -nE 'while (/(https?:\/\/[^\s"'"'"'<>()]+)/g) { say $1 }'
}