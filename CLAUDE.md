# Arb Dashboard — Claude Code Master Context

## What This Project Is
A locally-hosted web app that helps a small group (2-5 people) find arbitrage 
betting opportunities across FanDuel, DraftKings, Fanatics, Caesars, Bet365, 
and theScore Bet. 

The primary use case is **promo-boosted arbitrage**: applying profit boost tokens 
from two different sportsbooks to opposing sides of the same Over/Under total, 
turning two negative lines into two positive lines and guaranteeing profit.

Secondary use case: pure odds arbitrage (implied probability sum < 100%).

## Tech Stack
- **Backend:** Python 3.11+ with FastAPI
- **Frontend:** React 18 + Tailwind CSS (single repo, served by FastAPI in prod)
- **Database:** SQLite via SQLAlchemy (file: `data/arb.db`)
- **Odds Data:** The Odds API v4 (free tier — 500 calls/month, treat as precious)
- **Package manager:** pip + requirements.txt (backend), npm (frontend)

## Project Structure
```
arb-dashboard/
├── CLAUDE.md
├── README.md
├── start.sh                  # single command to run everything
├── backend/
│   ├── main.py               # FastAPI app entrypoint
│   ├── config.py             # env vars, constants
│   ├── database.py           # SQLAlchemy setup
│   ├── models.py             # DB models
│   ├── routers/
│   │   ├── odds.py           # odds fetch + cache endpoints
│   │   ├── promos.py         # promo CRUD endpoints
│   │   └── arb.py            # arb calculation endpoints
│   ├── services/
│   │   ├── odds_service.py   # calls The Odds API, caches result
│   │   ├── arb_calculator.py # core arb + stake math
│   │   └── promo_service.py  # promo storage + retrieval
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── pages/
│   │   │   ├── Opportunities.jsx   # main dashboard view
│   │   │   ├── OddsFeed.jsx        # raw odds grid
│   │   │   └── Promos.jsx          # promo inventory manager
│   │   ├── components/
│   │   │   ├── OpportunityCard.jsx
│   │   │   ├── StakeCalculator.jsx
│   │   │   ├── PromoForm.jsx
│   │   │   └── NavBar.jsx
│   │   └── api/
│   │       └── client.js           # axios wrapper for backend
│   ├── package.json
│   └── tailwind.config.js
└── data/
    └── .gitkeep                    # SQLite db created here at runtime
```

## Core Business Logic (read carefully before touching arb_calculator.py)

### American Odds Conversion
```
If odds > 0:  decimal = (odds / 100) + 1
If odds < 0:  decimal = (100 / abs(odds)) + 1
Implied probability = 1 / decimal
```

### Applying a Profit Boost
A profit boost increases the PAYOUT, not the odds directly.
```
boosted_payout = original_payout * (1 + boost_pct/100)
boosted_decimal = boosted_payout / stake  (where stake = 1)
boosted_decimal = original_decimal * (1 + boost_pct/100)
boosted_american = convert_decimal_to_american(boosted_decimal)
```

### Promo-Boosted Arb Detection
For a given Over/Under total:
1. Fetch the Over odds from Book A and Under odds from Book B
2. Apply Book A's available boost to the Over; apply Book B's available boost to the Under
3. Convert both boosted lines to implied probability
4. If sum of implied probabilities < 1.0 → arb exists
5. Guaranteed profit % = (1 - sum_of_implied_probs) * 100

### Optimal Stake Calculation
To guarantee equal profit regardless of outcome:
```
stake_a / stake_b = decimal_b / decimal_a
total_budget = stake_a + stake_b
stake_a = total_budget * (decimal_b / (decimal_a + decimal_b))
stake_b = total_budget * (decimal_a / (decimal_a + decimal_b))
guaranteed_profit = (stake_a * decimal_a) - total_budget
```
The UI should let the user input their total budget and display both stake amounts.

### Pure Odds Arb Detection
Compare best available Over odds across all 6 books vs best available Under odds.
If implied_prob(best_over) + implied_prob(best_under) < 1.0 → pure arb exists.

