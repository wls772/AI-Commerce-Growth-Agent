import urllib.request, json

BASE = "http://127.0.0.1:8001"

# Get overview data
r = urllib.request.urlopen(f"{BASE}/api/dashboard/overview", timeout=5)
data = json.loads(r.read())
print("Overview response:")
print(json.dumps(data, indent=2, ensure_ascii=False)[:1000])