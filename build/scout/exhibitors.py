import difflib
import re

from .text import normalize_company


def load_exhibitors(convention_dir, exhibitor_files):
    """Return {exhibitor name: location text}. Each file names a line pattern or a separator."""
    exhibitors = {}
    for spec in exhibitor_files:
        for line in (convention_dir / spec["file"]).read_text().splitlines():
            if "pattern" in spec:
                match = re.match(spec["pattern"], line.strip())
                if match:
                    exhibitors[match.group(1)] = match.group(2)
            elif spec["separator"] in line:
                name, where = line.split(spec["separator"], 1)
                exhibitors[name.strip()] = where.strip()
    return exhibitors


def find_exhibitor(names, exhibitors):
    index = {normalize_company(n): n for n in exhibitors}
    for name in names:
        key = normalize_company(name)
        if not key:
            continue
        if key in index:
            return index[key]
        close = difflib.get_close_matches(key, index.keys(), 1, 0.85)
        if close:
            return index[close[0]]
        prefixed = [k for k in index if len(key) >= 4 and (k.startswith(key) or key.startswith(k)) and len(k) >= 4]
        if len(prefixed) == 1:
            return index[prefixed[0]]
    return None
