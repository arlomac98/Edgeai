import json, os, urllib.request, urllib.parse
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

BASE = "https://live2sport.com/api/v1/matches"
SPORTS = ["soccer","basketball","tennis","cricket","hockey","baseball",
          "rugby_union","rugby_league","australian_football"]
TARGET_LOW, TARGET_HIGH = 1.80, 2.20
MIN_MODEL_PROB = 68.0
MAX_EVENTS_PER_SPORT = 100

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent":"EDGE-AI-personal-research/1.0"})
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))

def pct(v):
    try:
        x=float(v)
        return x if 0 < x <= 100 else None
    except (TypeError, ValueError):
        return None

def normalize(sport, raw):
    odds = raw.get("market_odds") or {}
    forecast = raw.get("forecast") or {}
    # The provider's forecast is a model signal, not an independently validated probability.
    p = pct(forecast.get("model_prob_pct"))
    pick = forecast.get("model_pick")
    price = None
    selection = None
    if pick and str(pick).lower() in ("home","home_win"):
        price, selection = odds.get("home"), raw.get("home_team")
    elif pick and str(pick).lower() in ("away","away_win"):
        price, selection = odds.get("away"), raw.get("away_team")
    elif pick and str(pick).lower() in ("draw","tie"):
        price, selection = odds.get("draw"), "Draw"
    # Some providers may express pick as a team name. Only accept exact team matches.
    elif pick and pick == raw.get("home_team"):
        price, selection = odds.get("home"), raw.get("home_team")
    elif pick and pick == raw.get("away_team"):
        price, selection = odds.get("away"), raw.get("away_team")
    try: price=float(price)
    except (TypeError,ValueError): price=None
    return {
        "sport":sport, "event":f"{raw.get('home_team','?')} vs {raw.get('away_team','?')}",
        "league":raw.get("league"), "kickoff_utc":raw.get("kickoff_utc"),
        "status":raw.get("status"), "home_team":raw.get("home_team"),
        "away_team":raw.get("away_team"), "market_odds":odds,
        "selection":selection, "odds":price, "model_prob_pct":p,
        "model_pick":pick, "source":"Live2Sport"
    }

def build_report(events):
    # Conservative gate: no selection until the feed provides a usable model pick,
    # a corresponding market price, a high probability, and a future prematch event.
    now=datetime.now(timezone.utc)
    candidates=[]
    for e in events:
        if e.get("status") not in ("prematch", None): continue
        if not e.get("selection") or not e.get("odds") or not e.get("model_prob_pct"): continue
        if e["odds"] <= 1.01 or e["model_prob_pct"] < MIN_MODEL_PROB: continue
        try:
            start=datetime.fromisoformat(e["kickoff_utc"].replace("Z","+00:00"))
            if start <= now: continue
        except Exception: continue
        candidates.append(e)
    # Don't pretend two events are independent or fabricate multi-leg probabilities.
    # Current free feed lacks enough independent validation, so this build reports
    # ranked candidates but deliberately does not publish a "best bet".
    candidates.sort(key=lambda x:(-x["model_prob_pct"], x["odds"]))
    if not candidates:
        return {"decision":"NO BET TODAY","summary":"No upcoming candidate met the minimum feed checks. No selection has been verified against Sportsbet.","reason":"Insufficient verified evidence: no suitable upcoming feed candidate passed the basic price and model checks.","legs":[]}
    preview=[]
    for e in candidates[:8]:
        preview.append({
            "sport":e["sport"],"event":e["event"],"selection":e["selection"],
            "odds":e["odds"],"model_prob_pct":round(e["model_prob_pct"],1),
            "why":"Ranked by the provider's model probability and available market price only. This is a lead for further research, not a recommendation or verified Sportsbet quote."
        })
    return {
      "decision":"RESEARCH CANDIDATES — NO MULTI VERIFIED",
      "summary":"The feed returned candidates, but this version does not have independent form, confirmed team news, race-form coverage or verified Sportsbet prices. It will not label a multi the safest of the day.",
      "reason":"Candidates need manual Sportsbet price confirmation and independent research before any multi can be considered.",
      "legs":[], "candidate_watchlist":preview
    }

def main():
    # Scheduled workflow runs at two UTC times to account for Sydney daylight saving.
    # Only publish at 06:00 Sydney time; manual workflow_dispatch can run any time.
    now_local = datetime.now(ZoneInfo("Australia/Sydney"))
    if os.getenv("GITHUB_EVENT_NAME") == "schedule" and now_local.hour != 6:
        print(f"Skipping scheduled run at {now_local.isoformat()}; waiting for 06:00 Sydney time.")
        return
    all_events=[]
    errors=[]
    for sport in SPORTS:
        try:
            params=urllib.parse.urlencode({"sport":sport,"status":"prematch","limit":MAX_EVENTS_PER_SPORT})
            data=get_json(BASE+"?"+params)
            for raw in data.get("matches",[]):
                all_events.append(normalize(sport,raw))
        except Exception as ex:
            errors.append({"sport":sport,"error":str(ex)[:180]})
    report=build_report(all_events)
    now=datetime.now(ZoneInfo("Australia/Sydney"))
    output={
      "generated_at":now.isoformat(timespec="seconds"),
      "provider":"Live2Sport public API",
      "sports_scanned":SPORTS,
      "event_count":len(all_events),
      "events":all_events,
      "daily_report":report,
      "errors":errors,
      "limitations":[
        "Feed prices are aggregated indicative prices, not verified Sportsbet quotes.",
        "This version does not independently verify injuries, confirmed line-ups or long-term form.",
        "Horse and greyhound racing are not included in this feed scan.",
        "A multi near 2.00 is not automatically low risk; combined probabilities require dependence analysis."
      ]
    }
    os.makedirs("data",exist_ok=True)
    with open("data/latest_scan.json","w",encoding="utf-8") as f:
        json.dump(output,f,ensure_ascii=False,indent=2)
    print(f"EDGE AI: {len(all_events)} fixtures; {len(errors)} feed errors; {report['decision']}")

if __name__=="__main__":
    main()
