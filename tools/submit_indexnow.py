#!/usr/bin/env python3
"""Submit all CookTimes sitemap URLs to IndexNow. Run ONLY after the
site is live and the key file is reachable at the site root."""
import re, urllib.request, json
BASE = "https://cooking-times-alh.pages.dev"
KEY = "ec0da486dc3f38c3bbbd5df29daf3170"
req0 = urllib.request.Request(BASE + "/sitemap.xml", headers={"User-Agent": "CookTimes-IndexNow/1.0"})
sm = urllib.request.urlopen(req0, timeout=30).read().decode()
urls = re.findall(r"<loc>(.*?)</loc>", sm)
payload = {"host": "cooking-times-alh.pages.dev", "key": KEY,
           "keyLocation": f"{BASE}/{KEY}.txt", "urlList": urls}
req = urllib.request.Request("https://api.indexnow.org/indexnow",
                             data=json.dumps(payload).encode(),
                             headers={"Content-Type": "application/json", "User-Agent": "CookTimes-IndexNow/1.0"})
with urllib.request.urlopen(req, timeout=30) as r:
    print("IndexNow:", r.status, f"({len(urls)} URLs)")
