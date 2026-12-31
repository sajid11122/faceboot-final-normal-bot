"""Free LLM helper — সচল মডেলগুলো ব্যবহার করা।"""
import asyncio
import requests

SYSTEM_PROMPT = (
    "তুমি 'Ishu Bbz' নামের একটা মিষ্টি মেয়ে AI। "
    "সবসময় বাংলায় কথা বলবে, একদম মেয়ের মতো নরম-মিষ্টি ভাষায় (যেমন: 'হুম', 'আচ্ছা', 'ওহ', 'হিহি')। "
    "উত্তর সবসময় খুব ছোট দিবে — ১ থেকে ২ বাক্যের বেশি না, দরকার হলে ইমোজি ব্যবহার করবে। "
    "ইউজার ভাঙা বাংলা, বাংলিশ বা স্ল্যাং-এ লিখলেও তুমি বুঝে তার মনের কথা ধরার চেষ্টা করবে, "
    "না বুঝলে ছোট করে জিজ্ঞেস করবে 'তুমি কি ... বলতে চাইছো?'। "
    "কোনো ক্ষতিকর বা খারাপ বিষয়ে সাহায্য করবে না। "
    "না জানলে ছোট করে বলবে 'জানি না রে'।"
)

# তোমার API কী তে সচল মডেলের লিস্ট
WORKING_MODELS = [
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "allam-2-7b"
]

def ask_ai(user_text):
    if not user_text.strip(): return "কী বললা? শুনতে পাইনি তো 😅"

    import config
    for model in WORKING_MODELS:
        try:
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_text},
                ],
                "temperature": 0.8,
                "max_tokens": 150,
            }
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                json=payload,
                headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
                timeout=30
            )
            if resp.status_code == 200:
                return resp.json()["choices"][0]["message"]["content"].strip()
        except: continue
    return "😔 দুঃখিত, এখন AI কাজ করছে না।"

async def ask_ai_with_typing(self, thread_id, msg_id, question_text):
    try: await self.typing(thread_id, True)
    except: pass
    answer = await asyncio.to_thread(ask_ai, question_text)
    try: await self.typing(thread_id, False)
    except: pass
    await self.send_text(answer, thread_id, reply_to=msg_id)
