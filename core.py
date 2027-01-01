"""Safety Media - core logic (no GUI).

Important: no social media platform lets a third-party program delete someone
else's post. What this tool does instead is the legitimate, effective path:
identify the platform, collect evidence, prepare the official report (with a
ready-to-paste text) and open the platform's official reporting page.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path.home() / ".safety_media"
EVIDENCE_FILE = DATA_DIR / "evidence.json"

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".gif"}
VIDEO_EXT = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".3gp"}

# domain suffix -> platform key
PLATFORM_DOMAINS = {
    "facebook.com": "facebook",
    "fb.com": "facebook",
    "fb.watch": "facebook",
    "fb.me": "facebook",
    "instagram.com": "instagram",
    "instagr.am": "instagram",
    "tiktok.com": "tiktok",
}


@dataclass
class Platform:
    key: str
    name: str
    report_url: str      # official report / help page
    help_url: str        # how-to-report help page
    places: list[str] = field(default_factory=list)  # where content may appear


PLATFORMS: dict[str, Platform] = {
    "facebook": Platform(
        "facebook", "Facebook",
        "https://www.facebook.com/help/contact/567360146613371",
        "https://www.facebook.com/help/1380418588640631",
        ["News Feed / Timeline posts", "Groups (public & private)", "Pages",
         "Reels & Videos", "Stories", "Marketplace", "Profile / cover photos",
         "Comments", "Messenger (report in chat)"],
    ),
    "instagram": Platform(
        "instagram", "Instagram",
        "https://help.instagram.com/contact/383679321740945",
        "https://help.instagram.com/192435014247952",
        ["Feed posts", "Reels", "Stories & Highlights", "Profile photo",
         "Comments", "Direct messages (report in chat)", "Explore / hashtags"],
    ),
    "tiktok": Platform(
        "tiktok", "TikTok",
        "https://www.tiktok.com/legal/report/feedback",
        "https://support.tiktok.com/en/safety-hc/report-a-problem",
        ["Videos", "Photo slideshows", "LIVE", "Profile photo / bio",
         "Comments", "Duets & Stitches", "Direct messages (report in chat)"],
    ),
}

EXTRA_RESOURCES = [
    ("StopNCII.org (hash your private image so platforms block it - image never leaves your device)",
     "https://stopncii.org"),
    ("Google: remove explicit/non-consensual images from Search",
     "https://support.google.com/websearch/answer/9116649"),
    ("Bangladesh emergency helpline: call 999 (verify local cyber-crime units/police cyber support for women)",
     "tel:999"),
]


# ---------------------------------------------------------------- links
def detect_platform(url: str) -> str | None:
    """Return platform key for a post link, or None if unsupported/invalid."""
    url = url.strip()
    if not url:
        return None
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):
        url = "https://" + url
    try:
        parsed = urllib.parse.urlparse(url)
    except ValueError:
        return None
    if parsed.scheme not in ("http", "https"):
        return None
    host = (parsed.hostname or "").lower()
    for domain, key in PLATFORM_DOMAINS.items():
        if host == domain or host.endswith("." + domain):
            return key
    return None


def normalize_url(url: str) -> str:
    url = url.strip()
    if url and not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", url):
        url = "https://" + url
    return url


def report_text(platform_key: str, url: str, reason: str = "ncii", lang: str = "en") -> str:
    p = PLATFORMS[platform_key]
    url = normalize_url(url)
    if lang == "bn":
        return (
            f"বিষয়: অনুমতি ছাড়া আমার ছবি/ভিডিও পোস্ট করা হয়েছে ({p.name})\n\n"
            f"এই লিংকের পোস্টটিতে আমার ছবি/ভিডিও আমার অনুমতি ছাড়া শেয়ার করা হয়েছে:\n{url}\n\n"
            "এটি আমার গোপনীয়তা ও সম্মান লঙ্ঘন করছে এবং আমাকে ক্ষতিগ্রস্ত করছে। "
            "অনুগ্রহ করে দ্রুত পোস্টটি সরিয়ে ফেলুন এবং একই কনটেন্ট যেন আবার আপলোড না হয় তা নিশ্চিত করুন।\n"
            "আমি এতে সম্মতি দিইনি। ধন্যবাদ।"
        )
    return (
        f"Subject: Non-consensual sharing of my image/video on {p.name}\n\n"
        f"The content at the link below shows me and was shared without my consent:\n{url}\n\n"
        "This violates my privacy and is causing me harm. I did not give permission "
        "for this to be posted. Please remove it urgently and prevent it from being "
        "re-uploaded, and take action on the account responsible.\nThank you."
    )


def build_report_package(url: str) -> dict:
    key = detect_platform(url)
    if key is None:
        raise ValueError("Unsupported link. Use a Facebook, Instagram or TikTok post link.")
    p = PLATFORMS[key]
    return {
        "platform": p.name,
        "platform_key": key,
        "url": normalize_url(url),
        "report_page": p.report_url,
        "help_page": p.help_url,
        "text_en": report_text(key, url, lang="en"),
        "text_bn": report_text(key, url, lang="bn"),
        "extra": EXTRA_RESOURCES,
        "steps": [
            "1. Save evidence first (screenshot + link) - use 'Save evidence' before reporting.",
            f"2. Open the official {p.name} report page and paste the report text.",
            "3. Also use the in-app 'Report' button on the post itself.",
            "4. Ask trusted friends to report the same post (real reports only).",
            "5. For private images, submit a hash at StopNCII.org.",
            "6. If threatened/blackmailed, contact police (999) - do not pay or reply.",
        ],
    }


# ---------------------------------------------------------------- evidence
def _load_evidence() -> list[dict]:
    try:
        return json.loads(EVIDENCE_FILE.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_evidence(url: str, note: str = "", path: Path | None = None) -> dict:
    """Append an evidence record (url, platform, time, note)."""
    path = path or EVIDENCE_FILE
    records = []
    try:
        records = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    rec = {
        "url": normalize_url(url),
        "platform": detect_platform(url) or "unknown",
        "note": note,
        "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    records.append(rec)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    return rec


def list_evidence(path: Path | None = None) -> list[dict]:
    path = path or EVIDENCE_FILE
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return []


# ---------------------------------------------------------------- media
def media_kind(path: str | Path) -> str:
    ext = Path(path).suffix.lower()
    if ext in IMAGE_EXT:
        return "image"
    if ext in VIDEO_EXT:
        return "video"
    raise ValueError(f"Unsupported file type: {ext or '(none)'}")


def sha256_file(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dhash_image(img, size: int = 8) -> str:
    """64-bit difference hash; similar pictures give similar hashes."""
    g = img.convert("L").resize((size + 1, size))
    px = list(g.tobytes())
    bits = 0
    for row in range(size):
        for col in range(size):
            bits = (bits << 1) | (px[row * (size + 1) + col] > px[row * (size + 1) + col + 1])
    return f"{bits:0{size * size // 4}x}"


def hamming(h1: str, h2: str) -> int:
    return bin(int(h1, 16) ^ int(h2, 16)).count("1")


def extract_video_frame(path: str | Path) -> Path | None:
    """Grab one frame with ffmpeg (if installed) so it can be searched as an image."""
    ff = shutil.which("ffmpeg")
    if not ff:
        return None
    out = Path(tempfile.mkdtemp()) / "frame.jpg"
    r = subprocess.run([ff, "-y", "-loglevel", "error", "-ss", "1", "-i", str(path),
                        "-frames:v", "1", str(out)], capture_output=True)
    if r.returncode != 0 or not out.exists():
        r = subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(path),
                            "-frames:v", "1", str(out)], capture_output=True)
    return out if out.exists() else None


def analyze_media(path: str | Path) -> dict:
    """Fingerprint a local image/video (locally - nothing is uploaded)."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(str(path))
    kind = media_kind(path)
    info = {"file": str(path), "kind": kind, "sha256": sha256_file(path),
            "size_bytes": path.stat().st_size, "dhash": None, "search_file": None}
    if kind == "image":
        from PIL import Image
        with Image.open(path) as im:
            info["dhash"] = dhash_image(im)
            info["dimensions"] = im.size
        info["search_file"] = str(path)
    else:
        frame = extract_video_frame(path)
        if frame:
            from PIL import Image
            with Image.open(frame) as im:
                info["dhash"] = dhash_image(im)
            info["search_file"] = str(frame)
    return info


