def dedupe_ids(ids):
    """Preserve ID strings (leading zeros), first-seen unique order."""
    seen = set()
    out = []
    for x in ids:
        s = str(x)
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


if __name__ == "__main__":
    inp = ["01", "1", "01", "02"]
    print(dedupe_ids(inp))
