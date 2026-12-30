import csv, re, sys, urllib.error, urllib.parse, urllib.request
from collections import deque

if len(sys.argv) < 2:
    print("Use: python check.py https://example.com [report.csv] [--crawl N]")
    sys.exit(1)

base = sys.argv[1]
out_csv = None
max_pages = 1

args = sys.argv[2:]
i = 0
while i < len(args):
    if args[i] == "--crawl" and i + 1 < len(args):
        max_pages = max(1, int(args[i + 1]))
        i += 2
    else:
        out_csv = args[i]
        i += 1

headers = {"User-Agent": "Mozilla/5.0 (compatible; LinkCheckCLI/1.1)"}
origin = urllib.parse.urlparse(base).netloc
queue = deque([base])
visited = set()
checked = {}
rows = []
broken = 0

while queue and len(visited) < max_pages:
    page = queue.popleft()
    if page in visited:
        continue
    visited.add(page)
    print(f"Page ({len(visited)}/{max_pages}): {page}")
    try:
        req = urllib.request.Request(page, headers=headers)
        html = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "ignore")
    except Exception:
        continue

    raw_links = re.findall(r'href=["\']([^"\'#]+)["\']', html, re.I)
    links = sorted({
        urllib.parse.urljoin(page, u)
        for u in raw_links
        if urllib.parse.urljoin(page, u).startswith(("http://", "https://"))
    })

    for url in links:
        if max_pages > 1 and urllib.parse.urlparse(url).netloc == origin and url not in visited:
            queue.append(url)
        if url not in checked:
            try:
                r = urllib.request.Request(url, method="HEAD", headers=headers)
                with urllib.request.urlopen(r, timeout=8) as resp:
                    status = resp.status
            except urllib.error.HTTPError as e:
                status = e.code
            except Exception:
                status = "ERR"
            checked[url] = status

        status = checked[url]
        state = "BROKEN" if (status == "ERR" or status >= 400) else "OK"
        if state == "BROKEN":
            broken += 1
        print(f"  [{state}] {status} -> {url}")
        rows.append((page, state, status, url))

if out_csv:
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source_page", "state", "status", "url"])
        w.writerows(rows)
    print(f"Saved CSV report: {out_csv}")

print(f"Done. Pages: {len(visited)}, Checks: {len(rows)}, Broken: {broken}")
