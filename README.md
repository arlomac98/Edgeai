# EDGE AI — personal sports research prototype

## Install
1. Keep `index.html` in the repository root.
2. Add `research.py` to the root.
3. Add `.github/workflows/daily-research.yml`.
4. Add `data/.gitkeep` (or let the workflow create `data/latest_scan.json`).
5. In GitHub: Settings → Pages → Deploy from a branch → `main` → `/ (root)`.
6. In GitHub: Actions → allow workflows if prompted, then run **EDGE AI daily research** manually once.

## Data
The first adapter uses Live2Sport's public personal-use API:
https://live2sport.com/sports-api.php
It provides fixtures, aggregated market odds and a provider model forecast for supported sports. It is not an official Sportsbet feed.

## Important limitations
- The engine currently publishes a candidate watchlist, not an automatically recommended multi.
- It deliberately refuses to call a multi "safe" or verified. It does not have independently checked form, confirmed line-ups, injury news, horse-racing form, or Sportsbet-specific current prices.
- Racing coverage and reliable alternative markets need a separate provider. Do not scrape Sportsbet or store Sportsbet credentials.
- Free feeds have coverage, freshness and licensing limits. Check each provider's terms.
- Never commit API keys. Use GitHub Actions Secrets if a future provider requires a key.
- A scheduled GitHub Actions run is best-effort, not guaranteed to run at an exact minute.
- GitHub Pages sites are public. Do not put private information in this repository.

## How the current engine behaves
It scans soccer, basketball, tennis, cricket, hockey, baseball, rugby union, rugby league and Australian football. It publishes a NO BET / research-candidates state unless evidence is strong enough for the conservative rules. It does not place bets.
