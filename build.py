
#!/usr/bin/env python3
"""
FAMILY TV
Public IPTV playlist builder.
No external Python dependencies.
"""

from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from collections import OrderedDict
import re
import sys
import time

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_FILE = BASE_DIR / "playlist.m3u"

TIMEOUT = 25
MIN_CHANNELS = 5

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
        headers={"User-Agent": "FamilyTV/1.0"}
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

        elif line.startswith("http://") or line.startswith("https://"):
            if current:
                channels.append((current, line))
                current = None

    return channels


def channel_name(extinf):
    match = re.search(r",\s*(.+)$", extinf)
    return match.group(1).strip() if match else ""


def deduplicate(channels):
    unique = OrderedDict()

    for extinf, url in channels:
        key = url.strip().lower()

        if key not in unique:
            unique[key] = (extinf, url)

    return list(unique.values())


def build():
    output = ["#EXTM3U"]
    total = 0
    successful = 0

    for category, url in SOURCES:
        print(f"\nDownloading {category}...")

        try:
            content = download(url)
            channels = deduplicate(parse_playlist(content))

            if len(channels) < MIN_CHANNELS:
                print("WARNING: Too few channels. Skipping category.")
                continue

            output.append(f"\n#EXTINF:-1 group-title=\"{category}\",{category}")

            for extinf, stream in channels:
                output.extend([extinf, stream])
                total += 1

            successful += 1
            print(f"OK: {len(channels)} channels")

        except (URLError, HTTPError, TimeoutError, OSError) as error:
            print(f"ERROR: {error}")

    if successful == 0 or total < MIN_CHANNELS:
        print("\nBUILD FAILED: No reliable playlist generated.")
        return False

    if OUTPUT_FILE.exists():
        backup = OUTPUT_FILE.with_suffix(".m3u.backup")
        backup.write_bytes(OUTPUT_FILE.read_bytes())

    temporary = OUTPUT_FILE.with_suffix(".m3u.tmp")
    temporary.write_text("\n".join(output) + "\n", encoding="utf-8")

    temporary.replace(OUTPUT_FILE)

    print("\n" + "=" * 40)
    print("FAMILY TV BUILD SUCCESS")
    print(f"Categories: {successful}/{len(SOURCES)}")
    print(f"Channels: {total}")
    print(f"Output: {OUTPUT_FILE}")
    print("=" * 40)

    return True


if __name__ == "__main__":
    sys.exit(0 if build() else 1)
