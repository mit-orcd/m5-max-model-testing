json_get() {
    local key="$1"
    local obj
    # Use python to parse JSON from stdin and extract the value for top-level key
    read -r BOM_JSON < <(python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('$key', ''))" 2>/dev/null)
}