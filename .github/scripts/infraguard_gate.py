"""InfraGuard AI CI gate (D-045).

Sends the pull request's compose file to InfraGuard, then polls until a human decides in LINE.
Exit 0 only when THIS commit is APPROVED. Uses only the Python standard library.
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request

POLL_SECONDS = 10
TIMEOUT_SECONDS = int(os.environ.get("GATE_TIMEOUT_MINUTES", "40")) * 60


def fail(message: str) -> None:
    print(f"::error::{message}")
    sys.exit(1)


def call(method: str, path: str, body: dict | None = None) -> dict:
    url = os.environ["INFRAGUARD_URL"].rstrip("/") + path
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url, data=data, method=method)
    request.add_header("Authorization", f"Bearer {os.environ['INFRAGUARD_TOKEN']}")
    request.add_header("Content-Type", "application/json")
    request.add_header("User-Agent", "infraguard-gate")
    for attempt in range(5):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as error:
            detail = error.read().decode(errors="replace")[:300]
            if error.code >= 500 and attempt < 4:
                time.sleep(5 * (attempt + 1))
                continue
            fail(f"InfraGuard ตอบ {error.code}: {detail}")
        except (urllib.error.URLError, TimeoutError) as error:
            if attempt < 4:
                time.sleep(5 * (attempt + 1))
                continue
            fail(f"เชื่อมต่อ InfraGuard ไม่ได้: {error}")
    fail("เชื่อมต่อ InfraGuard ไม่ได้")
    return {}


def summary(text: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(text + "\n")


def main() -> None:
    for key in ("INFRAGUARD_URL", "INFRAGUARD_TOKEN"):
        if not os.environ.get(key):
            fail(f"ยังไม่ได้ตั้งค่า {key} (Settings → Secrets and variables → Actions)")

    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as handle:
        event = json.load(handle)
    pr = event["pull_request"]
    compose_path = os.environ.get("COMPOSE_PATH", "docker-compose.yml")
    with open(compose_path, encoding="utf-8") as handle:
        compose = handle.read()
    rollback = ""
    if os.path.exists("ROLLBACK.md"):
        with open("ROLLBACK.md", encoding="utf-8") as handle:
            rollback = handle.read().strip()[:2000]

    body = (pr.get("body") or "").strip()
    result = call(
        "POST",
        "/api/ci/changes",
        {
            "repo": event["repository"]["full_name"],
            "prNumber": pr["number"],
            "commitSha": pr["head"]["sha"],
            "composePath": compose_path,
            "title": f"PR #{pr['number']}: {pr['title']}"[:200],
            "reason": (body or f"Pull request #{pr['number']} โดย {pr['user']['login']}")[:2000],
            "environment": os.environ.get("INFRAGUARD_ENVIRONMENT", "staging"),
            "rollbackPlan": rollback,
            "composeYaml": compose,
        },
    )
    change_id = result["changeId"]
    sha = pr["head"]["sha"]
    print(f"InfraGuard {change_id} · Rev {result['revision']} · commit {sha[:7]}")
    print(f"ดูรายละเอียดและตัดสินใน LINE: {result['reviewUrl']}")
    summary(f"### InfraGuard AI · {change_id}\n\n[เปิดหน้ารีวิว]({result['reviewUrl']})\n")

    deadline = time.time() + TIMEOUT_SECONDS
    last = ""
    while True:
        status = call("GET", f"/api/ci/changes/{change_id}?sha={sha}")
        line = f"{status['status']} — {status['message']}"
        if line != last:
            print(line)
            last = line
        gate = status["gate"]
        if gate == "pass":
            summary(f"✅ **อนุมัติแล้ว** — {status['message']}")
            return
        if gate in ("fail", "superseded"):
            summary(f"❌ **{status['status']}** — {status['message']}")
            fail(status["message"])
        if time.time() > deadline:
            summary("⏳ ยังไม่มีการตัดสิน — กด Re-run job หลังอนุมัติใน LINE")
            fail("หมดเวลารอการตัดสิน — กด Re-run job หลังอนุมัติใน LINE")
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
