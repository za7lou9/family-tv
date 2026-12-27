
#!/usr/bin/env python3
"""FAMILY TV - Automatic public IPTV playlist builder."""

from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from collections import OrderedDict
import re
import sys

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "playlist.m3u"

TIMEOUT = 25
MIN_SUCCESSFUL_CATEGORIES = 3
MIN_TOTAL_CHANNELS = 20

SOURCES = [
    ("01 TUNISIA 🇹🇳", "https://iptv-org.github.io/iptv/countries/tn.m3u"),
    ("02 ALGERIA 🇩🇿", "https://iptv-org.github.io/iptv/countries/dz.m3u"),
    ("03 FRANCE 🇫🇷", "https://iptv-org.github.io/iptv/countries/fr.m3u"),
    ("04 ARABIC 🌙", "https://iptv-org.github.io/iptv/languages/ara.m3u"),
    ("05 MOVIES & SERIES 🎬", "https://iptv-org.github.io/iptv/categories/movies.m3u"),
    ("06 DOCUMENTARY 🌍", "https://iptv-org.github.io/iptv/categories/documentary.m3u"),
    ("07 SPORTS ⚽", "https://iptv-org.github.io/iptv/categories/sports.m3u"),
    ("08 KIDS 🧸", "https://iptv-org.github.io/iptv/categories/kids.m3u"),
    ("09 MUSIC 🎵", "https://iptv-org.github.io/iptv/categories/music.m3u"),
    ("10 INTERNATIONAL 🌐", "https://iptv-org.github.io/iptv/languages/eng.m3u"),
    ("11 NEWS 📰", "https://iptv-org.github.io/iptv/categories/news.m3u"),
    ("12 MOROCCO 🇲🇦", "https://iptv-org.github.io/iptv/countries/ma.m3u"),
]


def download(url):
    request = Request(
        url,
        headers={"User-Agent": "FAMILY-TV/1.0"}
    )
    with urlopen(request, timeout=TIMEOUT) as response:
        return response.read().decode("utf-8-sig", errors="replace")


def parse_playlist(content):
    channels = []
    current = None

    for line in content.splitlines():
        line = line.strip()

        if line.startswith("#EXTINF:"):
            current = line

        elif line.startswith(("http://", "https://")):
            if current:
                channels.append((current, line))
                current = None

    return channels


def channel_name(extinf):
    match = re.search(r",\s*(.+)$", extinf)
    return match.group(1).strip() if match else "Unknown"


def assign_category(extinf, category):
    category = category.replace('"', "")

    if 'group-title="' in extinf:
        return re.sub(
            r'group-title="[^"]*"',
            f'group-title="{category}"',
            extinf,
            count=1
        )

    return extinf.replace(
        ",",
        f' group-title="{category}",',
        1
    )


def organize_channels(channels, category):
    unique = OrderedDict()

    for extinf, url in channels:
        key = url.strip().lower()

        if key not in unique:
            unique[key] = (
                assign_category(extinf, category),
                url.strip()
            )

    result = list(unique.values())

    if "ALGERIA" in category:
        result.sort(
            key=lambda item: (
                "samira" not in channel_name(item[0]).casefold()
            )
        )

    return result


def build():
    output = ["#EXTM3U"]
    total = 0
    successful = 0

    for category, source_url in SOURCES:
        print(f"\nDownloading {category}...")

        try:
            content = download(source_url)
            channels = parse_playlist(content)
            channels = organize_channels(channels, category)

            if not channels:
                print("WARNING: Empty source. Skipping.")
                continue

            for extinf, stream_url in channels:
                output.extend([extinf, stream_url])

            count = len(channels)
            total += count
            successful += 1

            print(f"SUCCESS: {count} channels")

            if "ALGERIA" in category:
                found = any(
                    "samira" in channel_name(item[0]).casefold()
                    for item in channels
                )
                print(
                    "Samira TV prioritized."
                    if found else
                    "Samira TV not found; no URL invented."
                )

        except (URLError, HTTPError, TimeoutError, OSError) as error:
            print(f"ERROR: {error}")

    if successful < MIN_SUCCESSFUL_CATEGORIES:
        print("\nBUILD FAILED: Too few successful categories.")
        return False

    if total < MIN_TOTAL_CHANNELS:
        print("\nBUILD FAILED: Too few channels.")
        return False

    temporary = OUTPUT_FILE.with_suffix(".m3u.tmp")

    try:
        temporary.write_text(
            "\n".join(output) + "\n",
            encoding="utf-8"
        )
        temporary.replace(OUTPUT_FILE)

    except OSError as error:
        print(f"FILE ERROR: {error}")
        return False

    print("\n" + "=" * 40)
    print("FAMILY TV BUILD SUCCESS")
    print(f"Categories: {successful}/12")
    print(f"Total channels: {total}")
    print(f"Output: {OUTPUT_FILE}")
    print("=" * 40)

    return True


if __name__ == "__main__":
    sys.exit(0 if build() else 1)
