import base64, os, re, time
from dotenv import load_dotenv

"""
    Check the expiration time of the Algolia API key.
    The API key is temporary and expires after a certain period of time, roughly an hour.
"""

load_dotenv()
raw = base64.b64decode(os.environ["ALGOLIA_API_KEY"] + "==").decode("utf-8", errors="ignore")
m = re.search(r"validUntil=(\d+)", raw)
left = int(m.group(1)) - time.time()
print(f"Secondi alla scadenza: {left:.0f} ({left/60:.1f} minuti)")
