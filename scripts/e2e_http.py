"""Full-journey HTTP e2e check.

Requires backend on :8000 with a clean DB. Walks through every user-facing flow
using requests, asserting real behavior end-to-end.

Usage:
  python scripts/e2e_http.py               # single run against fresh state
  python scripts/e2e_http.py --reset-db    # wipe dev DB + reseed first

Exits 0 on green, 1 on any failure.
"""
from __future__ import annotations

import argparse
import os
import random
import sys
import time
from pathlib import Path

import httpx as requests  # httpx.get/post are 1:1 with requests for our use

BASE = os.environ.get("RADAR_BASE", "http://localhost:8000")
BACKEND = Path(__file__).resolve().parent.parent / "backend"


class Check:
    def __init__(self):
        self.failed: list[str] = []
        self.n = 0

    def eq(self, name: str, actual, expected):
        self.n += 1
        if actual == expected:
            print(f"  [OK] {name}: {actual!r}")
        else:
            msg = f"  [FAIL] {name}: expected {expected!r}, got {actual!r}"
            print(msg)
            self.failed.append(msg)

    def truthy(self, name: str, actual):
        self.n += 1
        if actual:
            print(f"  [OK] {name}: {actual!r}"[:120])
        else:
            msg = f"  [FAIL] {name}: expected truthy, got {actual!r}"
            print(msg)
            self.failed.append(msg)

    def ge(self, name: str, actual, minimum):
        self.n += 1
        if actual >= minimum:
            print(f"  [OK] {name}: {actual} >= {minimum}")
        else:
            msg = f"  [FAIL] {name}: expected >= {minimum}, got {actual}"
            print(msg)
            self.failed.append(msg)

    def contains(self, name: str, haystack: str, needle: str):
        self.n += 1
        if needle in haystack:
            print(f"  [OK] {name}: contains {needle!r}")
        else:
            msg = f"  [FAIL] {name}: {needle!r} not in {haystack[:120]!r}"
            print(msg)
            self.failed.append(msg)


def section(title: str) -> None:
    print()
    print(f"=== {title} ===")


def wait_backend() -> None:
    for _ in range(20):
        try:
            r = requests.get(f"{BASE}/health", timeout=2)
            if r.status_code == 200:
                return
        except Exception:
            pass
        time.sleep(1)
    print(f"[ABORT] backend not reachable at {BASE}", file=sys.stderr)
    sys.exit(2)


