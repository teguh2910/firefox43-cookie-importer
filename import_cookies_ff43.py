#!/usr/bin/env python3
"""Import Netscape cookies.txt into a Firefox (including 43.0.1) cookies.sqlite."""

import glob
import os
import shutil
import sqlite3
import sys
import time


def parse_netscape_cookies(path):
    cookies = []
    with open(path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line:
                continue
            http_only = False
            if line.startswith("#HttpOnly_"):
                http_only = True
                line = line[len("#HttpOnly_"):]
            elif line.startswith("#"):
                continue

            parts = line.split("\t")
            if len(parts) < 7:
                continue

            domain, _flag, cookie_path, secure_str, expiry_str, name, value = parts[:7]
            cookies.append({
                "host": domain,
                "path": cookie_path,
                "isSecure": 1 if secure_str.upper() == "TRUE" else 0,
                "isHttpOnly": 1 if http_only else 0,
                "expiry": int(expiry_str) if expiry_str.isdigit() else 0,
                "name": name,
                "value": value,
            })
    return cookies


def get_base_domain(host):
    clean = host.lstrip(".").lower()
    parts = clean.split(".")
    if len(parts) >= 2:
        if len(parts) >= 3 and parts[-1] == "id" and parts[-2] in {"co", "or", "ac", "go", "web", "sch", "mil", "net"}:
            return ".".join(parts[-3:])
        return ".".join(parts[-2:])
    return clean


def find_cookies_sqlite():
    candidates = []
    if sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support/Firefox/Profiles")
        candidates.extend(sorted(glob.glob(os.path.join(base, "*", "cookies.sqlite"))))
    elif sys.platform.startswith("win"):
        appdata = os.environ.get("APPDATA", "")
        if appdata:
            base = os.path.join(appdata, "Mozilla", "Firefox", "Profiles")
            candidates.extend(sorted(glob.glob(os.path.join(base, "*", "cookies.sqlite"))))
    else:
        base = os.path.expanduser("~/.mozilla/firefox")
        candidates.extend(sorted(glob.glob(os.path.join(base, "*", "cookies.sqlite"))))
    return candidates


def import_cookies(db_path, cookies):
    backup_path = db_path + ".bak"
    shutil.copy2(db_path, backup_path)
    print(f"Backup created: {backup_path}")

    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(moz_cookies)")
        cols_info = cur.fetchall()
        if not cols_info:
            raise RuntimeError("Table moz_cookies not found in cookies.sqlite")

        col_names = [row[1] for row in cols_info]
        now_usec = int(time.time() * 1_000_000)

        for idx, c in enumerate(cookies):
            cur.execute(
                "DELETE FROM moz_cookies WHERE name = ? AND host = ? AND path = ?",
                (c["name"], c["host"], c["path"]),
            )

            row_data = {
                "baseDomain": get_base_domain(c["host"]),
                "originAttributes": "",
                "appId": 0,
                "inBrowserElement": 0,
                "name": c["name"],
                "value": c["value"],
                "host": c["host"],
                "path": c["path"],
                "expiry": c["expiry"],
                "lastAccessed": now_usec + idx,
                "creationTime": now_usec + idx,
                "isSecure": c["isSecure"],
                "isHttpOnly": c["isHttpOnly"],
                "inBrowser": 0,
                "sameSite": 0,
                "rawSameSite": 0,
                "schemeMap": 2 if c["isSecure"] else 1,
            }

            insert_cols = [col for col in col_names if col != "id" and col in row_data]
            placeholders = ", ".join(["?"] * len(insert_cols))
            sql = f"INSERT INTO moz_cookies ({', '.join(insert_cols)}) VALUES ({placeholders})"
            values = [row_data[col] for col in insert_cols]
            cur.execute(sql, values)

        conn.commit()
        print(f"Successfully imported {len(cookies)} cookies into {db_path}")
    finally:
        conn.close()


def main():
    if len(sys.argv) < 2:
        print(f"Usage: python3 {sys.argv[0]} <cookies.txt> [profile_folder_or_cookies.sqlite]")
        sys.exit(1)

    cookie_file = os.path.expanduser(sys.argv[1])
    if not os.path.exists(cookie_file):
        print(f"Cookie file not found: {cookie_file}")
        sys.exit(1)

    db_path = None
    if len(sys.argv) >= 3:
        arg2 = os.path.expanduser(sys.argv[2])
        db_path = os.path.join(arg2, "cookies.sqlite") if os.path.isdir(arg2) else arg2
    else:
        candidates = find_cookies_sqlite()
        if not candidates:
            print("Could not auto-detect cookies.sqlite. Please pass the profile folder or cookies.sqlite path as the 2nd argument.")
            sys.exit(1)
        if len(candidates) == 1:
            db_path = candidates[0]
        else:
            print("Multiple Firefox profiles found:")
            for i, p in enumerate(candidates, 1):
                print(f"  {i}. {p}")
            choice = input("Select profile number: ").strip()
            db_path = candidates[int(choice) - 1]

    if not os.path.exists(db_path):
        print(f"cookies.sqlite not found: {db_path}")
        sys.exit(1)

    cookies = parse_netscape_cookies(cookie_file)
    if not cookies:
        print("No valid cookies found in file.")
        sys.exit(1)

    import_cookies(db_path, cookies)


if __name__ == "__main__":
    main()
