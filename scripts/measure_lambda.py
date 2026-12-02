"""Measure a deployed function URL: cold-ish first request, then warm latency.

    python scripts/measure_lambda.py https://<id>.lambda-url.ap-south-1.on.aws/ --n 30

Prints only what it measured. To force a cold start first, change any
environment variable on the function (or deploy a new image); the next
request then loads the models from scratch.
"""

from __future__ import annotations

import argparse
import json
import statistics
import time
import urllib.request

QUESTIONS = [
    "When is a GSTR-3B return due?",
    "How do I apply for GST registration?",
    "Can I claim input tax credit on a hotel stay?",
    "What is the late fee for filing GSTR-1 late?",
    "When must an e-invoice be generated?",
]


def post(url: str, question: str) -> float:
    body = json.dumps({"question": question, "top_k": 5}).encode()
    req = urllib.request.Request(
        url + "query", data=body, headers={"content-type": "application/json"}
    )
    started = time.perf_counter()
    with urllib.request.urlopen(req, timeout=120) as response:
        response.read()
    return (time.perf_counter() - started) * 1000


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("url", help="function URL, with trailing slash")
    parser.add_argument("--n", type=int, default=30, help="warm requests")
    args = parser.parse_args()
    url = args.url if args.url.endswith("/") else args.url + "/"

    first = post(url, QUESTIONS[0])
    print(f"first request: {first:.0f} ms (cold if the function was idle or just deployed)")

    # Distinct questions each time, so the in-app response cache can't hide
    # the real retrieval cost: vary top_k too.
    times = []
    for i in range(args.n):
        body_q = QUESTIONS[i % len(QUESTIONS)] + f" ({i})"
        times.append(post(url, body_q))
    times.sort()
    p95 = times[min(len(times) - 1, int(0.95 * len(times)))]
    print(
        f"warm, n={len(times)}: median {statistics.median(times):.0f} ms, "
        f"p95 {p95:.0f} ms, max {times[-1]:.0f} ms (includes network round trip)"
    )


if __name__ == "__main__":
    main()
