import os
from dotenv import load_dotenv

load_dotenv()

ODDS_API_KEY = os.getenv("ODDS_API_KEY", "")
ODDS_API_BASE_URL = "https://api.the-odds-api.com/v4"

DATABASE_URL = "sqlite:///../data/arb.db"

BOOKMAKERS = {
    "fanduel": "FanDuel",
    "draftkings": "DraftKings",
    "fanatics": "Fanatics",
    "caesars": "Caesars",
    "bet365": "Bet365",
    "thescore_bet": "theScore Bet",
}