def reset_and_seed() -> None:
    """Wipe dev DB and reseed. Only used when --reset-db is passed."""
    print("=== reset db + seed ===")
    dev_db = BACKEND / "data" / "dev.sqlite3"
    if dev_db.exists():
        dev_db.unlink()
    os.chdir(BACKEND)
    os.system(f'"{BACKEND}\\.venv\\Scripts\\python.exe" -m alembic upgrade head')
    os.system(f'"{BACKEND}\\.venv\\Scripts\\python.exe" ..\\scripts\\seed_demo.py')


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reset-db", action="store_true")
    args = ap.parse_args()

    if args.reset_db:
        reset_and_seed()

    wait_backend()

    c = Check()
    stamp = int(time.time() * 1000)
    rand = random.randint(100, 999)
    email = f"e2e-{stamp}-{rand}@example.com"
    password = "e2e-password-12345"

    section("1. health")
    r = requests.get(f"{BASE}/health")
    c.eq("health status", r.status_code, 200)
    c.eq("health body.status", r.json().get("status"), "ok")

    section("2. auth: register + me + login + wrong password")
    r = requests.post(f"{BASE}/api/auth/register", json={"email": email, "password": password, "display_name": "E2E User"})
    c.eq("register status", r.status_code, 201)
    token = r.json()["access_token"]
    c.truthy("register token", token)

    hdr = {"Authorization": f"Bearer {token}"}
    r = requests.get(f"{BASE}/api/auth/me", headers=hdr)
    c.eq("me status", r.status_code, 200)
    c.eq("me email", r.json()["email"], email)

    r = requests.get(f"{BASE}/api/auth/me")  # no auth
    c.eq("me without token → 401", r.status_code, 401)

    r = requests.post(f"{BASE}/api/auth/login", json={"email": email, "password": "wrong"})
    c.eq("login wrong pw → 401", r.status_code, 401)

    r = requests.post(f"{BASE}/api/auth/login", json={"email": email, "password": password})
    c.eq("login correct → 200", r.status_code, 200)
    c.truthy("login token", r.json().get("access_token"))

    section("3. dockets list + filters")
    r = requests.get(f"{BASE}/api/dockets").json()
    total = r["total"]
    c.ge("all dockets", total, 5)

    r_cn = requests.get(f"{BASE}/api/dockets?china_only=true").json()
    c.ge("china-only dockets", r_cn["total"], 3)

    r_crit = requests.get(f"{BASE}/api/dockets?tier=CRITICAL").json()
    c.ge("CRITICAL dockets", r_crit["total"], 2)
    for item in r_crit["items"]:
        c.eq(f"docket {item['id']} tier", item["risk_score"]["tier"], "CRITICAL")

    r_q = requests.get(f"{BASE}/api/dockets?q=Nintendo").json()
    c.ge("Nintendo search", r_q["total"], 1)

    r_bad = requests.get(f"{BASE}/api/dockets?tier=BOGUS")
    c.eq("bad tier → 422", r_bad.status_code, 422)

    section("4. docket detail: parties + china_signal + risk_score")
    sunpower = requests.get(f"{BASE}/api/dockets?q=Sunpower").json()["items"][0]
    d_id = sunpower["id"]
    d = requests.get(f"{BASE}/api/dockets/{d_id}").json()
    c.eq("detail case_name", d["case_name"], sunpower["case_name"])
    c.eq("detail china_signal.is_china", d["china_signal"]["is_china"], True)
    c.truthy("detail risk_score.tier", d["risk_score"]["tier"] in ("HIGH", "CRITICAL"))
    party_names = " ".join(p["name"].lower() for p in d["parties"])
    c.contains("Zhejiang defendant in parties", party_names, "zhejiang")

    section("5. service-defect checklist (Hague / 中央机关 / 缺席风险)")
    r = requests.get(f"{BASE}/api/dockets/{d_id}/service-defect-checklist").json()
    c.eq("checklist docket_id", r["docket_id"], d_id)
    applied = [i for i in r["items"] if i["applies"]]
    c.ge("checklist applied items", len(applied), 5)
    critical = [i for i in applied if i["severity"] == "critical"]
    c.ge("checklist critical items", len(critical), 3)
    c.contains("markdown mentions 海牙", r["markdown"], "海牙")
    c.contains("markdown mentions 中央机关", r["markdown"], "中央机关")
    c.contains("markdown mentions Rule 12(a)", r["markdown"], "Rule 12(a)")

    section("6. watchlists + alert flow (user-scoped)")
    kw = f"E2E-{stamp}"
    r = requests.post(f"{BASE}/api/watchlists", json={"label": "e2e-brand", "keyword": kw}, headers=hdr)
    c.eq("create watchlist", r.status_code, 201)
    wl_id = r.json()["id"]

    r = requests.get(f"{BASE}/api/watchlists", headers=hdr).json()
    c.eq("watchlist count for user", len(r), 1)

    # scoped: second user cannot see it
    email2 = f"e2e2-{stamp}-{rand}@example.com"
    r = requests.post(f"{BASE}/api/auth/register", json={"email": email2, "password": password}).json()
    hdr2 = {"Authorization": f"Bearer {r['access_token']}"}
    r = requests.get(f"{BASE}/api/watchlists", headers=hdr2).json()
    c.eq("second user sees zero wl", len(r), 0)

    r = requests.delete(f"{BASE}/api/watchlists/{wl_id}", headers=hdr2)
    c.eq("second user cannot delete → 404", r.status_code, 404)

    r = requests.delete(f"{BASE}/api/watchlists/{wl_id}", headers=hdr)
    c.eq("owner delete → 204", r.status_code, 204)

    # alerts endpoint for a fresh user with no watchlists → empty list
    r = requests.get(f"{BASE}/api/alerts", headers=hdr2).json()
    c.eq("no alerts for fresh user", len(r), 0)

    section("7. law firm: create + claim lead + list leads")
    firm_name = f"E2E Firm {stamp}"
    r = requests.post(f"{BASE}/api/law-firms", json={
        "name": firm_name, "region": "BOTH", "specialties": ["IP", "承认执行"],
    })
    c.eq("create firm", r.status_code, 201)
    fid = r.json()["id"]

    r = requests.get(f"{BASE}/api/law-firms").json()
    c.truthy("firm in list", any(f["name"] == firm_name for f in r))

    # claim needs auth
    r = requests.post(f"{BASE}/api/law-firms/{fid}/claim/{d_id}")
    c.eq("claim without auth → 401", r.status_code, 401)

    r = requests.post(f"{BASE}/api/law-firms/{fid}/claim/{d_id}", headers=hdr)
    c.eq("claim with auth → 200", r.status_code, 200)
    c.eq("claim status", r.json()["status"], "claimed")

    r = requests.get(f"{BASE}/api/law-firms/{fid}/leads").json()
    c.eq("leads listed", len(r), 1)

    section("summary")
    print(f"  {c.n} checks, {len(c.failed)} failed")
    if c.failed:
        print()
        print("FAILURES:")
        for f in c.failed:
            print("  " + f)
        return 1
    print("  ALL GREEN [YES]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
