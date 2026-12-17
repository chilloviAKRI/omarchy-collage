"""Restore the photo pools. Existing files are left untouched."""
import argparse
import concurrent.futures
import csv
from pathlib import Path
from urllib.parse import urlsplit

import requests
from PIL import Image

root = Path(__file__).resolve().parent


def fetch(row):
    theme, name, _, _, url = row
    if any(Path(x).name != x or x in ('', '.', '..') for x in (theme, name)):
        raise ValueError("Invalid path in sources.tsv")
    if urlsplit(url).hostname not in ("i.pinimg.com", "images.unsplash.com") or not url.startswith("https://"):
        raise ValueError("Unexpected source")
    dest = root / "pools" / theme / name
    if dest.exists():
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part")
    converted = dest.with_name(dest.name + ".converted")
    try:
        response = requests.get(url, timeout=25)
        response.raise_for_status()
        tmp.write_bytes(response.content)
        with Image.open(tmp) as image:
            image.load()
            if image.format != "JPEG":
                image.convert("RGB").save(converted, format="JPEG", quality=95)
                converted.replace(tmp)
        tmp.replace(dest)
        return True
    except (requests.RequestException, OSError, ValueError) as error:
        print(theme, name, error, flush=True)
        return False
    finally:
        tmp.unlink(missing_ok=True)
        converted.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("themes", nargs="*", help="Theme slugs, defaults to all")
    parser.add_argument("--refresh", action="store_true", help="Replace existing photos for selected themes")
    args = parser.parse_args()
    with (root / "sources.tsv").open() as manifest:
        rows = list(csv.reader(manifest, delimiter="\t"))
    unknown = set(args.themes) - {r[0] for r in rows}
    if unknown:
        parser.error(f"Unknown themes {unknown}")
    selected = [r for r in rows if not args.themes or r[0] in args.themes]
    if args.refresh:
        for theme, name, *_ in selected:
            (root / "pools" / theme / name).unlink(missing_ok=True)
    with concurrent.futures.ThreadPoolExecutor(6) as executor:
        done = sum(executor.map(fetch, selected))
    print(f"{done}/{len(selected)}")
    raise SystemExit(done != len(selected))
