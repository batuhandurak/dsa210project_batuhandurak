"""
LoL maç geçmişini Riot API'den çekip CSV'ye kaydeder.

Kullanım:
    pip install requests pandas
    python lol_veri_cek.py

Ayarlar aşağıda. API anahtarını https://developer.riotgames.com adresinden al
(Development key 24 saatte bir yenilenir). Anahtarı GitHub'a KOYMA!
"""
import os
import time
import requests
import pandas as pd

# ================== AYARLAR ==================
API_KEY = os.environ.get("RIOT_API_KEY", "BURAYA_ANAHTARINI_YAZ")
GAME_NAME = "OyunAdin"       # Riot ID'nin # işaretinden önceki kısmı
TAG_LINE = "TR1"             # Riot ID'nin # işaretinden sonraki kısmı
REGION = "europe"            # TR sunucusu için "europe"
MAX_MATCHES = 1000           # en fazla kaç maç çekilsin
OUTPUT = "lol_matches.csv"
# =============================================

HEADERS = {"X-Riot-Token": API_KEY}
BASE = f"https://{REGION}.api.riotgames.com"


def get(url, params=None):
    """Rate limit (429) gelirse bekleyip tekrar dener."""
    while True:
        r = requests.get(url, headers=HEADERS, params=params, timeout=30)
        if r.status_code == 429:
            wait = int(r.headers.get("Retry-After", 10))
            print(f"Rate limit, {wait} sn bekleniyor...")
            time.sleep(wait)
            continue
        r.raise_for_status()
        # Development key: 20 istek/sn, 100 istek/2 dk -> ~1.2 sn arayla güvenli
        time.sleep(1.25)
        return r.json()


def main():
    # 1) Riot ID -> PUUID
    acc = get(f"{BASE}/riot/account/v1/accounts/by-riot-id/{GAME_NAME}/{TAG_LINE}")
    puuid = acc["puuid"]
    print("PUUID bulundu.")

    # 2) Maç ID'leri (100'er 100'er)
    match_ids = []
    start = 0
    while len(match_ids) < MAX_MATCHES:
        ids = get(f"{BASE}/lol/match/v5/matches/by-puuid/{puuid}/ids",
                  params={"start": start, "count": 100})
        if not ids:
            break
        match_ids.extend(ids)
        start += 100
    match_ids = match_ids[:MAX_MATCHES]
    print(f"{len(match_ids)} maç ID'si bulundu. Detaylar çekiliyor "
          f"(~{len(match_ids) * 1.25 / 60:.0f} dk sürer)...")

    # 3) Her maçın detayı -> senin satırın
    rows = []
    for i, mid in enumerate(match_ids, 1):
        try:
            m = get(f"{BASE}/lol/match/v5/matches/{mid}")
        except requests.HTTPError as e:
            print(f"{mid} atlandı: {e}")
            continue
        info = m["info"]
        me = next(p for p in info["participants"] if p["puuid"] == puuid)
        dur_min = info["gameDuration"] / 60
        rows.append({
            "match_id": mid,
            "start_time": pd.to_datetime(info["gameStartTimestamp"], unit="ms", utc=True)
                            .tz_convert("Europe/Istanbul"),
            "duration_min": round(dur_min, 2),
            "queue_id": info["queueId"],       # 420 = Solo/Duo, 440 = Flex, 450 = ARAM
            "game_mode": info["gameMode"],
            "champion": me["championName"],
            "position": me.get("teamPosition", ""),
            "win": me["win"],
            "kills": me["kills"],
            "deaths": me["deaths"],
            "assists": me["assists"],
            "cs": me["totalMinionsKilled"] + me["neutralMinionsKilled"],
            "gold": me["goldEarned"],
            "damage_to_champs": me["totalDamageDealtToChampions"],
            "vision_score": me["visionScore"],
            "early_surrender": me.get("gameEndedInEarlySurrender", False),
            "surrender": me.get("gameEndedInSurrender", False),
        })
        if i % 25 == 0:
            print(f"{i}/{len(match_ids)}")
            pd.DataFrame(rows).to_csv(OUTPUT, index=False)  # ara kayıt

    df = pd.DataFrame(rows).sort_values("start_time")
    df.to_csv(OUTPUT, index=False)
    print(f"Bitti: {len(df)} maç {OUTPUT} dosyasına kaydedildi.")


if __name__ == "__main__":
    main()
