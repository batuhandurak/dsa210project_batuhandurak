import json, os, sys
import pandas as pd
raw, base_csv, out = sys.argv[1], sys.argv[2], sys.argv[3]
base = pd.read_csv(base_csv)
ME = None
part_rows, frame_rows, sum_rows = [], [], []
for mid in base.match_id:
    try:
        m = json.load(open(f"{raw}/{mid}_match.json"))
        t = json.load(open(f"{raw}/{mid}_timeline.json"))
    except FileNotFoundError:
        continue
    info = m["info"]
    # benim puuid'im: base csv'deki şampiyonla eşleşen oyuncu
    champ = base.loc[base.match_id == mid, "champion"].iloc[0]
    me = next(p for p in info["participants"] if p.get("riotIdGameName") == "Woodi" and p.get("riotIdTagline") == "0000")
    my_pid, my_team = me["participantId"], me["teamId"]
    for p in info["participants"]:
        part_rows.append(dict(
            match_id=mid, participant_id=p["participantId"],
            is_me=p["participantId"] == my_pid, my_teammate=(p["teamId"] == my_team) and p["participantId"] != my_pid,
            team=("my_team" if p["teamId"] == my_team else "enemy"),
            champion=p["championName"], win=p["win"],
            kills=p["kills"], deaths=p["deaths"], assists=p["assists"],
            damage_to_champs=p["totalDamageDealtToChampions"],
            damage_taken=p["totalDamageTaken"], healing=p["totalHeal"],
            gold=p["goldEarned"], cs=p["totalMinionsKilled"] + p["neutralMinionsKilled"],
            champ_level=p["champLevel"], first_blood_kill=p.get("firstBloodKill", False),
        ))
    my_ids = [p["participantId"] for p in info["participants"] if p["teamId"] == my_team]
    fb_team = fb_me = None; my_first_death = None; first_tower_team = None
    my_k = my_d = 0; team_k = {True: 0, False: 0}
    for minute, f in enumerate(t["info"]["frames"]):
        for e in f["events"]:
            if e["type"] == "CHAMPION_KILL":
                killer_mine = e.get("killerId") in my_ids
                if fb_team is None and e.get("killerId", 0) > 0:
                    fb_team = "my_team" if killer_mine else "enemy"
                    fb_me = e.get("killerId") == my_pid or my_pid in e.get("assistingParticipantIds", []) or e.get("victimId") == my_pid
                if e.get("killerId", 0) > 0:
                    team_k[killer_mine] += 1
                if e.get("killerId") == my_pid: my_k += 1
                if e.get("victimId") == my_pid:
                    my_d += 1
                    if my_first_death is None: my_first_death = e["timestamp"] / 60000
            if e["type"] == "BUILDING_KILL" and e.get("buildingType") == "TOWER_BUILDING" and first_tower_team is None:
                # teamId = kulesi yıkılan takım
                first_tower_team = "enemy" if e.get("teamId") == my_team else "my_team"
        pf = f["participantFrames"]
        mg = sum(pf[str(i)]["totalGold"] for i in my_ids)
        eg = sum(v["totalGold"] for k, v in pf.items() if int(k) not in my_ids)
        mx = sum(pf[str(i)]["xp"] for i in my_ids)
        ex = sum(v["xp"] for k, v in pf.items() if int(k) not in my_ids)
        mep = pf[str(my_pid)]
        frame_rows.append(dict(match_id=mid, minute=minute, my_team_gold=mg, enemy_gold=eg, gold_diff=mg - eg,
                               xp_diff=mx - ex, my_gold=mep["totalGold"], my_xp=mep["xp"], my_level=mep["level"],
                               my_cs=mep["minionsKilled"] + mep["jungleMinionsKilled"],
                               my_kills=my_k, my_deaths=my_d,
                               my_team_kills=team_k[True], enemy_kills=team_k[False]))
    fr = pd.DataFrame([r for r in frame_rows if r["match_id"] == mid]).set_index("minute")
    gd = lambda mi: fr.gold_diff.get(mi)
    sum_rows.append(dict(match_id=mid, win=me["win"], duration_min=info["gameDuration"] / 60,
                         first_blood_team=fb_team, i_was_in_first_blood=fb_me,
                         first_tower_team=first_tower_team, my_first_death_min=my_first_death,
                         gold_diff_5=gd(5), gold_diff_10=gd(10), gold_diff_15=gd(15)))
pd.DataFrame(part_rows).to_csv(f"{out}/lol_participants.csv", index=False)
pd.DataFrame(frame_rows).to_csv(f"{out}/lol_timeline_minutes.csv", index=False)
s = base.merge(pd.DataFrame(sum_rows).drop(columns=["win", "duration_min"]), on="match_id")
s.to_csv(f"{out}/lol_match_summary.csv", index=False)
print(len(part_rows), len(frame_rows), len(s))
