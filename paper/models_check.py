"""
Expansion step 0: confirm OpenRouter model IDs and prices before any run.

For each search term, lists the matching OpenRouter models with their price
per million tokens, and estimates the cost of this study per model
(about 200 replies of ~1,000 output tokens each).

Usage:
    python paper/models_check.py                 # default search terms
    python paper/models_check.py gemma llama     # your own terms
"""

import json
import os
import sys
import urllib.request

TERMS = ["gemma-4", "llama-3.1-8b", "llama-3.3-70b", "llama-4", "mistral-small", "mistral-medium",
         "deepseek-v4", "claude", "gemini", "gpt-5", "gpt-oss-120b"]
REPLIES, IN_TOK, OUT_TOK = 200, 300, 1000


def fetch():
    req = urllib.request.Request("https://openrouter.ai/api/v1/models",
                                 headers={"Authorization": "Bearer " + os.environ.get("OPENROUTER_API_KEY", "")})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["data"]


def matches(models, term):
    return sorted((m for m in models if term.lower() in m["id"].lower() and not m["id"].endswith(":free")),
                  key=lambda m: m["id"])


def cost(m):
    p = m.get("pricing", {})
    pi, po = float(p.get("prompt") or 0), float(p.get("completion") or 0)
    return REPLIES * (IN_TOK * pi + OUT_TOK * po), pi * 1e6, po * 1e6


def main():
    terms = sys.argv[1:] or TERMS
    models = fetch()
    for t in terms:
        print("\n== %s" % t)
        ms = matches(models, t)
        if not ms:
            print("   (none)")
        for m in ms[:8]:
            c, pi, po = cost(m)
            print("   %-48s $%6.2f in / $%6.2f out per 1M   ~$%.2f for this study" % (m["id"], pi, po, c))


if __name__ == "__main__":
    main()
