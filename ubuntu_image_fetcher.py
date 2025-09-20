#!/usr/bin/env python3
"""
Ubuntu Image Fetcher
Student: Abigail Orevaoghene Asieba (example)
Assignment: Ubuntu-Inspired Image Fetcher
Date: 2025-09-20

Features:
- Prompt for one or multiple image URLs
- Creates "Fetched_Images" dir if needed (os.makedirs exist_ok=True)
- Uses requests to fetch images (streaming)
- Checks HTTP errors and basic headers (Content-Type, Content-Length)
- Prevents duplicates using SHA-256 hashes stored in .image_hashes.json
- Saves images in binary mode and avoids filename collisions
- Handles errors gracefully and prints friendly messages
"""

import os
import re
import json
import hashlib
import shutil
import tempfile
from urllib.parse import urlparse
from datetime import datetime

import requests

# --- Config ---
FETCH_DIR = "Fetched_Images"
DB_FILE = os.path.join(FETCH_DIR, ".image_hashes.json")
MAX_SIZE = 10 * 1024 * 1024   # 10 MB limit by default (change if you want)
USER_AGENT = "UbuntuImageFetcher/1.0 (+https://github.com/yourname/Ubuntu_Requests)"
# ---------------


def safe_filename(name: str) -> str:
    """Make a filename safe (replace dangerous characters)."""
    name = name.strip()
    # keep letters, numbers, dot, underscore, dash
    name = re.sub(r'[^A-Za-z0-9._-]', '_', name)
    return name[:255]


def get_filename_from_cd(cd_header: str):
    """Try to parse filename from Content-Disposition header."""
    if not cd_header:
        return None
    # RFC 5987 style: filename*=utf-8''...
    m = re.search(r"filename\*\s*=\s*[^']*'[^']*'(?P<fn>.+)", cd_header)
    if m:
        return m.group("fn")
    # simple filename="..."
    m2 = re.search(r'filename\s*=\s*"?(?P<fn>[^";]+)"?', cd_header)
    if m2:
        return m2.group("fn")
    return None


def load_db():
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_db(db):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2)


def ensure_dir():
    os.makedirs(FETCH_DIR, exist_ok=True)


def choose_filename(url, headers):
    """Choose best filename from Content-Disposition, URL path, or timestamp + ext."""
    cd = headers.get("Content-Disposition")
    fname = get_filename_from_cd(cd)
    if not fname:
        parsed = urlparse(url)
        fname = os.path.basename(parsed.path or "")
    if not fname:
        # fallback: timestamp + extension from content-type if available
        ct = headers.get("Content-Type", "")
        ext = ""
        if "/" in ct:
            ext = "." + ct.split("/")[-1].split(";")[0].strip()
        fname = f"downloaded_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{ext}"
    fname = safe_filename(fname)
    # ensure extension exists if header tells us content-type
    if "." not in fname:
        ct = headers.get("Content-Type", "")
        if "/" in ct:
            fname += "." + ct.split("/")[-1].split(";")[0].strip()
    return fname


def fetch_image(url: str):
    """Fetch a single image and save to FETCH_DIR. Returns (success:boolean, message)."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "image/*"
    }
    try:
        with requests.get(url, headers=headers, stream=True, timeout=12) as resp:
            resp.raise_for_status()

            content_type = resp.headers.get("Content-Type", "")
            if not content_type.startswith("image"):
                return False, f"Skipped: content-type not image ({content_type})."

            # check Content-Length if present
            content_length = resp.headers.get("Content-Length")
            if content_length:
                try:
                    if int(content_length) > MAX_SIZE:
                        return False, f"Skipped: file too large ({content_length} bytes > {MAX_SIZE})."
                except ValueError:
                    pass  # ignore malformed header

            # pick filename
            filename = choose_filename(url, resp.headers)
            dest_path = os.path.join(FETCH_DIR, filename)
            base, ext = os.path.splitext(dest_path)
            counter = 1
            while os.path.exists(dest_path):
                dest_path = f"{base}({counter}){ext}"
                counter += 1

            # stream to temp file and compute hash; also enforce MAX_SIZE while streaming
            hasher = hashlib.sha256()
            total = 0
            with tempfile.NamedTemporaryFile(delete=False) as tmp:
                tmp_name = tmp.name
                for chunk in resp.iter_content(chunk_size=8192):
                    if chunk:
                        tmp.write(chunk)
                        hasher.update(chunk)
                        total += len(chunk)
                        if total > MAX_SIZE:
                            tmp.close()
                            os.remove(tmp_name)
                            return False, f"Aborted: downloaded content exceeded {MAX_SIZE} bytes limit."

            file_hash = hasher.hexdigest()

            db = load_db()
            if file_hash in db:
                # duplicate found
                os.remove(tmp_name)
                return False, f"Duplicate detected: same as '{db[file_hash]}'."

            # move temp file to final destination
            shutil.move(tmp_name, dest_path)

            # update DB
            db[file_hash] = os.path.basename(dest_path)
            save_db(db)

            return True, dest_path

    except requests.exceptions.RequestException as e:
        return False, f"Connection error: {e}"
    except Exception as e:
        return False, f"Unexpected error: {e}"


def main():
    print("Welcome to the Ubuntu Image Fetcher")
    print("A tool for mindfully collecting images from the web\n")
    ensure_dir()

    raw = input("Please enter the image URL(s) (separate multiple URLs with commas or newlines):\n").strip()
    if not raw:
        print("No URL provided. Exiting.")
        return

    # split by whitespace or commas
    url_list = [u.strip() for u in re.split(r'[\s,]+', raw) if u.strip()]

    for url in url_list:
        print(f"\nFetching: {url}")
        ok, msg = fetch_image(url)
        if ok:
            print(f"✓ Successfully fetched: {os.path.basename(msg)}")
            print(f"✓ Image saved to {msg}")
        else:
            print(f"✗ {msg}")

    print("\nConnection strengthened. Community enriched.")


if __name__ == "__main__":
    main()
