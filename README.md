# Arb Dashboard

A locally-hosted web app that helps a small group find arbitrage betting opportunities across major US sportsbooks.

## Goals

- **Promo-boosted arbitrage (primary):** Apply profit boost tokens from two different sportsbooks to opposing sides of the same Over/Under total, turning two negative lines into two positive lines and guaranteeing profit.
- **Pure odds arbitrage (secondary):** Detect when the best available Over and Under odds across all books have implied probabilities summing to less than 100%.

## Supported Sportsbooks

FanDuel, DraftKings, Fanatics, Caesars, Bet365, theScore Bet

## Tech Stack

- **Backend:** Python 3.11+ with FastAPI
- **Frontend:** React 18 + Tailwind CSS
- **Database:** SQLite via SQLAlchemy
- **Odds Data:** [The Odds API](https://the-odds-api.com/) v4 (free tier — 500 calls/month)

## Project Structure

```
arb-dashboard/
├── backend/
│   ├── main.py               # FastAPI entrypoint
│   ├── config.py             # env vars, constants
│   ├── database.py           # SQLAlchemy setup
│   ├── models.py             # DB models
│   ├── routers/              # odds, promos, arb endpoints
│   ├── services/             # odds fetching, arb math, promo logic
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/            # Opportunities, OddsFeed, Promos
│   │   ├── components/       # cards, calculators, forms, nav
│   │   └── api/client.js     # axios wrapper
│   ├── package.json
│   └── tailwind.config.js
├── data/                     # SQLite DB created here at runtime
└── start.sh                  # runs backend + frontend together
```

## Getting Started

### Prerequisites

- Python 3.11+
- Node.js 18+

### Environment Setup

Create `backend/.env` with your Odds API key (get a free key at [the-odds-api.com](https://the-odds-api.com/) — 500 requests/month on the free tier):

```
ODDS_API_KEY=your_key_here
```

### Run the Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Run the Frontend

```bash
cd frontend
npm install
npm run dev
```

The frontend runs on `localhost:3000` and proxies `/api` requests to the backend on port 8000.

### Run Both

```bash
./start.sh
```

## Usage

1. **Add your promos** on the Promos page — enter your profit boosts for each sportsbook
2. **Refresh odds** — each refresh costs 1 API call per sport (e.g. "All" uses 3 calls)
3. **View opportunities** sorted by guaranteed profit %, filtered by sport and arb type
4. **Enter your budget** and read the calculated stake amounts for each side

## How It Works

A profit boost increases the payout on a bet. When you have boosts from two different sportsbooks, you can apply them to opposing sides of the same Over/Under total. Each boost raises its side's payout, which lowers the implied probability. If the combined implied probability of both boosted sides drops below 100%, you have a guaranteed profit — no matter which side wins. The app finds these opportunities automatically and calculates the optimal stake split.

## API Budget Tips

- Only refresh when you're actively looking for opportunities
- Selecting a single sport uses 1 API call; "All" uses 3 (one per sport)
- Check which sports actually have games today before refreshing all
- The remaining API call count is shown in the nav bar on every page
- Cached odds are always available even after your monthly quota runs out

## Testing

```bash
cd backend
pip install -r requirements.txt
python -m pytest tests/ -v
```

To run a specific test file:

```bash
python -m pytest tests/test_arb_calculator.py -v
```

## Pages

- **Opportunities** — Main dashboard showing detected arb opportunities with profit percentages, stake calculations, and budget input. Supports filtering by sport, arb type, and minimum profit.
- **Odds Feed** — Table view of current odds across all sportsbooks, with the best available lines highlighted.
- **Promos** — Manage promo inventory (boosts, free bets) per user and sportsbook. Expired promos are shown greyed out.
