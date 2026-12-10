import requests
import re
import time
from urllib.parse import quote
from playwright.sync_api import sync_playwright

API_BASE = "https://api.cdnlivetv.tv/api/v1/channels/"
PLAYER_BASE = "https://cdnlivetv.tv/api/v1/channels/player/"
USER = "cdnlivetv"
PLAN = "free"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

# ─── CONFIGURA AQUÍ ───────────────────────────────
# Lista de nombres (parciales o exactos) a buscar
CHANNELS_WANTED = [
    "ESPN Deportes US",
    "ESPN 2"
]
# ───────────────────────────────────────────────────

def get_channels():
    url = f"{API_BASE}?user={USER}&plan={PLAN}"
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return data.get("channels", [])

def filter_channels(all_channels, wanted):
    """Filtra canales cuyo nombre contiene ALGUNA de las búsquedas (case-insensitive)."""
    wanted_lower = [w.lower() for w in wanted]
    result = []
    for ch in all_channels:
        name = ch.get("name", "").lower()
        if any(w in name for w in wanted_lower):
            result.append(ch)
    return result

def get_m3u8_playwright(channel_name, code=""):
    url = f"{PLAYER_BASE}?name={quote(channel_name)}&code={code}&user={USER}&plan={PLAN}"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        m3u8_url = [None]

        def handle_response(response):
            if "playlist.m3u8" in response.url:
                m3u8_url[0] = response.url

        page.on("response", handle_response)
        page.goto(url, wait_until="networkidle", timeout=30000)

        if not m3u8_url[0]:
            src = page.query_selector('source[src*="m3u8"]')
            if src:
                m3u8_url[0] = src.get_attribute("src")

        browser.close()
        return m3u8_url[0]

def generate_m3u(channels, output="playlist.m3u"):
    lines = ["#EXTM3U"]
    for i, ch in enumerate(channels):
        name = ch.get("name", "Desconocido")
        code = ch.get("code", "")
        print(f"[{i+1}/{len(channels)}] {name}...", end=" ")
        try:
            m3u8_url = get_m3u8_playwright(name, code)
            if m3u8_url:
                lines.append(f'#EXTINF:-1,{name}')
                lines.append(m3u8_url)
                print("✓")
            else:
                print("✗")
        except Exception as e:
            print(f"✗ ({e})")
        time.sleep(1)

    with open(output, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"\nGuardado: {output} ({len(lines)-1} líneas)")

if __name__ == "__main__":
    all_channels = get_channels()
    print(f"Total en API: {len(all_channels)}\n")

    # Filtrar
    channels = filter_channels(all_channels, CHANNELS_WANTED)
    print(f"Coincidentes: {len(channels)}")
    for c in channels:
        print(f"  • {c['name']}")
    print()

    if channels:
        generate_m3u(channels)
    else:
        print("No se encontraron canales que coincidan.")   
