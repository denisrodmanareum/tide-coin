"""Snapshot Tidecoin explorer data into data.json (explorer has no CORS, so the page reads this file)."""
import json, re, time, urllib.request

B = "https://explorer.tidecoin.org"


def get(path):
    req = urllib.request.Request(B + path, headers={"User-Agent": "tide-coin-page"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()


def richlist(html):
    rows = re.findall(r'<td[^>]*>\s*(\d+)</td><td>\s*<a href="/address/(\w+)">.*?</a></td>'
                      r'<td[^>]*>([\d,]+)\.<span class="decimal">(\d+)</span></td><td[^>]*>\s*([\d.]+)</td>', html)
    return [{"rank": int(r), "address": a, "balance": float(i.replace(",", "") + "." + d), "percent": float(p)}
            for r, a, i, d, p in rows]


if __name__ == "__main__":
    s = json.loads(get("/ext/summary"))["data"][0]
    rich = richlist(get("/richlist"))
    assert rich and rich[0]["rank"] == 1, "richlist markup changed"
    out = {
        "updated": int(time.time()),
        "blockcount": s["blockcount"], "supply": s["supply"], "difficulty": float(s["difficulty"]),
        "hashrate_khs": float(s["hashrate"]), "connections": s["connections"],
        "distribution": json.loads(get("/ext/getdistribution")),
        "richlist": rich[:25],
    }
    with open("data.json", "w") as f:
        json.dump(out, f)
    print(f"block {out['blockcount']}, {len(rich)} rich rows")
