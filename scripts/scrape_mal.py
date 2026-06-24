"""
Scrape comments from MyAnimeList episode discussion threads into a candidates CSV.

Usage: python scripts/scrape_mal.py

Output: data/candidates.csv with empty `label` and `notes` columns for manual annotation.
"""

import csv
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

THREADS = [
    ("Tongari Boushi no Atelier",     2269266),
    ("Dr. Stone S4 (finale)",         1803630),
    ("Hokuto no Ken (2025)",          2268917),
    ("Wistoria S2",                   2269112),
    ("Jigokuraku S2",                 2254951),
    ("Reincarnation no Kaben",        2268023),
    ("Hidarikiki no Eren",            2269417),
    ("Replica datte Koi wo Suru",     2269400),
]

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_CSV = REPO_ROOT / "data" / "candidates.csv"

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
HEADERS = {"User-Agent": UA}

MIN_LEN = 50
MAX_LEN = 1200
PAGE_DELAY_SEC = 1.5
MAX_PAGES_PER_THREAD = 5


def fetch(url: str) -> BeautifulSoup:
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return BeautifulSoup(resp.text, "html.parser")


def thread_url(topic_id: int, offset: int = 0) -> str:
    base = f"https://myanimelist.net/forum/?topicid={topic_id}"
    return base if offset == 0 else f"{base}&show={offset}"


def detect_page_count(soup: BeautifulSoup) -> int:
    """Return the number of pages in the thread by reading the pagination block."""
    pagination = soup.select(".pages a, .fl-r a")
    max_show = 0
    for a in pagination:
        href = a.get("href", "")
        m = re.search(r"show=(\d+)", href)
        if m:
            max_show = max(max_show, int(m.group(1)))
    return (max_show // 50) + 1 if max_show else 1


def clean_post_text(content_el) -> str:
    """Strip quote blocks, spoiler boxes, scripts, and collapse whitespace."""
    for q in content_el.select(".quotetext, .quoteheader, .spoiler, script, style"):
        q.decompose()
    text = content_el.get_text(separator=" ", strip=True)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def extract_posts_from_page(soup: BeautifulSoup, show: str, topic_id: int) -> list[dict]:
    posts = soup.find_all("div", id=re.compile(r"^msg\d+$"))
    out = []
    for p in posts:
        body = p.select_one(".content table.body")
        if not body:
            continue
        text = clean_post_text(body)
        if not (MIN_LEN <= len(text) <= MAX_LEN):
            continue
        out.append({
            "text": text,
            "show": show,
            "source_thread": f"https://myanimelist.net/forum/?topicid={topic_id}",
            "post_id": p.get("id"),
        })
    return out


def scrape_thread(show: str, topic_id: int) -> list[dict]:
    print(f"  Fetching first page of {show} ...")
    first = fetch(thread_url(topic_id))
    page_count = min(detect_page_count(first), MAX_PAGES_PER_THREAD)
    print(f"    Pages: {page_count}")

    all_posts = extract_posts_from_page(first, show, topic_id)
    # Skip first post on first page (topic starter is usually auto-generated metadata)
    if all_posts:
        all_posts = all_posts[1:]

    for page in range(1, page_count):
        time.sleep(PAGE_DELAY_SEC)
        offset = page * 50
        print(f"    Fetching page {page+1} (offset {offset}) ...")
        soup = fetch(thread_url(topic_id, offset))
        all_posts.extend(extract_posts_from_page(soup, show, topic_id))

    print(f"    Collected {len(all_posts)} valid posts from {show}")
    return all_posts


def main() -> None:
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    seen_ids = set()
    candidates = []
    print(f"Scraping {len(THREADS)} threads ...")
    for show, topic_id in THREADS:
        try:
            posts = scrape_thread(show, topic_id)
        except requests.HTTPError as e:
            print(f"  ! Failed for {show}: {e}")
            continue
        for post in posts:
            if post["post_id"] in seen_ids:
                continue
            seen_ids.add(post["post_id"])
            candidates.append(post)
        time.sleep(PAGE_DELAY_SEC)

    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["text", "label", "show", "source_thread", "notes"],
            quoting=csv.QUOTE_ALL,
        )
        writer.writeheader()
        for c in candidates:
            writer.writerow({
                "text": c["text"],
                "label": "",
                "show": c["show"],
                "source_thread": c["source_thread"],
                "notes": "",
            })

    print(f"\nWrote {len(candidates)} candidate comments to {OUTPUT_CSV}")
    print("Open the CSV and fill in the `label` column with: analysis, hot_take, or reaction.")


if __name__ == "__main__":
    main()
