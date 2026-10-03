"""Meta tags & static assets smoke tests for Leadders branding fix."""
import os
import io
import re
import requests
import pytest
from PIL import Image

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://credit-lead-system.preview.emergentagent.com").rstrip("/")


@pytest.fixture(scope="module")
def html():
    r = requests.get(f"{BASE_URL}/", timeout=30)
    assert r.status_code == 200, f"GET / returned {r.status_code}"
    return r.text


class TestHtmlMeta:
    def test_title_leadders(self, html):
        assert "<title>Leadders — Cessione del quinto in 60 secondi</title>" in html

    def test_no_emergent_brand(self, html):
        assert "Emergent | Fullstack App" not in html
        assert "A product of emergent.sh" not in html

    def test_og_site_name(self, html):
        assert re.search(r'property="og:site_name"\s+content="Leadders"', html)

    def test_og_title(self, html):
        m = re.search(r'property="og:title"\s+content="([^"]+)"', html)
        assert m and "Leadders" in m.group(1)

    def test_og_image(self, html):
        m = re.search(r'property="og:image"\s+content="([^"]+)"', html)
        assert m and m.group(1).endswith("/og-image.jpg")

    def test_twitter_card(self, html):
        assert re.search(r'name="twitter:card"\s+content="summary_large_image"', html)

    def test_favicon_links(self, html):
        assert re.search(r'rel="icon"[^>]*favicon\.ico', html)
        assert re.search(r'rel="apple-touch-icon"', html)
        assert re.search(r'rel="manifest"', html)

    def test_html_lang_it(self, html):
        assert re.search(r'<html\s+lang="it"', html)


class TestStaticAssets:
    def test_og_image(self):
        r = requests.get(f"{BASE_URL}/og-image.jpg", timeout=30)
        assert r.status_code == 200
        assert "image/jpeg" in r.headers.get("content-type", "").lower() or "image" in r.headers.get("content-type", "").lower()
        img = Image.open(io.BytesIO(r.content))
        assert img.size == (1200, 630), f"og-image size={img.size}"

    def test_favicon_ico(self):
        r = requests.get(f"{BASE_URL}/favicon.ico", timeout=30)
        assert r.status_code == 200

    def test_favicon_png(self):
        r = requests.get(f"{BASE_URL}/favicon.png", timeout=30)
        assert r.status_code == 200
        img = Image.open(io.BytesIO(r.content))
        assert img.format == "PNG"
        assert img.size == (512, 512), f"favicon.png size={img.size}"

    def test_apple_touch_icon(self):
        r = requests.get(f"{BASE_URL}/apple-touch-icon.png", timeout=30)
        assert r.status_code == 200

    def test_manifest(self):
        r = requests.get(f"{BASE_URL}/manifest.json", timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert data.get("short_name") == "Leadders"


class TestRegression:
    def test_public_settings(self):
        r = requests.get(f"{BASE_URL}/api/settings/public", timeout=30)
        assert r.status_code == 200
