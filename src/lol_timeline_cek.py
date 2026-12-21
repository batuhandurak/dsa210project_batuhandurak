"""
Her maçın tam detayını (10 oyuncu) ve dakika dakika timeline'ını Riot API'den
indirip ham JSON olarak kaydeder.

Kullanım:
    RIOT_API_KEY=RGAPI-... python lol_timeline_cek.py lol_matches.csv raw/
Anahtarı koda yazma, GitHub'a koyma.
"""
import json, os, sys, time
import pandas as pd
import requests

API_KEY = os.environ["RIOT_API_KEY"]
BASE = "https://europe.api.riotgames.com"
HEADERS = {"X-Riot-Token": API_KEY}


def get(url):
    while True:
        r = requests.get(url, headers=HEADERS, timeout=30)
        if r.status_code == 429:
            time.sleep(int(r.headers.get("Retry-After", 10)))
            continue
        r.raise_for_status()
        time.sleep(1.25)  # development key: 100 istek / 2 dk
        return r.json()


def main(csv_path, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    ids = pd.read_csv(csv_path)["match_id"].tolist()
    for i, mid in enumerate(ids, 1):
        for kind, url in [("match", f"{BASE}/lol/match/v5/matches/{mid}"),
                          ("timeline", f"{BASE}/lol/match/v5/matches/{mid}/timeline")]:
            path = os.path.join(out_dir, f"{mid}_{kind}.json")
            if os.path.exists(path):
                continue
            try:
                data = get(url)
            except requests.HTTPError as e:
                print(f"{mid} {kind} atlandı: {e}")
                continue
            with open(path, "w") as f:
                json.dump(data, f)
        if i % 20 == 0:
            print(f"{i}/{len(ids)}")
    print("Bitti.")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
