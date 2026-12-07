extract_urls() {
    perl -nne '
        while (my $url = /https?:\/\/[^\s\'"<>]+/g) {
            print "$url\n";
        }
    '
}