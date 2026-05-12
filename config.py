import os
from dotenv import load_dotenv

load_dotenv()

# ── WooCommerce ──────────────────────────────────────────────
WC_URL    = os.getenv("WC_URL", "https://he.seatifyai.com")
WC_KEY    = os.getenv("WC_KEY", "")
WC_SECRET = os.getenv("WC_SECRET", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