## The Odds API Integration

**Base URL:** `https://api.the-odds-api.com/v4`
**Key endpoints used:**
- `GET /sports/basketball_nba/odds` — NBA totals
- `GET /sports/baseball_mlb/odds` — MLB totals
- `GET /sports/basketball_ncaab/odds` — NCAAB totals

**Required query params:**
```
apiKey={ODDS_API_KEY}
regions=us
markets=totals
bookmakers=fanduel,draftkings,fanatics,caesars,bet365,thescore_bet
oddsFormat=american
```

**CRITICAL — Treat API calls as precious:**
- Always check SQLite cache before calling the API
- Cache responses with a timestamp
- Only call the API when user explicitly clicks "Refresh Odds"
- After every API call, read and store the `x-requests-remaining` header
- Display remaining API calls in the UI at all times
- Never call the API on a schedule or automatically

**Books mapping (API key → display name):**
```
fanduel       → FanDuel
draftkings    → DraftKings  
fanatics      → Fanatics
caesars       → Caesars
bet365        → Bet365
thescore_bet  → theScore Bet
```
Note: Confirm theScore Bet's exact API key string against live API docs — it may 
differ. Fall back to displaying "Not available" if a book isn't in the response.

## Database Schema

### odds_cache
```
id, sport, market, raw_json, fetched_at, requests_remaining
```

### promos
```
id, user_name, book, promo_type (boost_pct | free_bet), 
boost_pct (nullable), free_bet_amount (nullable),
sport_restriction (nullable), market_restriction (nullable),
max_bet (nullable), expiry_date (nullable), created_at, notes
```

### arb_log
```
id, detected_at, arb_type (pure | promo_boost), sport, event, 
market, book_a, book_b, side_a, side_b, original_odds_a, 
original_odds_b, effective_odds_a, effective_odds_b, 
profit_pct, recommended_stake_a, recommended_stake_b, total_budget
```

## UI Requirements

### Opportunities Page (default view)
- Top bar: API calls remaining (e.g. "487 / 500 remaining"), last refresh time, 
  "Refresh Odds" button
- Filter bar: Sport selector (NBA / MLB / NCAAB / All), Arb type (Promo Boost / Pure / Both),
  Min profit % slider
- Opportunity cards showing:
  - Event name + start time
  - Market (e.g. "Total Points — Over/Under 224.5")
  - Book A | Side | Original odds → Boosted odds (with promo label)
  - Book B | Side | Original odds → Boosted odds (with promo label)
  - **Guaranteed profit %** (large, colored: green >3%, yellow 1-3%)
  - Budget input field + auto-calculated Stake A / Stake B
- If no promos entered yet, show a prompt: "Add your promos to unlock 
  promo-boost arb detection →"

### Odds Feed Page  
- Simple table: Event rows × Book columns
- Cells show Over / Under for that book
- Highlight best available line per side in green
- Shows "N/A" if book doesn't have that game

### Promos Page
- Form to add a promo: select user, book, type, boost %, max bet, expiry, 
  sport restriction, notes
- Table of all active promos (filter by user, by book)
- Delete button per promo
- Expired promos shown in grey with strikethrough

## Environment Variables (.env in backend/)
```
ODDS_API_KEY=your_key_here
```
Never commit .env. Add to .gitignore.

## Running Locally
```bash
# Backend
cd backend && pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# Frontend  
cd frontend && npm install && npm run dev
# Runs on localhost:3000, proxies /api to :8000
```

start.sh should run both concurrently.

## Do Nots
- Do NOT add any automatic/scheduled API polling. Manual refresh only.
- Do NOT store API keys in frontend code or commit them anywhere.
- Do NOT add authentication — this is a trusted local network tool.
- Do NOT over-engineer. No Redis, no Celery, no Docker unless asked.
- Do NOT call the API for all sports in one refresh if only some have
  games today — check first.
```
