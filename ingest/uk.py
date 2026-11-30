"""UK amendments from legislation.gov.uk (M2.md T22). Contains public sector information licensed under the Open
Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/); the text
fetched is Crown copyright, kept with its source URL.

Every response is cached in sources/uk/ (git-ignored), so a re-run makes no requests; new requests go at most one
a second, identified as the fair-use policy asks (https://legislation.github.io/data-documentation/fair-use.html).
A large one-off crawl should use the bulk datasets instead, as the policy says.
"""
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "sources" / "uk"
BASE = "https://www.legislation.gov.uk/"
AGENT = "law-research-client/0.1 (https://github.com/KurianJose7586/git-blame-the-constitution)"
_last = [0.0]
fetched = [0]


def get(path):
    """The text at legislation.gov.uk/path, or None for a 404; cached."""
    file = CACHE / path.strip("/").replace("?", "@")
    missing = file.with_name(file.name + ".404")
    if file.exists():
        return file.read_text(encoding="utf-8")
    if missing.exists():
        return None
    time.sleep(max(0.0, _last[0] + 1.0 - time.monotonic()))
    _last[0] = time.monotonic()
    fetched[0] += 1
    request = urllib.request.Request(BASE + path.strip("/"), headers={"User-Agent": AGENT})
    file.parent.mkdir(parents=True, exist_ok=True)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            text = response.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        missing.write_text("", encoding="utf-8")
        return None
    file.write_text(text, encoding="utf-8", newline="\n")
    return text


if __name__ == "__main__":
    for p in sys.argv[1:]:
        t = get(p)
        print(p, "404" if t is None else f"{len(t):,} characters")
    print(f"{fetched[0]} requests")