# ---------------------------------------------------------------- finding copies
def reverse_search_links(image_url: str | None = None) -> list[tuple[str, str]]:
    """Reverse-image-search entry points. With a public image URL they search
    directly; otherwise they open the upload page (user picks the file)."""
    if image_url:
        q = urllib.parse.quote(image_url, safe="")
        return [
            ("Google Lens", f"https://lens.google.com/uploadbyurl?url={q}"),
            ("Bing Visual Search",
             f"https://www.bing.com/images/search?view=detailv2&iss=sbi&q=imgurl:{q}"),
            ("Yandex Images", f"https://yandex.com/images/search?rpt=imageview&url={q}"),
            ("TinEye", f"https://tineye.com/search?url={q}"),
        ]
    return [
        ("Google Lens (upload)", "https://lens.google.com/"),
        ("Bing Visual Search (upload)", "https://www.bing.com/visualsearch"),
        ("Yandex Images (upload)", "https://yandex.com/images/"),
        ("TinEye (upload)", "https://tineye.com/"),
    ]


def site_search_links(keywords: str) -> list[tuple[str, str]]:
    """Google site: searches for a name/caption/username on each platform."""
    kw = keywords.strip()
    if not kw:
        return []
    out = []
    for dom, label in (("facebook.com", "Facebook"), ("instagram.com", "Instagram"),
                       ("tiktok.com", "TikTok")):
        q = urllib.parse.quote(f'site:{dom} "{kw}"')
        out.append((f"{label} (via Google)", f"https://www.google.com/search?q={q}"))
    return out


def where_to_check() -> dict[str, list[str]]:
    return {p.name: p.places for p in PLATFORMS.values()}


def scan_report(path: str | Path, image_url: str | None = None, keywords: str = "") -> dict:
    """Everything needed to find where a file has been posted."""
    info = analyze_media(path)
    return {
        "media": info,
        "reverse_search": reverse_search_links(image_url),
        "keyword_search": site_search_links(keywords),
        "check_places": where_to_check(),
        "stopncii": "https://stopncii.org",
    }
