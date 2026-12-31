# ===== Bot Settings =====
PREFIX = "/"
OWNER_IDS = ["61594044281962", "61594354239443"]   # Facebook UID
APPSTATE_FILE = "appstate.json"
BOT_NAME = "Ishu Bbz"

# Free LLM Settings (Read from .env)
import os
from dotenv import load_dotenv
load_dotenv()

LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_MODEL = os.getenv("LLM_MODEL", "llama-3.3-70b-versatile")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1")

# AI trigger settings
AI_ON_MENTION = True
AI_ON_REPLY = True

# Welcome/Leave texts
WELCOME_TEXT = "ᴡᴇʟᴄᴏᴍᴇ ᴛᴏ ᴏᴜʀ {group} {member}"
LEAVE_TEXT = "ᴛʜᴀɴᴋꜱ ꜰᴏʀ ʟᴇᴀᴠᴇ {member}"

# Commands
PAIR_ANIMATION = "assets/animation_gif.mp4"
SING_MAX_MB = 24