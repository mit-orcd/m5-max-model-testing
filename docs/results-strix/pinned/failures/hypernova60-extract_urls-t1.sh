extract_urls() {
    perl -nne '
        while (/\bhttps?:\/\/[^\s<>"'\`]+/g) {
            print $&;
        }
    '
}