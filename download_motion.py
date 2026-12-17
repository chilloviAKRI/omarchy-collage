"""Build silent 5-second loops from the public source manifest."""
import argparse
import csv
import subprocess as sp
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

import requests

ROOT = Path(__file__).resolve().parent
HOSTS = {"assets.mixkit.co", "cdn.coverr.co", "videos.pexels.com"}
PINTEREST_HOST = "v1.pinimg.com"


def encode(src, dest):
    crop = "crop=1080:1600:0:320," if dest.name == "fire.mp4" else ""
    # Blend the first half second into the tail, then restart at frame 12.
    graph = (
        f"[0:v]fps=24,{crop}scale='if(gt(iw,ih),1280,-2)':'if(gt(iw,ih),-2,1280)',"
        "setsar=1,format=yuv420p,split[lead][tail];"
        "[lead]trim=start_frame=12:end_frame=132,setpts=PTS-STARTPTS[a];"
        "[tail]trim=end_frame=12,setpts=PTS-STARTPTS,format=yuva420p,"
        "fade=t=in:s=0:n=12:alpha=1,setpts=PTS+4.5/TB[b];"
        "[a][b]overlay=eof_action=pass,format=yuv420p"
    )
    sp.run(["ffmpeg", "-nostdin", "-v", "error", "-threads", "2", "-t", "5.7",
            "-i", src, "-filter_complex_threads", "2", "-filter_complex", graph,
            "-frames:v", "120", "-an", "-c:v", "libx264", "-threads", "3",
            "-preset", "veryfast", "-crf", "16", dest], timeout=120, check=True)
    frames = sp.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                              "-show_entries", "stream=nb_frames", "-of", "csv=p=0", dest])
    if frames.strip() != b"120":
        raise ValueError("Clip shorter than 120 frames")


def fetch(row):
    theme, name, url, _, _ = row
    if any(Path(x).name != x or x in ("", ".", "..") for x in (theme, name)):
        raise ValueError("Invalid media path")
    parts = urlsplit(url)
    pinterest_hls = parts.hostname == PINTEREST_HOST and parts.path.endswith(".m3u8")
    if (parts.hostname not in HOSTS and not pinterest_hls) or not url.startswith("https://"):
        raise ValueError("Unexpected source")
    dest = ROOT / "motion" / theme / name
    if dest.is_file():
        return True
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        with TemporaryDirectory(dir=dest.parent) as tmp:
            loop = Path(tmp) / name
            if pinterest_hls:
                encode(url, loop)
            else:
                src = Path(tmp) / "input.mp4"
                with requests.get(url, stream=True, timeout=45) as response:
                    response.raise_for_status()
                    with src.open("wb") as out:
                        for chunk in response.iter_content(256 * 1024):
                            out.write(chunk)
                            if out.tell() > 256 * 1024**2:
                                raise ValueError("Video exceeds 256 MiB")
                encode(src, loop)
            loop.replace(dest)
        return True
    except (OSError, ValueError, requests.RequestException, sp.SubprocessError) as exc:
        print(theme, name, exc, flush=True)
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("themes", nargs="*")
    parser.add_argument("--refresh", action="store_true", help="Replace existing clips for selected themes")
    args = parser.parse_args()
    with (ROOT / "motion-sources.tsv").open() as manifest:
        rows = list(csv.reader(manifest, delimiter="\t"))
    known = {r[0] for r in rows}
    selected = set(args.themes) or known
    if selected - known:
        parser.error(f"Unknown themes {selected - known}")
    rows = [row for row in rows if row[0] in selected]
    if args.refresh:
        for theme in selected:
            folder = ROOT / "motion" / theme
            for clip in folder.glob("*.mp4"):
                clip.unlink()
            (folder / "enabled").unlink(missing_ok=True)
    with ThreadPoolExecutor(2) as pool:
        done = sum(pool.map(fetch, rows))
    for theme in selected:
        folder = ROOT / "motion" / theme
        if len(list(folder.glob("*.mp4"))) >= 5:
            (folder / "enabled").touch()
    print(f"Videos {done}/{len(rows)}")
    if done != len(rows):
        print("Some videos unavailable. Re-run to retry. Pools below five clips stay static.")
