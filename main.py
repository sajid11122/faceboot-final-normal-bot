"""Welcome + Pair + Sing + Ping bot — fbchat-muqit 1.2.2 (async) API দিয়ে লেখা।"""
import asyncio, glob, os, platform, random, sys, tempfile, time

# Windows-এ ProactorEventLoop MQTT (paho) সাপোর্ট করে না — Selector loop লাগবে
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
import psutil
import yt_dlp
from fbchat_muqit import Client, EventType
from fbchat_muqit.models import Mentions
from config import (
    WELCOME_TEXT, LEAVE_TEXT, PREFIX, PAIR_ANIMATION, SING_MAX_MB, APPSTATE_FILE,
    LLM_API_KEY, LLM_MODEL, LLM_BASE_URL, AI_ON_MENTION, AI_ON_REPLY,
)
from ai import ask_ai
from cards import pair_card, ping_frames, save_ping_gif

BASE = os.path.dirname(os.path.abspath(__file__))
START = time.time()


def _gender(user):
    g = (getattr(user, "gender", "") or "").lower()
    if g.startswith("f"):
        return "f"
    if g.startswith("m"):
        return "m"
    return ""


class WelcomeBot(Client):
    # ---------- helpers ----------
    async def get_users(self, ids):
        return await self.fetch_user_info(*ids)           # dict: id -> User

    async def get_group_members(self, thread_id):
        info = await self.fetch_thread_info([thread_id])
        return list(info[0].all_participants)

    async def send_text(self, text, thread_id, mention_users=None, files=None, reply_to=None):
        mentions = None
        if mention_users:
            pairs = [(u.id, u.name) for u in mention_users]
            mentions = Mentions.from_text(text, pairs).users
        return await self.send_message(
            text, thread_id, file_path=files,
            mentions=mentions, reply_to_message=reply_to,
        )

    # ---------- events ----------
    async def on_listening(self):
        print(f"[{'Ishu Bbz'}] চালু হয়েছে ✅  uid={self.uid}")

    async def on_participant_joined(self, event_data):
        thread_id = event_data.messageMetadata.thread_id
        group = (await self.fetch_thread_info([thread_id]))[0].name or "আমাদের গ্রুপ"
        users = await self.get_users([p.user_id for p in event_data.added_participants])
        for p in event_data.added_participants:
            u = users.get(p.user_id)
            if not u:
                continue
            text = WELCOME_TEXT.format(group=group, member=f"@{u.name}")
            await self.send_text(text, thread_id, mention_users=[u])

    async def on_participant_left(self, event_data):
        thread_id = event_data.messageMetadata.thread_id
        users = await self.get_users([event_data.left_participant])
        u = users.get(event_data.left_participant)
        if not u or u.id == self.uid:
            return
        text = LEAVE_TEXT.format(member=f"@{u.name}")
        await self.send_text(text, thread_id, mention_users=[u])

    async def on_message(self, event_data):
        text = (event_data.text or "").strip()
        if event_data.sender_id == self.uid:
            return
        thread_id, msg_id, sender = event_data.thread_id, event_data.id, event_data.sender_id

        # কমান্ড আগে চলে (বটের নিজের কাজ) — AI নয়
        if text.startswith(PREFIX):
            parts = text[len(PREFIX):].split()
            if not parts:
                return
            cmd, args = parts[0].lower(), parts[1:]
            try:
                if cmd == "help":
                    await self.cmd_help(thread_id, msg_id)
                elif cmd == "ping":
                    await self.cmd_ping(thread_id, msg_id)
                elif cmd == "pair":
                    await self.cmd_pair(thread_id, msg_id, sender, event_data.mentions)
                elif cmd == "sing":
                    await self.cmd_sing(thread_id, msg_id, " ".join(args))
                # বাকি সব কমান্ড বাতিল — কিছু করে না
            except Exception as e:
                print("command error:", cmd, e)
            return

        # AI: বটকে @mention করলে বা বটের মেসেজের reply দিলে স্মার্ট উত্তর
        if text and await self.should_ai_reply(event_data):
            await self.cmd_ai(thread_id, msg_id, text)

    async def should_ai_reply(self, event_data):
        """বটকে mention বা বটের মেসেজের reply? True/Fals।"""
        for m in (event_data.mentions or []):
            if m.user_id == self.uid and AI_ON_MENTION:
                return True
        replied = getattr(event_data, "replied_to_message", None)
        if replied is not None and getattr(replied, "sender_id", None) == self.uid and AI_ON_REPLY:
            return True
        return False

    async def cmd_ai(self, thread_id, msg_id, question):
        """Free LLM-কে জিজ্ঞেস করে উত্তর পাঠায় (typing indicator সহ)।
        .env-এ LLM_PROVIDER=groq থাকলে Groq API ব্যবহার করবে।"""
        try:
            await self.typing(thread_id, True)
        except Exception:
            pass
        try:
            answer = await asyncio.to_thread(ask_ai, question)
        finally:
            try:
                await self.typing(thread_id, False)
            except Exception:
                pass
        await self.send_text(answer, thread_id, reply_to=msg_id)

    # ---------- commands ----------
    async def cmd_ping(self, thread_id, msg_id):
        vm = psutil.virtual_memory()
        up = int(time.time() - START)
        h, r = divmod(up, 3600)
        m, sec = divmod(r, 60)
        lines = [
            ("CPU cores", str(psutil.cpu_count())),
            ("RAM", f"{vm.used // 2**20} / {vm.total // 2**20} MB"),
            ("Python", platform.python_version()),
            ("Uptime", f"{h}h {m}m {sec}s"),
        ]
        # OS দেখানো হবে না। CPU/RAM প্রতি ফ্রেমে নতুন করে মাপা হচ্ছে
        def sample():
            return psutil.cpu_percent(interval=0.1), vm.percent, lines
        frames = ping_frames(sample, frames=12)
        path = os.path.join(tempfile.gettempdir(), "ping.gif")
        save_ping_gif(frames, path)
        await self.send_message(None, thread_id, file_path=[path])

    async def cmd_help(self, thread_id, msg_id):
        text = ("📜 COMMANDS\n"
                "/pair — random ছেলে-মেয়ে জুটি\n"
                "/pair @নাম — মেনশন করা মানুষের সাথে জুটি\n"
                "/sing <নাম> — গানের অডিও\n"
                "/ping — সার্ভার স্ট্যাটাস\n"
                "/help — এই লিস্ট")
        await self.send_text(text, thread_id, reply_to=msg_id)

    async def cmd_pair(self, thread_id, msg_id, sender_id, mentions):
        me_u = (await self.get_users([sender_id])).get(sender_id)
        my_g = _gender(me_u)
        if mentions and mentions[0].user_id != self.uid:
            tid = mentions[0].user_id
            target = (await self.get_users([tid])).get(tid)
        else:
            members = await self.get_group_members(thread_id)
            pool = [u for u in members if u.id not in (sender_id, self.uid)]
            # শুধু ছেলে-মেয়ে জুটি: উল্টো লিঙ্গের মেম্বার
            pool = [u for u in pool if my_g and _gender(u) and _gender(u) != my_g]
            target = random.choice(pool) if pool else None
        if target is None:
            return await self.send_text("Opposite gender কাউকে পাওয়া যায়নি।", thread_id, reply_to=msg_id)
        tg = _gender(target)
        if not my_g or not tg or my_g == tg:
            return await self.send_text("শুধু ছেলে-মেয়ের জুটি হয় 💘", thread_id, reply_to=msg_id)

        percent = random.randint(60, 100)
        boy, girl = (me_u, target) if my_g == "m" else (target, me_u)
        path = os.path.join(tempfile.gettempdir(), f"pair_{sender_id}.png")
        pair_card(str(boy.image or ""), str(girl.image or ""), boy.name, girl.name, percent, path)
        text = f"💘 {boy.name} ❤️ {girl.name}\nLove match: {percent}% — Perfect pair!"
        await self.send_text(text, thread_id, mention_users=[boy, girl], files=[path], reply_to=msg_id)
        anim = os.path.join(BASE, PAIR_ANIMATION)
        if os.path.exists(anim):
            await self.send_message(None, thread_id, file_path=[anim])

    async def cmd_sing(self, thread_id, msg_id, query):
        if not query:
            return await self.send_text("গানের নাম দাও। যেমন: /sing tumi ache", thread_id, reply_to=msg_id)
        await self.react("⏳", msg_id, thread_id)
        out = tempfile.mkdtemp()
        opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(out, "song.%(ext)s"),
            "noplaylist": True, "quiet": True,
            "max_filesize": SING_MAX_MB * 1024 * 1024,
            "default_search": "ytsearch1",
            "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}],
        }
        try:
            await asyncio.to_thread(lambda: yt_dlp.YoutubeDL(opts).download([query]))
            files = glob.glob(os.path.join(out, "song.*"))
            if not files:
                raise RuntimeError("file not found")
            await self.send_message(None, thread_id, file_path=[files[0]])   # শুধু অডিও
            await self.react("✅", msg_id, thread_id)
        except Exception as e:
            print("sing error:", e)
            await self.react("❌", msg_id, thread_id)


async def main():
    async with WelcomeBot(os.path.join(BASE, APPSTATE_FILE), log_level="INFO") as bot:
        await bot.listen()


if __name__ == "__main__":
    asyncio.run(main())
