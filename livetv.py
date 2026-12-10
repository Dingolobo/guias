import requests
import re
import json
import time
from urllib.parse import quote

API_BASE = "https://api.cdnlivetv.tv/api/v1/channels/"
PLAYER_BASE = "https://cdnlivetv.tv/api/v1/channels/player/"
USER = "cdnlivetv"
PLAN = "free"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

def get_channels():
    """Obtiene la lista de canales disponibles."""
    url = f"{API_BASE}?user={USER}&plan={PLAN}"
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    return data.get("channels", [])

def get_m3u8(channel_name, code=""):
    """Extrae la URL M3U8 con token de la página del player."""
    url = f"{PLAYER_BASE}?name={quote(channel_name)}&code={code}&user={USER}&plan={PLAN}"
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    # Buscar <source src="...playlist.m3u8?token=...">
    match = re.search(r'<source\s+src="([^"]+\.m3u8\?token=[^"]+)"', resp.text)
    if match:
        return match.group(1)
    # Fallback: buscar cualquier .m3u8?token= en el HTML
    match = re.search(r'(https?://[^"\']+\.m3u8\?token=[^"\']+)', resp.text)
    if match:
        return match.group(1)
    return None

def generate_m3u(channels, output="playlist.m3u"):
    """Genera un archivo M3U con todos los canales resueltos."""
    lines = ["#EXTM3U"]
    for ch in channels:
        name = ch.get("name", "Desconocido")
        code = ch.get("code", "")
        print(f"Resolviendo: {name} ({code})...", end=" ")
        m3u8_url = get_m3u8(name, code)
        if m3u8_url:
            lines.append(f'#EXTINF:-1,{name}')
            lines.append(m3u8_url)
            print("✓")
        else:
            print("✗ (sin stream)")
        time.sleep(1)  # No saturar la API

    with open(output, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"\nGuardado en {output} ({len(lines)-1} líneas)")

if __name__ == "__main__":
    channels = get_channels()
    print(f"Total canales: {len(channels)}\n")

    # Modo 1: resolver UN canal específico
    # print(get_m3u8("ESPN Deportes US"))

    # Modo 2: generar playlist M3U completa
    generate_m3u(channels)   
