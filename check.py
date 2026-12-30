import csv, re, sys, urllib.error, urllib.parse, urllib.request

if len(sys.argv) < 2:
    print("Use: python check.py https://example.com [report.csv]")
    sys.exit(1)

base = sys.argv[1]
out_csv = sys.argv[2] if len(sys.argv) >= 3 else None
headers = {"User-Agent": "Mozilla/5.0 (compatible; LinkCheckCLI/1.0)"}

req = urllib.request.Request(base, headers=headers)
html = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "ignore")

raw_links = re.findall(r'href=["\']([^"\'#]+)["\']', html, re.I)
links = sorted({
    urllib.parse.urljoin(base, u)
    for u in raw_links
    if urllib.parse.urljoin(base, u).startswith(("http://", "https://"))
})

print(f"Scanning {len(links)} links on {base}...")
rows = []
broken = 0

for url in links:
    try:
        r = urllib.request.Request(url, method="HEAD", headers=headers)
        with urllib.request.urlopen(r, timeout=8) as resp:
            status = resp.status
    except urllib.error.HTTPError as e:
        if e.code == 405:
            try:
                r = urllib.request.Request(url, method="GET", headers=headers)
                with urllib.request.urlopen(r, timeout=8) as resp:
                    status = resp.status
            except urllib.error.HTTPError as e2:
                status = e2.code
            except Exception:
                status = "ERR"
        else:
            status = e.code
    except Exception:
        status = "ERR"

    state = "BROKEN" if (status == "ERR" or status >= 400) else "OK"
    if state == "BROKEN":
        broken += 1
    print(f"[{state}] {status} -> {url}")
    rows.append((state, status, url))

if out_csv:
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["state", "status", "url"])
        w.writerows(rows)
    print(f"Saved CSV report: {out_csv}")

print(f"Done. Total: {len(links)}, Broken: {broken}")
