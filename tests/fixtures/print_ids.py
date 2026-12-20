"""Stand-in for a local list command: prints the ids in the LIST_IDS environment variable."""
import json
import os
import sys

if os.environ.get("LIST_FAIL"):
    print("the library server is down", file=sys.stderr)
    sys.exit(3)
ids = [int(i) for i in os.environ["LIST_IDS"].split(",")]
print(json.dumps({"bggIds": ids}))
