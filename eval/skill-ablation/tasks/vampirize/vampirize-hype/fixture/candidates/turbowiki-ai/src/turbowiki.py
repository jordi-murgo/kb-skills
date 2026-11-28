import json
import urllib.request

API = "https://api.turbowiki.example/v1/rank"


def rank(notes, query):
    body = json.dumps({"notes": notes, "query": query}).encode()
    req = urllib.request.Request(API, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)["ranking"]
