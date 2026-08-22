import os

from dotenv import load_dotenv

load_dotenv()

ALPHAVANTAGE_API_KEY: str = os.environ.get('ALPHAVANTAGE_API_KEY', '')

if not ALPHAVANTAGE_API_KEY:
    raise RuntimeError(
        'ALPHAVANTAGE_API_KEY is not set. Copy .env.example to .env '
        'and fill in your key.'
    )
