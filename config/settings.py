import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
META_ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN", "")
INSTAGRAM_ACCOUNT_ID = os.getenv("INSTAGRAM_BUSINESS_ACCOUNT_ID", "")

POST_HOUR = int(os.getenv("POST_HOUR", "10"))
POST_DAYS = [int(d) for d in os.getenv("POST_DAYS", "1,3,5").split(",")]
CONTENT_LANGUAGE = os.getenv("CONTENT_LANGUAGE", "pt")

SLIDE_SIZE = (1080, 1080)
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "output")
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "contentmachine.db")

os.makedirs(OUTPUT_DIR, exist_ok=True)
