import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import pytest
from PIL import Image, ImageDraw
import core


@pytest.mark.parametrize("url,key", [
    ("https://www.facebook.com/photo?fbid=1", "facebook"),
    ("https://m.facebook.com/story.php?id=1", "facebook"),
    ("fb.watch/abc", "facebook"),
    ("https://www.instagram.com/p/ABC/", "instagram"),
    ("https://www.tiktok.com/@u/video/123", "tiktok"),
    ("https://vm.tiktok.com/xyz/", "tiktok"),
    ("https://evilfacebook.com/x", None),
    ("https://facebook.com.evil.org/x", None),
    ("javascript:alert(1)", None),
    ("", None),
])
def test_detect(url, key):
    assert core.detect_platform(url) == key


def test_package_and_unsupported():
    p = core.build_report_package("https://www.instagram.com/p/ABC/")
    assert p["platform"] == "Instagram" and "ABC" in p["text_bn"]
    with pytest.raises(ValueError):
        core.build_report_package("https://example.com/x")


def test_evidence(tmp_path):
    f = tmp_path / "e.json"
    core.save_evidence("https://www.tiktok.com/@u/video/1", "n", path=f)
    r = core.list_evidence(f)
    assert len(r) == 1 and r[0]["platform"] == "tiktok"


def _img(path, shift=0, size=(200, 150)):
    im = Image.new("RGB", size, "white")
    d = ImageDraw.Draw(im)
    d.ellipse((40 + shift, 30, 140 + shift, 120), fill="red")
    d.rectangle((10, 100, 80, 140), fill="blue")
    im.save(path)


def test_media_hash_similarity(tmp_path):
    a, b, c = tmp_path / "a.png", tmp_path / "b.jpg", tmp_path / "c.png"
    _img(a); Image.open(a).resize((100, 75)).save(b)  # resized copy
    Image.effect_noise((200, 150), 80).convert("RGB").save(c)  # different
    ha, hb, hc = (core.analyze_media(x)["dhash"] for x in (a, b, c))
    assert core.hamming(ha, hb) <= 8
    assert core.hamming(ha, hc) > 15


def test_scan_report_and_links(tmp_path):
    a = tmp_path / "a.png"; _img(a)
    r = core.scan_report(a, "https://example.com/i.jpg", "someone")
    assert len(r["reverse_search"]) == 4 and "example.com" in r["reverse_search"][0][1] or "example" in r["reverse_search"][0][1]
    assert len(r["keyword_search"]) == 3
    assert set(r["check_places"]) == {"Facebook", "Instagram", "TikTok"}


def test_bad_media(tmp_path):
    t = tmp_path / "x.txt"; t.write_text("x")
    with pytest.raises(ValueError):
        core.analyze_media(t)
    with pytest.raises(FileNotFoundError):
        core.analyze_media(tmp_path / "no.png")
