#!/usr/bin/env python3
# ════════════════════════════════════════════════════════════════════
#   DEV PREMIUM HOSTER + USERBOT CORE V3 — MERGED SINGLE FILE
#   By Dev — Powered By TECH ZONE — All rights reserved
# ════════════════════════════════════════════════════════════════════
#
#  HOW TO RUN:
#    Hoster bot  →  python dev_userbot_hoster_fixed.py
#    Userbot     →  python dev_userbot_hoster_fixed.py --userbot   (called by hoster)
#
#  REQUIRED ENV VARS (hoster mode):
#    BOT_TOKEN, OWNER_ID, TELEGRAM_API_ID, TELEGRAM_API_HASH
#    SUPPORT_USERNAME     (e.g. @Dev)
#    MAX_USERBOTS         (optional, default 50)
#    PORT                 (optional, default 8080 — Keep-Alive HTTP server)
#    KEEP_ALIVE_URL       (optional, public URL for UptimeRobot & self-ping)
#    KEEP_ALIVE_INTERVAL  (optional, seconds between dummy pings, default 240)
#
#  The hoster spawns userbot subprocesses of this same file automatically.
#  No manual --userbot flag needed — just set env vars and run.
# ════════════════════════════════════════════════════════════════════

import sys as _sys
import os as _os

# Force UTF-8 stdout/stderr for Windows console and subprocess log files
if _sys.platform == "win32":
    try:
        import io as _io
        if hasattr(_sys.stdout, "reconfigure"):
            _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(_sys.stderr, "reconfigure"):
            _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

_IS_USERBOT = "--userbot" in _sys.argv or _os.environ.get("USERBOT_MODE") == "1"

if _IS_USERBOT:
    #BY DEV — ADVANCED V2 (500+ COMMANDS)
    # Modified for Dev Premium Hoster — reads credentials from ENV

    # ────────────────────────────────────────────────
    #                 STANDARD LIB
    # ────────────────────────────────────────────────
    import asyncio
    import os
    import time
    import json
    import random
    import logging
    import traceback
    import re
    import hashlib
    import base64
    import uuid
    import string
    import math
    from typing import Dict, Set, Optional
    from io import BytesIO
    from datetime import datetime

    # ────────────────────────────────────────────────
    #                 THIRD PARTY
    # ────────────────────────────────────────────────
    import requests
    import qrcode
    from gtts import gTTS
    import yt_dlp

    # ────────────────────────────────────────────────
    #                 TELETHON
    # ────────────────────────────────────────────────
    from telethon import TelegramClient, events, functions, types
    from telethon.sessions import StringSession
    from telethon.errors import FloodWaitError, RPCError

    # ────────────────────────────────────────────────
    #                 BASIC PATH SETUP
    # ────────────────────────────────────────────────
    BASE_DIR = os.getcwd()
    DOWNLOAD_PATH = os.path.join(BASE_DIR, "downloads")
    os.makedirs(DOWNLOAD_PATH, exist_ok=True)
    TEMP_PATH = os.path.join(BASE_DIR, "temp")
    os.makedirs(TEMP_PATH, exist_ok=True)

    # ────────────────────────────────────────────────
    #        USERBOT CONFIG — read from environment
    # ────────────────────────────────────────────────
    _api_id_raw = os.environ.get("API_ID", "")
    _api_hash_raw = os.environ.get("API_HASH", "")
    _session_str = os.environ.get("SESSION_STRING", "")

    if not _api_id_raw or not _api_hash_raw or not _session_str:
        raise RuntimeError(
            "Missing required env vars: API_ID, API_HASH, SESSION_STRING"
        )

    API_ID = int(_api_id_raw)
    API_HASH = _api_hash_raw
    # OWNER_ID is set at startup to me.id (the actual logged-in account)
    OWNER_ID: int = 0
    OWNERS_FILE = os.path.join(os.getcwd(), "dev_owners.json")
    PREFIX_FILE = os.path.join(os.getcwd(), "dev_prefixes.json")
    GLOBAL_OWNERS: Set[int] = set()
    _owners_mtime: float = -1.0
    _prefixes_mtime: float = -1.0

    # ── SAFE LIST (raid exclusion) ────────────────────────────────────────
    # PROTECTED_IDS = IDs that can NEVER be targeted by raid/mute/attack
    # commands. Includes the hoster-bot owner's Telegram ID automatically.
    _protected_raw = os.environ.get("USERBOT_OWNER_ID", "")
    PROTECTED_IDS: Set[int] = set()
    for _pid in _protected_raw.replace(",", " ").split():
        try: PROTECTED_IDS.add(int(_pid))
        except: pass
    # Also add any extra IDs from EXTRA_PROTECTED env var (comma/space separated)
    for _pid in os.environ.get("EXTRA_PROTECTED", "").replace(",", " ").split():
        try: PROTECTED_IDS.add(int(_pid))
        except: pass

    # ── SELF PROTECTION (protect yourself FROM someone) ───────────────────
    # ENEMY_IDS = People whose messages get auto-deleted when they message you.
    # Add with .protect, remove with .unprotect. Opposite of PROTECTED_IDS.
    ENEMY_IDS: Set[int] = set()

    bot = TelegramClient(
        StringSession(_session_str), API_ID, API_HASH,
        auto_reconnect=True, connection_retries=10, retry_delay=3
    )

    # ────────────────────────────────────────────────
    #                 STORAGE FILES
    # ────────────────────────────────────────────────
    ADMINS_FILE = "admins.json"
    NOTES_FILE = "notes.json"
    BANNER_FILE = "banner_msg_id.txt"
    SPAM_TEXTS_FILE = "spam_texts.json"
    WARNS_FILE = "warns.json"

    # ────────────────────────────────────────────────
    #                 CLONE ENGINE STATE
    # ────────────────────────────────────────────────
    CLONE_ACTIVE: bool = False
    LAST_CLONE_ID: Optional[int] = None
    CLONE_DATA: Dict[str, Optional[object]] = {
        "name": None, "username": None, "bio": None, "photo_bytes": None,
    }

    # ────────────────────────────────────────────────
    #                 RUNTIME STATE
    # ────────────────────────────────────────────────
    admins: Set[int] = set()
    notes: Dict[int, str] = {}
    warns: Dict[int, int] = {}

    menu_banner_msg: Optional[tuple] = None
    auto_react_emoji: Optional[str] = None

    # .reaction — per-user auto-react  {user_id: [emoji, emoji, ...]}
    _reaction_targets: Dict[int, list] = {}

    muted_users: Set[int] = set()
    global_muted: Set[int] = set()

    reply_users: Set[int] = set()
    rr_users: Set[int] = set()
    flag_users: Set[int] = set()
    hrr_users: Set[int] = set()
    replygod_users: Set[int] = set()
    replydev_users: Dict[int, Dict[str, object]] = {}
    rspam_users: Dict[int, Dict[str, object]] = {}   # reply+spam mode

    # ─── NEW RAID STATE ───
    attack_users: Set[int] = set()
    roast_users: Set[int] = set()
    diss_users: Set[int] = set()
    war_users: Set[int] = set()
    savage_users: Set[int] = set()
    ultra_users: Set[int] = set()
    godwar_users: Set[int] = set()
    combo_users: Set[int] = set()
    troll_users: Set[int] = set()
    shame_users: Set[int] = set()
    fire_users: Set[int] = set()
    devil_users: Set[int] = set()
    karma_users: Set[int] = set()
    ghost_users: Set[int] = set()
    legend_users: Set[int] = set()
    doom_users: Set[int] = set()

    spray_tasks: Dict[int, asyncio.Task] = {}
    spam_texts: list = []
    watch_spam: Dict[tuple, Dict] = {}

    antidel_enabled: bool = False
    antidel_cache: Dict[int, Dict] = {}

    group_locks: Set[int] = set()

    # ── FULL PROTECTION SYSTEM ───────────────────────────────────────────
    # full_protect  → detect .commands replying to owner's msg → auto-delete + block
    # shield_all    → delete ALL .commands from everyone in every chat
    # auto_retaliate→ attackers get auto-added to ENEMY_IDS + global_muted
    full_protect: bool = False
    shield_all: bool = False
    auto_retaliate: bool = True      # ON by default — always retaliate

    # ── GOD-LEVEL FEATURE STATE ──────────────────────────────────────────
    stealth_muted: Set[int] = set()          # shadow ban — victim ko pata nahi chalta
    stalk_users: Set[int] = set()            # inke online aane pe alert
    stalk_last_seen: Dict[int, float] = {}   # last online timestamp cache
    kalert_keywords: Dict[str, str] = {}     # keyword → label (keyword alert)
    cycle_tasks: Dict[str, asyncio.Task] = {}# name/bio cycling tasks
    sched_tasks: Dict[str, asyncio.Task] = {}# scheduled command tasks
    auto_rejoin_chats: Dict[int, str] = {}   # chat_id → invite_link
    auto_rejoin_enabled: bool = False
    ghost_mode: bool = False                 # invisible mode
    CLUSTER_FILE = os.path.join(os.getcwd(), "dev_cluster.json")
    _last_cluster_time: float = 0.0

    # ── SELF-HEALING SYSTEM STATE ─────────────────────────────────
    _heal_errors: Dict[str, int]  = {}       # error type → count (reset every minute)
    _heal_fix_log: list           = []       # last 20 auto-fixes (timestamped)
    _heal_attacks_paused: bool    = False    # True when attacks auto-slowed
    _heal_restart_attempts: Dict  = {}       # uid_slot → attempt count (userbot restart tracking)
    _heal_autofix_enabled: bool   = True     # can be toggled with .autofix off
    _heal_connection_fails: int   = 0        # consecutive Telegram ping failures

    # ── UNIQUE / WORLD-FIRST FEATURE STATE ───────────────────────────────
    symbiote_chats: Set[int]  = set()        # chats where symbiote mode is ON
    haunt_users: Set[int]     = set()        # users to haunt (react+reply every msg)
    god_mode_active: bool     = False        # all shields + all attacks combined
    darkarts_running: Set[int]= set()        # target IDs with active dark arts
    pestilence_tasks: Dict[int, asyncio.Task] = {}  # active pestilence per chat

    # Zalgo combining chars for .voodoo
    _ZALGO_UP = ['\u0300','\u0301','\u0302','\u0303','\u0304','\u0305','\u0306',
                 '\u0307','\u0308','\u0309','\u030a','\u030b','\u030c','\u030d',
                 '\u030e','\u030f','\u0310','\u0311','\u0312','\u033d','\u033e',
                 '\u033f','\u0340','\u0341','\u0342','\u0343','\u0344','\u034a',
                 '\u034b','\u034c','\u0350','\u0351','\u0352','\u0357','\u035b']
    _ZALGO_DN = ['\u0316','\u0317','\u0318','\u0319','\u031c','\u031d','\u031e',
                 '\u031f','\u0320','\u0321','\u0322','\u0323','\u0324','\u0325',
                 '\u0326','\u0327','\u0328','\u0329','\u032a','\u032b','\u032c',
                 '\u032d','\u032e','\u032f','\u0330','\u0331','\u0332','\u0333',
                 '\u0339','\u033a','\u033b','\u033c','\u0345','\u0347','\u0348',
                 '\u0349','\u034d','\u034e','\u0353','\u0354','\u0355','\u0356']

    def _make_zalgo(txt, intensity=8):
        out = []
        for ch in txt[:40]:
            out.append(ch)
            for _ in range(intensity):
                out.append(random.choice(_ZALGO_UP))
            for _ in range(intensity):
                out.append(random.choice(_ZALGO_DN))
        return ''.join(out)

    # Dark arts — 5-step escalating psychological warfare scripts
    _DARK_ARTS = [
        "𝙩𝙪𝙟𝙝𝙚 𝙥𝙖𝙩𝙖 𝙗𝙝𝙞 𝙣𝙖𝙝𝙞 𝙢𝙖𝙞𝙣 𝙠𝙖𝙗 𝙨𝙚 𝙙𝙚𝙠𝙝 𝙧𝙖𝙝𝙖 𝙝𝙤𝙤𝙣 𝙩𝙪𝙟𝙝𝙚... 👁️",
        "𝒉𝒂𝒓 𝒃𝒂𝒂𝒓 𝒋𝒂𝒃 𝒕𝒖 𝒔𝒐𝒄𝒉𝒕𝒂 𝒉𝒂𝒊 𝒌𝒊 𝒕𝒖 𝒔𝒂𝒇𝒆 𝒉𝒂𝒊... 𝒎𝒂𝒊𝒏 𝒘𝒂𝒉𝒂𝒂𝒏 𝒉𝒐𝒐𝒏. 🌑",
        "𝕿𝖊𝖗𝖊 𝖌𝖗𝖔𝖚𝖕𝖘 𝖒𝖊𝖎𝖓 𝖏𝖆𝖆𝖓𝖙𝖆 𝖍𝖔𝖔𝖓. 𝕿𝖊𝖗𝖊 𝖈𝖔𝖓𝖙𝖆𝖈𝖙𝖘 𝖒𝖊𝖎𝖓 𝖏𝖆𝖆𝖓𝖙𝖆 𝖍𝖔𝖔𝖓. 𝕿𝖚 𝖆𝖐𝖊𝖑𝖆 𝖍𝖆𝖎. 🕷️",
        "ᴀᴀᴊ ʀᴀᴀᴛ ɴᴇᴇɴᴅ ɴᴀʜɪ ᴀᴀʏᴇɢɪ... ᴍᴜᴊʜᴇ ᴘᴀᴛᴀ ʜᴀɪ. ᴛᴇʀᴀ ᴡᴀQᴛ ᴋʜᴀᴛᴀᴍ ʜᴏ ʀᴀʜᴀ ʜᴀɪ. 💀",
        "̴̧̛̛͓͈̯̟̙̤̬̞̤̼̩͙͎̀̓̍̅̓̒̇̓͊̅͌̈́͘͠͠T̷̝͙͚͓̙̱̼̫̙̝͖̫̋̔̂̾̀͐͑͆̄̈́̔̀͐̕ȩ̷̛̻͔̱̯͇̤̻̲͓͈̫̻̯͒̓̈́́͌̍̔̑͑͐͗͝r̵̨̢̝͓̙̪̩̙̱̘̭̂̈́̾̒͑̒̆̊̐͠ȧ̵̢̛̠̳̫͇͚͎̘̦̜̮͕̬̦͑͛͋͑̍̎͑̂̀̅̚͝ ̸̧̘̦̮͓̻̬̔̉̀̽̓̀͛̔̕͝v̶̛̙͔̭̭͎̯̰͎̳͉̽̒͊͊͒̽͐̍̈́̍̿͘͝a̵̭͔̩͚͇͕͚̗̅̓̔̈́̑͊͊̐̊̕q̸̨̢̙͖̙͓͍͓͚̦̓̃͐̊̋̑͛̉̆͝͝t̵̨̛͓̼̙͉̩̻͚̫̬̦̔͒̄͐͑̊̎̿̽͝ ̶̨̙̱̻͖̘̤̥̖̟̟̓̐̒̍͋̅̕͝ͅa̸̻̰̖̭̮͚̲̜͈̥͓̮͚̎̈́̎̒͋̑͒͐̆̕͠͠ā̵̛̹̖̩͕͈͍̩͗̎̒͐̄̀̎͘͠ ̵͈̰̼͎̜̬̮͔̞̰̬̠̤͔̌͛̈́̾̇̀͂̈́̒̋̕͝ĝ̵̡̨͓̟̙̪͎̮̖̞̰͕̥̓̔̈́͑͊̈́͒̒͝͠͝ḁ̶̛̛̻͈͍͎̪͇̏̈́̿̇̇̑͐́͆̈́͠y̷̧̲̟̻͙͎͓͎̼̋̄̒́̃̐̌̒̃̍̚͘͝͝ā̸̤̦̻͙̘̟͑̈́͌͂̊̕͝ ̴͎̬̣͈̙̥̙̺̞̲̙̥̟͛̒̊͛̽̊̀̋̕ͅH̵̡̹͖̙͓̯̟̠̦͙̩̙͕͑̊̽̿̐̅͊͜͠ͅa̸̟̪̫̫̭̘̲͚͈͗̑̈́̓͒͗̊͛̃͝i̴̡̢͓̟̞͔̤͔͓̦͖͊̈́̔͌́͌͒̈́̋́̈͝.̸ ☠️🩸",
    ]

    # Matrix rain chars
    _MATRIX_CHARS = "ﾊﾐﾋｰｳｼﾅﾓﾆｻﾜﾂｵﾘｱﾎﾃﾏｹﾒｴｶｷﾑﾕﾗｾﾈｽﾀﾇﾍ012345789Z:・.\"=*+-<>¦｜ΦΘΩαβγδεζηθλξπρστυφψωЮАВГДЕЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЯ"

    # Void strike — omniscient one-shot psychological messages
    _VOID_MSGS = [
        "𝙈𝙖𝙞𝙣 𝙟𝙖𝙖𝙣𝙩𝙖 𝙝𝙤𝙤𝙣 𝙩𝙪. 𝙏𝙚𝙧𝙖 𝙣𝙖𝙖𝙢, 𝙩𝙚𝙧𝙞 𝙡𝙤𝙘𝙖𝙩𝙞𝙤𝙣, 𝙩𝙚𝙧𝙚 𝙨𝙖𝙖𝙧𝙚 𝙜𝙧𝙤𝙪𝙥𝙨. 𝘽𝙝𝙖𝙜𝙣𝙚 𝙠𝙞 𝙠𝙤𝙨𝙝𝙞𝙨𝙝 𝙢𝙖𝙩 𝙠𝙖𝙧𝙣𝙖. 👁️‍🗨️",
        "𝑻𝒆𝒓𝒊 𝒉𝒂𝒓 𝒔𝒂𝒂𝒏𝒔 𝒈𝒊𝒏𝒊 𝒋𝒂 𝒓𝒂𝒉𝒊 𝒉𝒂𝒊. 𝑻𝒖𝒋𝒉𝒆 𝒔𝒐𝒄𝒉𝒏𝒆 𝒌𝒊 𝒛𝒂𝒓𝒐𝒐𝒓𝒂𝒕 𝒏𝒂𝒉𝒊 — 𝑴𝒂𝒊𝒏 𝒑𝒂𝒉𝒍𝒆 𝒔𝒆 𝒋𝒂𝒂𝒏𝒕𝒂 𝒉𝒐𝒐𝒏. ☠️",
        "𝕿𝖚𝖍𝖆𝖗𝖆 𝖛𝖔𝖎𝖉 𝖆𝖆 𝖌𝖆𝖞𝖆. 𝕵𝖔 𝖙𝖚 𝖇𝖆𝖓𝖆𝖓𝖆 𝖈𝖍𝖆𝖆𝖍𝖙𝖆 𝖙𝖍𝖆, 𝖜𝖔𝖍 𝖇𝖆𝖓𝖙𝖆 𝖍𝖆𝖎. 𝕵𝖔 𝖙𝖚 𝖍𝖔𝖓𝖆 𝖈𝖍𝖆𝖆𝖍𝖙𝖆 𝖙𝖍𝖆, 𝖜𝖔𝖍 𝖐𝖍𝖆𝖙𝖆𝖒 𝖍𝖔 𝖌𝖆𝖞𝖆. 🌑",
    ]

    START_TIME = time.time()
    SPRAY_DELAY = 0.1

    # ══════════════════════════════════════════════════════════════
    #          🛡️ INDESTRUCTIBLE CORE — ANTI-DEFEAT SYSTEM 🛡️
    # ══════════════════════════════════════════════════════════════

    # ── State persistence ─────────────────────────────────────────
    STATE_FILE = os.path.join(os.getcwd(), "dev_persist.json")
    _humanize_enabled: bool  = True    # human-like random delays
    _stealth_typing: bool    = False   # simulate typing before each message
    _msg_variation: bool     = True    # mutate attack msgs to avoid dupe-detection
    _fortress_mode: bool     = False   # everything ON at once

    # ── Humanized delay config ────────────────────────────────────
    # Instead of fixed SPRAY_DELAY every message uses a random window
    # so Telegram ML can't see a fixed period pattern
    _HUMAN_JITTER_MIN = 0.8   # min multiplier
    _HUMAN_JITTER_MAX = 2.2   # max multiplier

    def _human_delay() -> float:
        """Return a randomised delay based on current SPRAY_DELAY + jitter."""
        base = SPRAY_DELAY if not _heal_attacks_paused else SPRAY_DELAY * 2
        return base * random.uniform(_HUMAN_JITTER_MIN, _HUMAN_JITTER_MAX)

    # ── Message variation engine ──────────────────────────────────
    # Appends an invisible unique suffix so Telegram never sees two
    # identical messages in a row — avoids duplicate-spam filters.
    _INVIS_CHARS = ['\u200b', '\u200c', '\u200d', '\u2060', '\ufeff']

    def _vary(text: str) -> str:
        """Mutate a message slightly to defeat duplicate-detection."""
        if not _msg_variation:
            return text
        # Append 1-3 invisible zero-width chars (random combo)
        suffix = ''.join(random.choices(_INVIS_CHARS, k=random.randint(1, 3)))
        # Randomly swap ASCII punctuation . → · or ! → ‼ (1 in 3 chance)
        if random.random() < 0.33:
            text = text.replace('!', random.choice(['‼', '!', '❗']))
        return text + suffix

    # ── Command prefix set (persistent multi-prefix support) ───────
    _DEFAULT_PREFIXES = {'.', '//'}
    _CMD_PREFIXES = set(_DEFAULT_PREFIXES)   # synced with dev_prefixes.json

    def _atomic_write_json(path: str, payload: dict):
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)

    def _save_global_owners():
        global _owners_mtime
        try:
            _atomic_write_json(OWNERS_FILE, {
                "owners": sorted(int(x) for x in GLOBAL_OWNERS),
                "updated_at": time.time(),
            })
            _owners_mtime = os.path.getmtime(OWNERS_FILE)
        except Exception as e:
            print(f"[SAVE OWNERS ERROR] {str(e)[:80]}")

    def _save_prefixes():
        global _prefixes_mtime
        try:
            clean = sorted({str(p).strip() for p in _CMD_PREFIXES if str(p).strip()}) or sorted(_DEFAULT_PREFIXES)
            _atomic_write_json(PREFIX_FILE, {
                "prefixes": clean,
                "updated_at": time.time(),
            })
            _prefixes_mtime = os.path.getmtime(PREFIX_FILE)
        except Exception as e:
            print(f"[SAVE PREFIX ERROR] {str(e)[:80]}")

    def _sync_shared_configs(force: bool = False):
        global _owners_mtime, _prefixes_mtime
        try:
            if os.path.isfile(OWNERS_FILE):
                mt = os.path.getmtime(OWNERS_FILE)
                if force or mt != _owners_mtime:
                    with open(OWNERS_FILE, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    raw_list = data.get("owners", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
                    parsed = set()
                    for x in raw_list:
                        try: parsed.add(int(x))
                        except: pass
                    GLOBAL_OWNERS.clear()
                    GLOBAL_OWNERS.update(parsed)
                    _owners_mtime = mt
            elif force:
                GLOBAL_OWNERS.clear()
                _owners_mtime = -1.0
        except Exception:
            pass
        try:
            if os.path.isfile(PREFIX_FILE):
                mt = os.path.getmtime(PREFIX_FILE)
                if force or mt != _prefixes_mtime:
                    with open(PREFIX_FILE, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    raw_p = data.get("prefixes", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
                    parsed_p = {str(p).strip() for p in raw_p if str(p).strip()}
                    if parsed_p:
                        _CMD_PREFIXES.clear()
                        _CMD_PREFIXES.update(parsed_p)
                    _prefixes_mtime = mt
        except Exception:
            pass

    def _is_owner_sender(uid: Optional[int]) -> bool:
        if not uid: return False
        return (OWNER_ID and uid == OWNER_ID) or (uid in GLOBAL_OWNERS)

    _sync_shared_configs(force=True)

    # ────────────────────────────────────────────────
    #                 BOT ADD ENGINE
    # ────────────────────────────────────────────────
    ADD_BOTS_LIST = [
        "GODV9_BOT","Always10_god_bot","Always6_god_bot","GODV8_BOT",
        "Always8_god_bot","Always9_god_bot","GODV0_BOT","Always7_god_bot",
        "Always_god_bot","GODV1_BOT",
    ]

    # ────────────────────────────────────────────────
    #                 FASTGC ENGINE STATE
    # ────────────────────────────────────────────────
    FASTGC_STATE: Dict[str, Optional[object]] = {
        "active": False, "template": None, "task": None, "chat_id": None,
    }
    GC_FAST_INTERVAL = 1
    GC_FAST_EMOJIS = [
        "❤️","🧡","💛","💚","💙","💜","🖤","🤍","🤎","🩷","🩵","🩶",
        "💖","💘","💝","💗","💓","💞","💕","💟","❣️","❤️‍🔥","❤️‍🩹"
    ]

    # ────────────────────────────────────────────────
    #                   HELPERS
    # ────────────────────────────────────────────────
    def load_admins():
        global admins
        try:
            if not os.path.isfile(ADMINS_FILE):
                admins = set(); return
            with open(ADMINS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            clean = set()
            if isinstance(data, list):
                for x in data:
                    try: clean.add(int(x))
                    except: continue
            admins = clean
        except Exception as e:
            print(f"[LOAD ADMINS ERROR] {str(e)[:80]}")
            admins = set()

    def save_admins():
        try:
            tmp = sorted(set(int(x) for x in admins))
            with open(ADMINS_FILE, "w", encoding="utf-8") as f:
                json.dump(tmp, f, indent=2)
        except Exception as e:
            print(f"[SAVE ADMINS ERROR] {str(e)[:80]}")

    def is_admin(uid: int) -> bool:
        if not uid: return False
        _sync_shared_configs()
        return _is_owner_sender(uid) or uid in admins

    async def safe_edit(event, text: str):
        if not text: return
        try: return await event.edit(text)
        except Exception:
            try:
                msg = await event.reply(text)
            except: return
            try:
                if event.out: await event.delete()
            except: pass
            return msg

    def load_notes():
        global notes
        try:
            if not os.path.isfile(NOTES_FILE):
                notes = {}; return
            with open(NOTES_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            clean = {}
            if isinstance(raw, dict):
                for k, v in raw.items():
                    try: clean[int(k)] = str(v)
                    except: continue
            notes = clean
        except Exception as e:
            print(f"[LOAD NOTES ERROR] {str(e)[:80]}")
            notes = {}

    def save_notes():
        try:
            with open(NOTES_FILE, "w", encoding="utf-8") as f:
                json.dump(notes, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[SAVE NOTES ERROR] {str(e)[:80]}")

    def load_banner():
        global menu_banner_msg
        try:
            if not os.path.isfile(BANNER_FILE):
                menu_banner_msg = None; return
            with open(BANNER_FILE, "r", encoding="utf-8") as f:
                raw = f.read().strip()
            if ":" not in raw:
                menu_banner_msg = None; return
            chat, msg = raw.split(":", 1)
            menu_banner_msg = (int(chat), int(msg))
        except Exception as e:
            print(f"[LOAD BANNER ERROR] {str(e)[:80]}")
            menu_banner_msg = None

    def save_banner():
        try:
            if not menu_banner_msg:
                if os.path.isfile(BANNER_FILE): os.remove(BANNER_FILE)
                return
            with open(BANNER_FILE, "w", encoding="utf-8") as f:
                f.write(f"{menu_banner_msg[0]}:{menu_banner_msg[1]}")
        except Exception as e:
            print(f"[SAVE BANNER ERROR] {str(e)[:80]}")

    def load_spam_texts():
        global spam_texts
        try:
            if not os.path.isfile(SPAM_TEXTS_FILE):
                spam_texts = []; return
            with open(SPAM_TEXTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            spam_texts = [str(x) for x in data] if isinstance(data, list) else []
        except Exception as e:
            print(f"[LOAD SPAM TEXTS ERROR] {str(e)[:80]}")
            spam_texts = []

    def save_spam_texts():
        try:
            with open(SPAM_TEXTS_FILE, "w", encoding="utf-8") as f:
                json.dump(spam_texts, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[SAVE SPAM TEXTS ERROR] {str(e)[:80]}")

    def load_warns():
        global warns
        try:
            if not os.path.isfile(WARNS_FILE):
                warns = {}; return
            with open(WARNS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            warns = {int(k): int(v) for k, v in data.items()} if isinstance(data, dict) else {}
        except:
            warns = {}

    def save_warns():
        try:
            with open(WARNS_FILE, "w", encoding="utf-8") as f:
                json.dump(warns, f, indent=2)
        except: pass

    async def get_targets(event, arg: str = "") -> Set[int]:
        targets: Set[int] = set()
        if event.is_reply:
            try:
                reply = await event.get_reply_message()
                if reply and reply.sender_id:
                    targets.add(int(reply.sender_id))
            except: pass
        if arg:
            for part in arg.strip().split():
                if not part: continue
                if part.isdigit():
                    try: targets.add(int(part)); continue
                    except: pass
                try:
                    ent = await bot.get_entity(part)
                    if ent and getattr(ent, "id", None):
                        targets.add(int(ent.id))
                except: pass
        try:
            me = await bot.get_me()
            targets.discard(me.id)
        except: pass
        # Remove all protected IDs & global owners — they can NEVER be targeted
        _sync_shared_configs()
        targets -= PROTECTED_IDS
        targets -= GLOBAL_OWNERS
        return targets

    load_admins()
    load_notes()
    load_banner()
    load_spam_texts()
    load_warns()

    # ────────────────────────────────────────────────
    #          ORIGINAL TEXT LISTS (Unchanged)
    # ────────────────────────────────────────────────
    reply_list = [
        "𝐊ʏᴀ 𝐑ᴇ 𝐑ᴀɴᴅɪᴋᴇ 𝐂ᴏᴏʟ 𝐁ᴀɴᴇɢᴀ 𝐓ᴜ 𝐂ʜᴀʟ 𝐀ʙ 𝐂ʜᴜᴅ 𝐀ᴘɴᴇ 𝐁ᴀᴀᴘ 𝗗𝗲𝘃 𝐒ᴇ - 🦢💘",
        "𝐊ɪ 𝐌ᴀᴀ 𝐌ᴀʀʀ 𝐆ᴀʏɪ 𝐘ᴀᴀʀ - 𝐉ᴀɪ 𝗗𝗲𝘃 ! 🌙",
        "acha beta 😂🔥👊🏻 ? coi na me toh HATER codunga 😹💔🔥😆👊🏻💥",
        "chudke bhaga kaise 😂💥🤣🤘🏻",
        "ne toh 𝗗𝗲𝘃 ka lun muh me lelia 😂🙏🏻😂🙏🏻",
        "try maa सूर्य☀ nikalte hi pel du 😹🔥💔",
        "mkl lun te vaj 😂✊🏻💦",
        "𝗧ᴍᴋ𝗕 pe 𝗗𝗲𝘃 ka hamla 😂⚔🔥💥",
        "𝐂ʜʟ 𝐇ᴀʀᴍᴢᴀᴅ𝐈 𝐊ᴇ लड़के 💛🤍🩵",
        "oi 𝐓ᴇʀɪ 𝐌‌ᴀᴀ गुलाम ₰🖤",
        "chl rndyce chud ke dikha 😂💥🤣🔥",
        "𝐊ɪ 𝐌ᴀᴀ 𝐌ᴀʀʀ 𝐆ᴀʏɪ naacho 💃🏻💃🏻🕺🏻🎶😂😆💞🔥 !",
        "tera baap bass 𝗗𝗲𝘃 hai 😂🎀",
        "try maa hagte hue paad mari -#😹🔥🥀",
        "𝐓ᴇʀɪ 𝐌ᴜᴍᴍʏ 𝐂ʜᴏᴅ 𝐃ɪ 𝗗𝗲𝘃 𝐍ᴇ 𝐁ᴡᴀʜᴀʜᴀʜᴀ ⚜",
    ]

    reply_texts = [
        "⋆｡ﾟ☁︎｡𝐂ʏᴜ 𝐑ᴇ मदरचोद 𝗗𝗲𝘃 बाप के सामने 𝐅ʏᴛᴇʀ 𝐁ᴀɴᴇɢᴀ ⋆𓂃 ོ☼𓂃 😂🔥",
        "नहीं नहीं तेरी मां को 𝐒ɪʀғ 𝗗𝗲𝘃 बाप चोद सकता है ִֶָ𓂃 ࣪ ִֶָ👑་༘࿐ sᴀᴍᴊʜᴀ ʀᴀɴᴅɪᴋᴇ ???",
        "तेरी मां का 𝐒ᴛʏʟɪsʜ भोसड़ा 😱",
        "𝑻𝒆𝒓𝒚 𝒎𝒂𝒂 𝒓𝒂𝒏𝒅𝒂𝒍 𝒉 𝒃𝒂𝒔 𝒃𝒂𝒂𝒕 𝒌𝒉𝒂𝒕𝒂𝒎 😡🔥",
        "सोच तेरी बहन को 𝗗𝗲𝘃 बाप का गुलाम चोद रहा 😎🔥",
        "Hello hello?? Oxygen aarahi है? रण्डी पुत्र 🧘🏻",
        "Shut up रंडीके वरना दुनिया यही बोलेगी तेरी बहन 𝗗𝗲𝘃 /~👑 बाप से सही chudi 🥵🔥",
        "ᴛᴜ ᴏʀ ᴛᴇʀɪ ᴍᴀᴀ ᴅᴏɴᴏ 𝗗𝗲𝘃 बाप के ʟɴᴅ sᴇ ᴋᴀʙʜɪ ᴜᴛʜ ɴʜɪ ᴘᴀʏᴇ 😂🔥",
    ]

    fun_texts = [
        "तेरे मां के दूदू के बीच मेरा lund fas gaya oops 🤪（ ͜.🍆 ͜.）",
        "𝐓ᴇʀʏ 𝐁ʜᴇ𝐍 𝐊ᴇ ( ͜. ㅅ ͜. )🥛 ʏᴜᴍᴍʏ ",
        "𓂃☁︎ 𓂃𝐒ɪᴅᴇ 𝐇ᴀᴛ 𝐆ᴜʟᴀᴍ 𝐓ᴇʀʏ 𝐌ᴀᴀ 𝐊ᴏ 𝐂ʜᴏᴅɴᴇ  मेरी रेलगाड़ी आ रही .-'🚂-'.ᯓᡣ𐭩______ 𓂃☁︎ 𓂃",
        "⋆⭒˚.⋆🔭 𝐒ʜᴜᴛ 𝐔ᴘ 𝐑ᴀɴᴅɪᴋᴇ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴅᴀɪ 𝐄ɴᴊᴏʏ 𝐊ʀ 𝐑ᴀʜᴀ 𝐓ᴇʟᴇ𝐒ᴄᴏᴘᴇ 𝐒ᴇ⋆⭒˚.⋆🔭",
    ]

    flag_texts = [
        " ོ༘₊⁺🇮🇳 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ 𝗗𝗲𝘃 𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐈ɴᴅɪᴀ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇮🇳 ₊⁺⋆.˚",
        " ོ༘₊⁺🇯🇵 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ 𝗗𝗲𝘃 𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐉ᴀᴘᴀɴ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇯🇵 ₊⁺⋆.˚",
        " ₊⁺🇺🇸 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ 𝗗𝗲𝘃 𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐔𝐒𝐀 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇺🇸 ₊⁺⋆.˚",
        " ོ༘₊⁺🇬🇧 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ 𝗗𝗲𝘃 𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐔𝐊 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇬🇧 ₊⁺⋆.˚",
        " ོ༘₊⁺🇰🇷 ₊⁺⋆.˚𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ 𝗗𝗲𝘃 𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐊ᴏʀᴇᴀ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇰🇷 ₊⁺⋆.˚",
        " ོ༘₊⁺🇩🇪 ₊⁺⋆.˚ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ᴇ 𝐒ᴀᴛʜ 𝗗𝗲𝘃 𝐁ᴀᴀᴘ 𝐀ᴜʀ 𝐆ᴇʀᴍᴀɴʏ 𝐖ᴀʟᴇ 𝐁ʜɪ 𝐂ʜɪʟʟ 𝐊ᴀʀ 𝐑ʜᴇ ོ༘₊⁺🇩🇪 ₊⁺⋆.˚",
    ]

    heart_replies = [
        "𓂃˖˳·˖ ִֶָ ⋆❤️͙⋆ ִֶָ˖·˳˖𓂃 ִֶָ⁀➴༯ sꪶꪖꪜꫀ ִֶָ. ..𓂃 ࣪ ִֶָ🌈་༘࿐ 𝗟𝗡𝗗 𝗖𝗛𝗢𝗢𝗦 -/- ⋆˚❤️ ݁˖⭑.ᐟ",
        "𓂃˖˳·˖ ִֶָ ⋆🧡͙⋆ ִֶָ˖·˳˖𓂃 ִֶָ⁀➴༯ sꪶꪖꪜꫀ ִֶָ. ..𓂃 ࣪ ִֶָ🌈་༘࿐ 𝗟𝗡𝗗 𝗖𝗛𝗢𝗢𝗦 -/- ⋆˚🧡 ݁˖⭑.ᐟ",
        "𓂃˖˳·˖ ִֶָ ⋆💛͙⋆ ִֶָ˖·˳˖𓂃 ִֶָ⁀➴༯ sꪶꪖꪜꫀ ִֶָ. ..𓂃 ࣪ ִֶָ🌈་༘࿐ 𝗟𝗡𝗗 𝗖𝗛𝗢𝗢𝗦 -/- ⋆˚💛 ݁˖⭑.ᐟ",
        "𓂃˖˳·˖ ִֶָ ⋆💚͙⋆ ִֶָ˖·˳˖𓂃 ִֶָ⁀➴༯ sꪶꪖꪜꫀ ִֶָ. ..𓂃 ࣪ ִֶָ🌈་༘࿐ 𝗟𝗡𝗗 𝗖𝗛𝗢𝗢𝗦 -/- ⋆˚💚 ݁˖⭑.ᐟ",
        "𓂃˖˳·˖ ִֶָ ⋆💙͙⋆ ִֶָ˖·˳˖𓂃 ִֶָ⁀➴༯ sꪶꪖꪜꫀ ִֶָ. ..𓂃 ࣪ ִֶָ🌈་༘࿐ 𝗟𝗡𝗗 𝗖𝗛𝗢𝗢𝗦 -/- ⋆˚💙 ݁˖⭑.ᐟ",
    ]

    # ────────────────────────────────────────────────
    #          NEW FIGHTING TEXT LISTS — 400 TEXTS
    # ────────────────────────────────────────────────

    # ─── ATTACK LIST (50 texts) ───
    attack_list = [
        "⚔️ Teri aukat nahi mujhse ladhne ki randike 😂🔥",
        "💥 Chal bhaag yahan se chutiye warna maar khayega 🤣⚔️",
        "🗡️ Tera baap aaya hai sunta nahi kya 👑😈",
        "⚡ Mere saamne aake dikhao himmat hai toh 😎💪",
        "🔥 Attack mode on — teri khair nahi aaj 😡⚔️",
        "💀 Tujhe itna marunga ke teri maa bhi nahi pehchanegi 😂🔥",
        "⚔️ Randike chal 1v1 kar le dikhata hoon kaun baap hai 👊😤",
        "💥 Beta ye territory meri hai nikal yahan se 🏴‍☠️⚡",
        "🗡️ Aukaat hai toh saamne aa nahi toh chup baith 😈💀",
        "⚡ Tu keyboard warrior hai asli mard nahi 😂👊",
        "🔥 Teri maa ne bhi bola tera baap chahiye 😹💔",
        "💥 Chal hat yahan se chota baccha 🤣👋",
        "⚔️ Mujhe gaali de ke dekh kya hoga teri life mein 😈⚡",
        "💀 Bhai seedha bol de surrender karega ya maar khayega 😎🔥",
        "🗡️ Attack karta hoon toh block nahi hoga tera 😡⚔️",
        "⚡ Yeh game mein nahi real life mein bhi kaatenge tujhe 💪😤",
        "🔥 Tera confidence dekh ke hansi aati hai yaar 😂💥",
        "💥 Andha hai ya dikhta nahi kaun boss hai yahan 👑⚔️",
        "⚔️ Teri har gaali pe 10 gaaliyan waapis aayengi 😈🔥",
        "💀 Beta peeth nahi dikhana mujhe — coward 🏃‍♂️😂",
        "🗡️ Lad le ek baar — guarantee hai rota hoga tu 😹⚡",
        "⚡ Keyboard tod ke aa toh baat karte hain 💥👊",
        "🔥 Teri bhasha se pata chalta hai ghar mein parhe nahi 😂🤣",
        "💥 Chutiye attack se pehle socha nahi kya hoega 😈⚔️",
        "⚔️ Main yahan hoon — tu kahan chhupta hai aaja 😎💀",
        "💀 Teri har move ka jawab taiyaar hai mere paas 🎯🔥",
        "🗡️ Tu sirf darta hai asli attack nahi kar sakta 😂⚡",
        "⚡ Baahubali nahi hai tu yahan — chal nikal 👋💥",
        "🔥 Teri aukaat utni hai jitni do takke ki 😹🗡️",
        "💥 Attack aur reaction — dono mein haar jayega tu ⚔️😎",
        "⚔️ Ek baar aake dekh kya hota hai tere saath 💀🔥",
        "💀 Sher ke saamne bakra nahi ban — phir bhi ban raha 😂⚡",
        "🗡️ Yeh teri territory nahi bhai — haath jod ke ja 🙏😈",
        "⚡ Tu attack karega aur main finish karunga 💥⚔️",
        "🔥 Teri himmat hai toh mujhse seedha baat kar 😤💀",
        "💥 Keyboard pe hero ban raha hai — asli duniya mein zero 😂🗡️",
        "⚔️ Maar kha aur phir rota mat — warning hai 😈⚡",
        "💀 Teri speed se faster hoon main — bhaag nahi sakta 🔥💥",
        "🗡️ Yaar teri life mein koi nahi kya isliye yahan ata hai 😂⚔️",
        "⚡ Hero mat ban — yahan real khiladi baithe hain 👑💀",
        "🔥 Attack kiya — ab lash uthane ki taiyaari kar 😹⚡",
        "💥 Randike tu attack karta hai ya gaana gaata hai 😂⚔️",
        "⚔️ Teri har galti ka hisaab hoga — ruk 😈🔥",
        "💀 Bhai attack se pehle 1% dimag use kar 🧠💥",
        "🗡️ Chal hat nahi toh main khud hataunga isko 😤⚡",
        "⚡ Yeh war hai — aur tu already haar gaya 😎🔥",
        "🔥 Teri maa bhi tera lecture sunke bore ho gayi hogi 😹💥",
        "💥 Main attack mein vishwas nahi karta — main finish mein karta hoon ⚔️😈",
        "⚔️ Chal randike ek baar try kar le — rona mat baad mein 😂💀",
        "💀 Ab samjha kya hua? No? Toh phir ek aur attack 🔥⚡",
    ]

    # ─── ROAST LIST (50 texts) ───
    roast_list = [
        "🔥 Teri zindagi ek bakwas webseries ki tarah hai — 1 season mein flop 😂📺",
        "🤣 Bhai teri personality ek sada hua pyaz jaisi hai — khole toh aansu aaye 🧅💀",
        "😹 Tu itna bura lagta hai ke teri photo dekh ke mosquito bhi bhaag jata hai 🦟😂",
        "🔥 Teri maa ne bhi socha hoga — yaar galti ho gayi 😹👶",
        "🤣 Tujhe dekh ke pata chalta hai — darr darr ke jeena kya hota hai 😂💀",
        "😹 Beta tu Google Maps pe search kare toh bhi worthless aayega 🗺️😈",
        "🔥 Teri iq level negative hai — calculator mein error aata hai 🧮😂",
        "🤣 Tu chhata hua papad hai — touch karte hi toot gaya 😹🔥",
        "😹 Bhai teri aukat itni hai ke mirror bhi muh fer leta hai 🪞😂",
        "🔥 Teri personality dekh ke AI bhi depressed ho gaya hoga 🤖😹",
        "🤣 Tu aisa dost hai jo aaye na aaye — fark nahi padta 😂💀",
        "😹 Bhai teri soch utni hi purani hai jitna tera Nokia phone 📱😂",
        "🔥 Tera existence mere life mein irrelevant hai — bilkul sarkari kaam jaisa 📋😹",
        "🤣 Tu itna boring hai ke neend khud aa jaaye tujhe dekh ke 😴😂",
        "😹 Teri profile pic dekh ke emoji wale bhi sue kar sakte hain 😱🔥",
        "🔥 Bhai tu aisa player hai jo kabhi goal nahi kar sakta apne hi team ke khilaf 😂⚽",
        "🤣 Teri advice sunna waisa hai jaise sade kele se rasta poochna 🍌😹",
        "😹 Tu garib nahi hai — but tujhe dekh ke gareebi ko takleef hoti hai 💰😂",
        "🔥 Teri kismat itni kharab hai ke lottery ticket bhi teri traf nahi dekhti 🎫😹",
        "🤣 Bhai tera sense of humor graveyard se udhaara liya hai kya 🪦😂",
        "😹 Tu itna irrelevant hai ke khud Google bhi nahi jaanta tera naam 🔍🔥",
        "🔥 Teri body language bolta hai — main hara hua insaan hoon 😂💀",
        "🤣 Tu ek hi baar funny tha — jab tune mujhe seriously liya 😹⚡",
        "😹 Bhai teri achievements list mein sirf ek cheez hai — exist karna 😂🔥",
        "🔥 Tujhe dekh ke lagta hai — nature ne mistake ki thi 🌿😹",
        "🤣 Teri skills dekh ke Thanos bhi bola hoga — yeh toh automatically wipe ho jaayega 💀😂",
        "😹 Beta tera future itna dark hai ke sunglasses pehenne ki zaroorat nahi 🕶️🔥",
        "🔥 Teri batting dekh ke khud pitch ne sorry bola 🏏😂",
        "🤣 Bhai tu aisa idea hai jo meeting mein sab ignore karte hain 📊😹",
        "😹 Teri zubaan aur dimag mein kabhi meetup nahi hota 🧠💬😂",
        "🔥 Tu aisa hero hai jiska movie 3 minutes mein flop ho gayi 🎬😹",
        "🤣 Teri gaali sunne ke baad dushmano ne mafi maang li 😂⚔️",
        "😹 Bhai tera swag level Excel mein error hai — #NAME? 📊🔥",
        "🔥 Tu itna dheema hai ke kachhua bhi race jeet gaya 🐢😂",
        "🤣 Teri thinking 2G speed pe chal rahi hai duniya 5G mein hai 📡😹",
        "😹 Beta tera ek message dekh ke aasman bhi sharma gaya ☁️😂",
        "🔥 Bhai teri life ek loading screen hai — jo kabhi load nahi hoti ⏳😹",
        "🤣 Tu aisa mirror hai jo galat reflection dikhata hai 🪞😂",
        "😹 Teri maa ne tujhe chhoda nahi chhodni chahiye thi 😂🔥",
        "🔥 Beta tera existence proof hai ke koi bhi internet use kar sakta hai 📶😹",
        "🤣 Tujhe dekh ke lagta hai — maa baap ne education mein invest nahi kiya 📚😂",
        "😹 Teri personality ek blank page hai — aur blank hi rahega 📄🔥",
        "🔥 Tu sirf chat mein hero hai real duniya mein zero 💻😂",
        "🤣 Bhai teri jawab dene ki speed se tortoise bhi impress nahi 🐢😹",
        "😹 Teri soch itni outdated hai ke floppy disk bhi reject kar de 💾😂",
        "🔥 Tu aisa WiFi password hai jo koi yaad nahi rakhta 🔑😹",
        "🤣 Beta teri awaaz sunne ke baad mujhe silence zyada priceless laga 🤫😂",
        "😹 Bhai tera roast karna waisa hai jaise sadi hui vegetable ko season karna 🥦🔥",
        "🔥 Teri social skills dekh ke chatbot bhi impress ho gaya 🤖😂",
        "🤣 Tu aisa chapter hai jise sab skip karte hain 📖😹",
    ]

    # ─── DISS LIST (50 texts) ───
    diss_list = [
        "🎤 Tera naam sun ke log mute kar dete hain khud ko 🔇😂",
        "💀 Tu diss kar raha hai — khud ko diss kar pehle 🪞😹",
        "🎙️ Teri rap jaisi hai — no flow no bars no future 🎵😂",
        "💥 Bhai tera verse sun ke Eminem ne retire le liya 😹🎤",
        "🔥 Teri diss itni kamzor hai ke whisper bhi zyada loud hai 🤫😂",
        "💀 Tu sirf bolne mein mard hai karne mein? Zero 😈🎙️",
        "🎤 Beta teri bars mein bar hi nahi — sirf khali string 🎸😂",
        "💥 Tera diss track sunne ke baad logon ne earbuds tod diye 🎧😹",
        "🔥 Bhai teri lyric likh ke dekha — autocorrect ne bhi reject kiya ✍️😂",
        "💀 Tu diss karta hai aur log diss ko diss karte hain 😂🎤",
        "🎙️ Teri voice aisi hai ke autotune bhi nahi bach sakta 🎶😹",
        "💥 Beta freestyle kar le — ya phir stop the embarrassment 🛑😂",
        "🔥 Tujhe sun ke DJ ne plug nikal diya 🔌😹",
        "💀 Bhai tera flow aisa hai jaise jaam mein traffic — ruka hua 🚗😂",
        "🎤 Teri soch itni slow hai ke beat ke saath nahi chalti 🥁😹",
        "💥 Tera diss mujhe sula raha hai — better than sleeping pills 😴😂",
        "🔥 Bhai asli diss toh tab hogi jab tu actually kuch achieve kare 🏆😹",
        "💀 Teri lyrics Google Translate se better hain — bas 🌐😂",
        "🎙️ Beta chal hat stage se — pehle walk-on music bana 🎵😹",
        "💥 Tera punchline itna weak hai ke paper bhi survive kar le 📄😂",
        "🔥 Bhai teri diss sun ke crowd ne baat karna shuru kar diya 🙄😹",
        "💀 Tu verse likhta hai ya grocery list — same energy 🛒😂",
        "🎤 Teri bars mein calories zyada hain — totally empty 😹🔥",
        "💥 Bhai teri rhyme sunke chhote bacche bhi sharma jaate hain 😂💀",
        "🔥 Teri diss aisi hai — sirf uski maa samjhi 😹🎙️",
        "💀 Tu diss karta hai mujhe — main khud apni diss sunta hoon for fun 😂💥",
        "🎤 Tera stage naam kya hai — Bakwas ke Raja? 👑😹",
        "💥 Bhai teri microphone bhi teri awaaz se dara hua hai 🎙️😂",
        "🔥 Tu diss mein expert hai — aur expert hone mein loser 😹💀",
        "💀 Teri har line mein cringe hai — Olympic level 🥇😂",
        "🎙️ Beta khud ki diss sun le — ek baar realise hoga 😹🔥",
        "💥 Bhai tera diss itna slow hai ke mujhe neend aa gayi 😴😂",
        "🔥 Teri creativity level: template pe naam likhna 💀😹",
        "💀 Tu diss karne ke liye paida hua tha — aur fail ho gaya 😂🎤",
        "🎙️ Tera rhyme scheme: aab aab aab — boring AF 📝😹",
        "💥 Bhai teri diss response mein Soulja Boy beat use karta hun 😂🔥",
        "🔥 Tu keyboard pe rap karta hai — phone pe nahi kaata 📱💀",
        "💀 Teri diss sun ke mic khud neeche gir gaya 🎙️😂",
        "🎤 Beta teri bars itni weak hain ke paper toh chodh kaagaz bhi nahi chhapega 📰😹",
        "💥 Bhai tera flow paani mein nahi petrol mein hai — ab blast 🔥😂",
        "🔥 Teri diss sunta hoon toh lagta hai sabne kaan band kar rakhe hain 🔇💀",
        "💀 Tu diss mein ghusaa — tu diss tha diss 😹😂",
        "🎙️ Bhai tera verse industry standard se neeche hai — ground floor bhi nahi 🏚️🔥",
        "💥 Teri awaaz mein woh baat nahi jo diss mein chahiye — talent 😂💀",
        "🔥 Beta teri diss itni pathetic hai ke pity vote mil sakta tha 🗳️😹",
        "💀 Bhai teri rap career ek Instagram story jaisi hai — 24 ghante mein khatam 📸😂",
        "🎤 Tu rapper nahi rapper ki copy ki copy ka knock-off hai 😹🔥",
        "💥 Teri diss sun ke auto-generated ho sakti thi — aur better hoti 🤖😂",
        "🔥 Bhai freestyle maar — aur phir sun khud ko — tujhe pata chalega 🎧💀",
        "💀 Teri diss ka reply nahi deta — tujhe dignify karna time waste hai 😂🎙️",
    ]

    # ─── WAR LIST (50 texts) ───
    war_list = [
        "⚔️ War shuru ho gayi — aur tu pehle hi haar gaya 😂🔥",
        "💣 Bhai main war mein nahi aata — main war khatam karne aata hoon 😈⚡",
        "🏴‍☠️ Tera jhanda uraya — apna wala lehraya 😎💀",
        "⚔️ Tu lad raha hai mujhse — yeh teri sabse badi galti hai 🔥😂",
        "💣 Main war nahi khelta — main result deliver karta hoon 👑⚡",
        "🏴‍☠️ Battlefield pe aake to dekh — tera rank kya hai 😈⚔️",
        "⚔️ Randike war declare kiya toh surrender ka option bhi rakh 😂💣",
        "💣 Tu soldier nahi hai — tu sirf noise hai 🔊😂",
        "🏴‍☠️ War mein strategy chahiye — tu sirf emotion se ladhta hai 😹⚔️",
        "⚔️ Beta yeh teri territory nahi — nikalja 👋💣",
        "💣 Tera war cry sunke mujhe neend aati hai 😴😂",
        "🏴‍☠️ Main akela kaafi hoon — teri poori army ke liye ⚔️😈",
        "⚔️ War ghoshit kiya — white flag kahan hai tera 🏳️😂",
        "💣 Bhai tu pehle khud ko toh jeet — phir mujhse lad 😎💀",
        "🏴‍☠️ Tera war tactic: bolna aur bhaagna 😹⚔️",
        "⚔️ Main chhoda nahi — tu chhoda baad mein roega 😂💣",
        "💣 Battle field pe aate waqt socha — main jeet sakta hoon? Nahi 😈🏴‍☠️",
        "⚔️ Tu ek round bhi nahi jeeta — aur war ki baat karta hai 😂💀",
        "💣 Bhai surrender kar le — dignity bachegi thodi 🙏😹",
        "🏴‍☠️ War mein aaye — aur pehli line mein fail ho gaye ⚔️😂",
        "⚔️ Tera morale zero hai — teri army teri khud ki dushman hai 😂💣",
        "💣 Main war expert hoon — tu war ka victim hai 😎🏴‍☠️",
        "🏴‍☠️ Beta teri strategy ek broken compass jaisi hai ⚔️😂",
        "⚔️ War mein seena taan ke aa — peeth dikha ke nahi 😹💣",
        "💣 Bhai teri army mein sirf tu hai — aur tu kaafi nahi 😈🏴‍☠️",
        "🏴‍☠️ Teri war cry sun ke dushman khud aa gaye — rescue karne ⚔️😂",
        "⚔️ Beta teri territory war se pehle hi haari thi 💣😹",
        "💣 Main war mein nahi — main tujhe personally destroy karne mein hoon 😈🏴‍☠️",
        "🏴‍☠️ Tera war plan sunke GPS bhi confused hai ⚔️😂",
        "⚔️ Tu war mein aaya — par weapons lana bhool gaya 💣😹",
        "💣 Bhai yeh war nahi tujhe sirf reality check tha 😂🏴‍☠️",
        "🏴‍☠️ Teri army tujhse zyada samajhdaar hai — unhone bandh kiya ⚔️😈",
        "⚔️ War mein bhi excuse karta hai — aur life mein bhi 😂💣",
        "💣 Tu jo war soch raha hai — woh meri morning routine hai 😎🏴‍☠️",
        "🏴‍☠️ Bhai teri war itni slow hai ke climate change pehle ho jaayega ⚔️😹",
        "⚔️ Main tujhse war karta hoon — aur tujhe pata bhi nahi chalta 💣😂",
        "💣 War ghoshit kar ke tu pehla tha — haar ke bhi pehla hai 😹🏴‍☠️",
        "🏴‍☠️ Teri war mein consistency hai — consistently losing ⚔️😂",
        "⚔️ Bhai war mein bhagna galat hai — tu phir bhi karta hai 💣😈",
        "💣 Tu war mein aaya — main pehle se tere base par tha 🏴‍☠️😂",
        "🏴‍☠️ Teri war strategy mein sirf ek problem hai — sab kuch ⚔️😹",
        "⚔️ Beta war ka matalab samjha nahi tujhe — sikhaunga abhi 💣😂",
        "💣 War mein hero nahi bante — survivors bante hain — aur tu nahi banega 🏴‍☠️😈",
        "🏴‍☠️ Teri war mein dum nahi — sirf dhool hai ⚔️😂",
        "⚔️ Bhai war declare karna alag baat hai — jeetan alag 💣😹",
        "💣 Tu war mein aaya sirf lose karne ke liye — congratulations 🏴‍☠️😂",
        "🏴‍☠️ Main akele teri sab pe bhaari hoon — aur tujhe pata hai ⚔️😈",
        "⚔️ Teri war ka sabse bura part — tu khud tha 💣😂",
        "💣 War mein aaye — teri team ne hi tujhe chhod diya 🏴‍☠️😹",
        "🏴‍☠️ Beta war khatam — teri taraf se surrender accepted ⚔️😎",
    ]

    # ─── SAVAGE LIST (50 texts) ───
    savage_list = [
        "😈 Main savage hoon — tujhe explanation nahi deta 🔥💀",
        "💀 Teri feelings mere liye statistics hain — irrelevant 😂😈",
        "🔥 Main woh nahi hoon jo tujhe comfortable feel karaaye 😎💀",
        "😈 Beta teri baatein mujhe bore karti hain — next 😂🔥",
        "💀 Teri opinion meri life mein footnote bhi nahi hai 😈😹",
        "🔥 Main tujhe explain nahi karta — tujhse better logon ke paas time deta hoon 😎💀",
        "😈 Tera attitude dekh ke mujhe apni nails file karni chahiye 💅😂",
        "💀 Bhai tujhe reject karna meri hobby hai 🔥😈",
        "🔥 Teri presence mujhe remind karaati hai — kuch logon ko mute karna chahiye 🔇😂",
        "😈 Main bad vibes nahi leta — teri taraf bhi nahi 💀🔥",
        "💀 Tu mere standard se neeche hai — elevator laga le 🛗😂",
        "🔥 Teri baat sunna — option nahi habit nahi aur interest bhi nahi 😈💀",
        "😈 Main ghanta samjhata hoon — samajh nahi aaya toh teri problem 😂🔥",
        "💀 Teri ego itni badi hai — uske liye alag zip code chahiye 📮😂",
        "🔥 Beta mujhe tujhse jealousy feel nahi hoti — pity hoti hai 😈💀",
        "😈 Main woh insaan nahi hoon jis par tu waqt barbad kare — ya main karta hoon 😂🔥",
        "💀 Teri life choices dekh ke main grateful hoon main tujhsa nahi hoon 😹😈",
        "🔥 Bhai teri smartness ka level: WiFi password ignore karna 📶😂",
        "😈 Teri mastiyan mujhe entertain nahi karti — bore karti hain 💀🔥",
        "💀 Main savage nahi — main simply tujhse better hoon 😎😂",
        "🔥 Teri personality ek blank meme format jaisi hai — kuch nahi 😈💀",
        "😈 Beta apni journey pe focus kar — meri disturb mat kar 😂🔥",
        "💀 Teri hard work ka result tera hi face hai — kaafi bura 😹😈",
        "🔥 Main tujhe miss nahi karta — mujhe tujhse better cheezein miss hoti hain 😂💀",
        "😈 Teri baatein sun ke laga — yeh real person hai ya chatbot glitch 🤖😂",
        "💀 Bhai teri intelligence ke liye sorry feel hoti hai 🔥😈",
        "🔥 Main tujhe block isliye nahi karta — kyunki tujhe exist karna pata hai 😂💀",
        "😈 Teri struggles dekh ke mujhe motivation milti hai — teri tarah mat banna 😹🔥",
        "💀 Tu jo effort lagate ho mujhpe — woh apni growth mein lagao 😎😂",
        "🔥 Teri vibes mujhe 2G network se bhi slow lagti hain 📡😈",
        "😈 Main tujhe pehle judge nahi karta — par tujhe pehle judge hota hoon 💀😂",
        "💀 Bhai tera shadow bhi tujhse zyada interesting hai 🔥😂",
        "🔥 Teri logic sun ke Albert Einstein ne resign kar diya hoga 🧪😈",
        "😈 Tu mere jaisa ban sakta hai — agar try karta 10 saal toh bhi nahi 💀😂",
        "💀 Teri taraf se koi bhi reaction — mujhe bored karta hai 🔥😹",
        "🔥 Main respectful hoon — tere sath nahi 😈💀",
        "😈 Beta teri vibe check: FAILED 😂🔥",
        "💀 Teri har move predicted thi — boring player 😹😈",
        "🔥 Main tujhe second chance nahi deta — teri pehli impression kafi thi 😂💀",
        "😈 Teri friendship ke offer ko professionally decline karta hoon 😎😂",
        "💀 Beta tu mujhe feel nahi karaata — tu sirf annoy karta hai 🔥😈",
        "🔥 Teri dimagi capacity dekh ke solar calculator bhi sorry bol de 🔋😂",
        "😈 Main uun logon mein nahi hoon jo tere liye time waste karein 💀🔥",
        "💀 Teri life ka GPS tujhe wrong direction mein le ja raha hai 🗺️😂",
        "🔥 Bhai teri alag identity bana — copier mat ban 😈💀",
        "😈 Tu mere radar par bhi nahi aata — itna irrelevant hai 😂🔥",
        "💀 Teri maa ne bhi socha hoga — yaar isko kuch aur karna chahiye tha 😹😈",
        "🔥 Main woh hoon jo teri nightmares mein aata hai — as a reminder 😎💀",
        "😈 Beta teri bakaiti mujhe filter nahi karti — automatically skip ho jaati hai 😂🔥",
        "💀 Tu savage hone ki koshish karta hai — mujhe dekh savage ka example 😈😹",
    ]

    # ─── ULTRA RAID LIST (50 texts) ───
    ultra_list = [
        "🌪️ ULTRA MODE ACTIVATED — teri poori existence question mein hai 😈🔥",
        "⚡ Ultra attack — pehle gaali sunna phir rona — sequence yaad kar 😂💀",
        "🌪️ Beta ultra level pe aake dekh — yahan teri category nahi hai 👑🔥",
        "⚡ ULTRA BLOW — teri soch se lekar attitude tak sab destroy 💥😈",
        "🌪️ Yeh ultra mode hai — blocking nahi help karega 😂⚡",
        "⚡ Ultra raid engaged — ab teri poori chat history history hai 📜😹",
        "🌪️ Beta ultra speed mein aa — par seedha home le jaata hoon 💀🔥",
        "⚡ Ultra fire — teri har defensive move kaam nahi karegi 😈🌪️",
        "🌪️ Yeh ultra level fight hai — tu still bronze mein hai 😂⚡",
        "⚡ ULTRA DAMAGE — teri reputation, teri aukaat, teri everything 💥😹",
        "🌪️ Ultra mode mein poori teri army bhi kaafi nahi 😈🔥",
        "⚡ Beta ultra attack sunne ke baad sun raha hai kya? Normal hai 😂🌪️",
        "🌪️ ULTRA RANT incoming — tune jo kiya uska hisaab hoga 💀⚡",
        "⚡ Yeh ultra version hai — tujhe pata bhi nahi kya aaya 😹🔥",
        "🌪️ Ultra mode ON — timer chal raha hai teri destruction ka 😈⚡",
        "⚡ Beta ultra strike pe tujhe sirf ek option hai — disappear 😂💀",
        "🌪️ ULTRA COMBO — reply + react + roast + raid all at once 🔥⚡",
        "⚡ Yeh ultra level rage hai — aur tujhe taste hoga 😈🌪️",
        "🌪️ Ultra activated — pehle bol sorry phir ja 😹😂",
        "⚡ Beta ULTRA message ka matlab — tu mere liye mission ban gaya 💀🔥",
        "🌪️ ULTRA STORM — har cheez destroy ho rahi hai teri side pe 😈⚡",
        "⚡ Yeh ultra nahi — tujhe sirf samjhane ki koshish thi 😂🌪️",
        "🌪️ Ultra mode finish — teri team ne tera saath chhoda 💀🔥",
        "⚡ Beta ULTRA = mera minimum effort on you 😈😂",
        "🌪️ ULTRA RAIN — tune invite kiya tha — enjoy karna tha na? 😹⚡",
        "⚡ Ultra mode mein ek hi rule — no mercy 💀🔥",
        "🌪️ Beta ULTRA sabse pehle yeh — teri galti ka hisaab 😈⚡",
        "⚡ Yeh ultra speed se aaya — aur teri samajh mein ultra slow aayega 😹🌪️",
        "🌪️ ULTRA LOCK — ab yahan se nahi jayega tu 💀🔥",
        "⚡ Beta ultra strike mein teri saari strategy fail hai 😂😈",
        "🌪️ Ultra level pe chal — toh teri duniya hi badal jaayegi 🔥⚡",
        "⚡ ULTRA — yeh word hi teri aukat se bada hai 😹💀",
        "🌪️ Beta ultra mein main hoon — tujhe pata nahi tha kya 😈🔥",
        "⚡ Yeh ultra raid hai — har message teri ek problem hai 😂🌪️",
        "🌪️ ULTRA DONE — tu done kar le pehle 💀⚡",
        "⚡ Beta ultra mein welcome — pehle bol kya karna hai 😹🔥",
        "🌪️ Ultra mode — ab seedha point pe aata hoon — tu fail hai 😂😈",
        "⚡ ULTRA BLAST — teri timeline pe aaya — nahi ruk sakta 💥🌪️",
        "🌪️ Beta ultra mein aake teri baat karo — nahi aata toh seedha ja 💀🔥",
        "⚡ Yeh ultra war hai — aur teri taraf se koi nahi 😂😈",
        "🌪️ ULTRA FINAL — bas yahi hoga — accept kar 💀⚡",
        "⚡ Beta ultra strike complete — check teri status 😹🔥",
        "🌪️ Ultra mode mein log surrender karte hain — tujhe bhi karna hoga 😈⚡",
        "⚡ Yeh ultra punishment nahi — tutorial hai teri life ka 😂💀",
        "🌪️ ULTRA JUDGEMENT — teri har move judged ho rahi hai 🔥⚡",
        "⚡ Beta ultra mein ek cheez — main hoon aur tu nahi rahe 😈🌪️",
        "🌪️ Ultra mode completed — teri side destroyed 💀😂",
        "⚡ Yeh ultra attack ka last wave hai — teri koi repair nahi 😹🔥",
        "🌪️ ULTRA END — teri war khatam teri taraf se flag gira 😈⚡",
        "⚡ Beta ultra mein aana tha — rona nahi tha — par dono kiye 😂💀",
    ]

    # ─── GOD WAR LIST (50 texts) ───
    godwar_list = [
        "👑 GOD MODE — tu mortal hai mujhse ladhne ki aukat nahi 😈🔥",
        "🌟 Main GOD WAR mein hoon — teri poori bloodline haari 💀⚡",
        "👑 Beta God level pe welcome — nahi samjha toh nahi samjha 😂😈",
        "🌟 GOD FURY — sun raha hai na? Yeh teri calling hai 🔥💀",
        "👑 Main woh hoon jis se God bhi seekhta hai war 😎⚡",
        "🌟 Beta God war mein aaja — tujhe enlightenment milega 😂🔥",
        "👑 GOD LEVEL ATTACK — teri sari defenses dust hain 💀😈",
        "🌟 Main tujhe war mein nahi involve karta — tujhe demo dikhata hoon 😎⚡",
        "👑 Beta GOD mode — yeh teri life pe trailer tha 🔥😂",
        "🌟 GOD WAR declaration — teri surrender automatically process hogi 💀😈",
        "👑 Mujhse God war karta hai — bhai apni aukat dekh pehle 😹🌟",
        "🌟 Beta yeh God ki territory hai — tujhe clearance nahi 😈🔥",
        "👑 GOD RAID — tune invite nahi kiya tha — main khud aaya 💀⚡",
        "🌟 God level pe destruction toh ek ritual hai — tu shikaar hai 😂😈",
        "👑 Beta GOD WAR mein mercy nahi hoti — yaad rakhna 🔥💀",
        "🌟 Main GOD hoon — tujhse sirf proof nahi — demonstration 😎⚡",
        "👑 GOD FURY — teri poori defence grid fail ho gayi 😂🌟",
        "🌟 Beta tu GOD war ke eligible nahi — neeche jaake pehle seedh ho 💀😈",
        "👑 GOD LEVEL ROAST — teri existence ko judge kar raha hoon 🔥😂",
        "🌟 Main GOD mein aaya — teri poori team disqualified 😈⚡",
        "👑 Beta GOD war ka ek hi rule — mera wins 💀🌟",
        "🌟 GOD MODE FINAL — teri sab pray kar rahi hai — tere liye 😂🔥",
        "👑 Main GOD war mein sirf ek baar aata hoon — yeh tha 😈💀",
        "🌟 Beta GOD ki bhasha — tu nahi samjhega 🔥⚡",
        "👑 GOD WRATH — teri aankh mein aansu aayenge meri victory pe 😂😈",
        "🌟 Main GOD hoon yahan — tujhe bhagwan bhi nahi bachayega 💀🔥",
        "👑 Beta GOD war mein aake cry mat karna 😹🌟",
        "🌟 GOD LEVEL — teri poori history erase — new game 😈⚡",
        "👑 Main GOD war mein tab aata hoon jab dushman deserve karta hai 🔥💀",
        "🌟 Beta GOD mode mein teri soch bhi haari 😂😈",
        "👑 GOD RAID COMPLETE — check teri position 💀🔥",
        "🌟 Main GOD hoon — isliye tujhe seriously le raha hoon briefly 😎⚡",
        "👑 Beta GOD war mein rules nahi hote — sirf results 😂🌟",
        "🌟 GOD FURY UNLEASHED — ab teri timeline pe aa raha hoon 💀😈",
        "👑 Main GOD level pe operate karta hoon — tu tutorial mein hai 🔥⚡",
        "🌟 Beta GOD war ka last chapter — teri story yahan khatam 😂💀",
        "👑 GOD MODE — tujhe itna marunga ke tujhe khud samajh aayega 😈🌟",
        "🌟 Main GOD war mein hoon — tu still login attempt mein 🔥😂",
        "👑 Beta GOD level destroy — teri poori team silent hai 💀⚡",
        "🌟 GOD WAR — yeh nahi tha teri plan mein — par mera tha 😈😂",
        "👑 Main GOD hoon — mercy nahi hai yahan — documentation nahi meri 🔥💀",
        "🌟 Beta GOD level baat — teri aukat sun lene ki nahi ⚡😈",
        "👑 GOD WAR OVER — teri side: zero GOD side: everything 😂🌟",
        "🌟 Main GOD mode mein hoon — tujhe pata bhi nahi 💀🔥",
        "👑 Beta GOD war mein aake tujhe pehle proof karna hoga — nahi kar sakta 😈⚡",
        "🌟 GOD FINAL BLOW — yeh tha — enjoy kar teri haari 😂💀",
        "👑 Main GOD hoon — teri war meri relaxation thi 🔥😎",
        "🌟 Beta GOD mode ACTIVATED — teri poori chat screenshot ho rahi hai 😹💀",
        "👑 GOD WAR — sirf GOD jeette hain — aur GOD main hoon 😈⚡",
        "🌟 Beta GOD war ka tutorial yaad rakho — yeh tha 😂👑",
    ]

    # ─── COMBO RAID LIST (50 texts) ───
    combo_list = [
        "💥⚔️🔥 COMBO HIT — reply + roast + flag + react sab ek saath 😈💀",
        "🌪️💣👑 TRIPLE COMBO — teri sab kuch ek hi shot mein 😂⚡",
        "💥🔥😈 COMBO ATTACK — nahi rokna kisi ke liye bhi 💀🌪️",
        "⚔️💣🌟 Yeh combo hai — tu already down hai teri counting shuru 😂🔥",
        "🌪️😈💀 MEGA COMBO — tera sara defense ek message mein finish 😹⚡",
        "💥⚡👑 Combo level ULTRA — teri koi move kaam nahi ayegi 🔥😂",
        "⚔️🔥😹 COMBO RAIN — jab bhi message karega — combo activate 💀🌪️",
        "🌪️💣😈 Beta yeh combo nahi — yeh tujhe samjhaane ka tarika hai 😂⚡",
        "💥👑🔥 GRAND COMBO — teri poori squad aaj haari 😈💀",
        "⚔️🌪️😂 Combo attack engage — ab teri duniya theek nahi hogi 🔥💣",
        "💀⚡💥 COMBO BLAST — every message ek new problem tera 😹😈",
        "🔥🌪️⚔️ Beta COMBO mein teri sochi bhi counted hai 😂💀",
        "😈💣👑 COMBO FINISHER — teri team tujhe chhod ke bhaag gayi ⚡🔥",
        "💥🔥😹 Yeh combo teri life ka worst decision yaad karayega 😈🌪️",
        "⚔️💀🌟 COMBO CHECK — teri reply ka wait nahi — next combo ready 😂⚡",
        "🌪️😈💣 Beta combo mein teri sab cheez shaamil hai — teri galti bhi 🔥💀",
        "💥⚡🔥 ULTIMATE COMBO — teri existence challenged hai 😹😂",
        "⚔️👑😈 Combo attack — ek aaya aur sab le gaya 💀🌪️",
        "🌪️💥😂 Beta COMBO FURY — tujhe recover karne ki zaroorat nahi rahi 🔥⚡",
        "💣🔥👑 COMBO FINALE — teri story ka end likha ja raha hai 😈💀",
        "⚔️💀😹 Yeh combo tujhpe dedicated hai — enjoy kar 🌪️⚡",
        "🌪️😈🔥 COMBO STORM — har cheez teri toot rahi hai 💥😂",
        "💀⚡💣 Beta COMBO mein koi block kaam nahi aata 😹🔥",
        "🔥👑🌪️ COMBO TRIGGER — teri sab mute hone chahiye 😈💀",
        "💥😂⚔️ COMBO RAID — pehli baar nahi — par yaadgaar hai 🌪️⚡",
        "😈💣🔥 Beta COMBO kar ke dekh — apni taraf se 😂💀",
        "⚡🌪️😹 COMBO OVERDRIVE — tujhe pause bhi nahi milega 🔥😈",
        "💀💥👑 Yeh COMBO tera time waste hai — mera fun 😂⚔️",
        "🌪️⚔️😈 COMBO LAUNCH — teri trajectory down hai 🔥💣",
        "💥😹🌟 Beta COMBO mein aake sab kuch kaata — kuch nahi bachega 💀😂",
        "🔥😈💣 COMBO PUNISHMENT — teri har galti ka charge add ho raha hai ⚡🌪️",
        "⚔️💀😂 Yeh COMBO tera tutorial tha — fail ho gaya 🔥💥",
        "🌪️⚡😈 COMBO FINISH — teri team ki condolences le aata hoon 😹💀",
        "💥👑🔥 Beta COMBO LOADED — sab teri taraf aim hai 😂😈",
        "⚔️💣🌪️ COMBO EXPLOSION — teri har cheez gone 💀⚡",
        "😈🔥💀 Beta yeh COMBO teri poori chat ka summary hai 😹🌪️",
        "💥⚡😂 GRAND COMBO RELEASE — tujhe mera response nahi chahiye — aata hai 🔥😈",
        "🌪️💣👑 COMBO RAIN — teri timeline pe aa raha hoon 💀⚔️",
        "⚡🔥😹 Beta COMBO engage — teri soch ke pehle message aa gaya 😈🌪️",
        "💥😈⚔️ MEGA COMBO — tujhe pehle bola tha — nahi maana 💀🔥",
        "🌪️💀😂 COMBO LOCKED — teri taraf se no escape 😈⚡",
        "🔥⚔️💣 Beta COMBO mein sab kuch plan tha — tujhe nahi pata tha 😹💀",
        "💥🌪️😈 COMBO BURST — teri poori squad silent ho gayi 🔥⚡",
        "⚡💀🔥 Yeh COMBO teri poori history ka audit tha 😂😈",
        "🌪️💥👑 COMBO COMPLETE — teri side: nothing ours: everything 💀🔥",
        "😈⚔️😹 Beta COMBO mein aake pata chala — tujhe try mat karna chahiye tha 🌪️⚡",
        "💀🔥💥 COMBO FINAL WAVE — last chance surrender kar le 😂😈",
        "⚡🌪️👑 Yeh COMBO nahi tha — practice session tha tera against 😹💀",
        "💥😈🔥 COMBO OVER — teri wahi condition jo socha tha 🌪️⚡",
        "⚔️💀😂 MEGA COMBO DONE — shukriya tera — itna fun kabhi nahi tha 😈🔥",
    ]

    # ─── TROLL LIST (50 texts) ───
    troll_list = [
        "🤡 Bhai tujhe dekh ke lagta hai troll ka mascot tu hai 😂🔥",
        "😹 Tu itna troll hai ke khud ko pata nahi 💀🤡",
        "🤡 Teri baatein sun ke log seriously nahi lete — aur le bhi nahi chahiye 😂😹",
        "😹 Beta tu internet ka troll #1 candidate hai 💀🤡",
        "🤡 Tujhe real life mein bhi ignore karte honge log 😂🔥",
        "😹 Bhai teri comments section mein sabne dislike diya 👎🤡",
        "🤡 Tu troll karne ki koshish karta hai — khud troll bana rehta hai 😂💀",
        "😹 Teri troll game weak hai — aur weak troll game bhi troll hai 🤡🔥",
        "🤡 Beta jo tu sochta hai funny hai woh boring hai 😂😹",
        "😹 Bhai tera troll skill level: tutorial mode pe stuck 🤡💀",
        "🤡 Tu troll hai par original nahi — copy-paste troll 😂🔥",
        "😹 Teri trolling se logon ko secondhand embarrassment hoti hai 🤡😂",
        "🤡 Beta tujhe seriously lena — woh troll hoga apne aap pe 😹💀",
        "😹 Bhai tera meme quality — delete worthy 🤡😂",
        "🤡 Tu troll karta hai online — real duniya mein kaanta nahi milta 😹🔥",
        "😹 Beta teri har post pe raat ko cry karta hai 🤡💀",
        "🤡 Tujhe dekh ke pata chalta hai — internet access free nahi honi chahiye 😂😹",
        "😹 Bhai teri troll attempt genuine cringe hai 🤡🔥",
        "🤡 Tu troll ka wannabe version hai 😂💀",
        "😹 Beta asli troll woh hota hai jise pata nahi woh troll hai — tu wahi hai 🤡😂",
        "🤡 Bhai teri comments log copy karke dusron ko dikhate hain — example ke liye kya nahi karna chahiye 😹🔥",
        "😹 Tu troll karta hai par khud hi jal jaata hai 🤡💀",
        "🤡 Beta teri troll attempts fail hoti hain kyunki tujhe original hona chahiye 😂😹",
        "😹 Bhai seriously — apni energy sahi jagah lagao 🤡🔥",
        "🤡 Teri trolling mein timing nahi content nahi creativity nahi 😂💀",
        "😹 Beta tu woh insaan hai jo khud ko troll king samjhta hai — aur paida hota hai troll ke neeche 🤡😂",
        "🤡 Bhai tera troll fail isliye hota hai — genuine nahi hai 😹🔥",
        "😹 Tu troll karta hai aur end mein rota hai — classic 🤡💀",
        "🤡 Beta tujhe sun ke logon ko stress nahi hoti — pity hoti hai 😂😹",
        "😹 Bhai teri troll quality inspect hua — returned as defective 🤡🔥",
        "🤡 Tu original troll nahi — fan-made version hai 😂💀",
        "😹 Beta teri trolling attempt mein best cheez — mujhe engage nahi karta 🤡😂",
        "🤡 Bhai teri presence troll community ke liye embarrassment hai 😹🔥",
        "😹 Tu troll karta hai aur log silent ho jaate hain — cringe se 🤡💀",
        "🤡 Beta teri troll ka response — ignore — kyunki deserve nahi karta 😂😹",
        "😹 Bhai tera troll skill tree mein sirf ek node hai — aur woh bhi locked hai 🤡🔥",
        "🤡 Tu troll ka demo version hai — full version nahi aaya 😂💀",
        "😹 Beta trolling seekh pehle phir aa — abhi tu syllabus mein nahi hai 🤡😂",
        "🤡 Bhai teri baatein sun ke log empathy feel karte hain — tere liye 😹🔥",
        "😹 Tu troll nahi — annoying hai — alag concept hai 🤡💀",
        "🤡 Beta tera troll game 0/10 — ek baar apni chat history padh 😂😹",
        "😹 Bhai tu sirf apna time barbad kar raha hai — mera nahi 🤡🔥",
        "🤡 Teri troll attempt ek baar bhi hit nahi hui — streak: 0 😂💀",
        "😹 Beta tera troll unprovoked aur uninspired tha 🤡😂",
        "🤡 Bhai tu troll ke bhi standards neeche hai 😹🔥",
        "😹 Teri trolling see aur feel karna — dono experience kharab hain 🤡💀",
        "🤡 Beta teri troll ne sirf yeh prove kiya — tujhe better kaam dhundhna chahiye 😂😹",
        "😹 Bhai troll mein skill hoti hai — teri mein nahi 🤡🔥",
        "🤡 Tu troll hai aur tera troll bhi troll hai — recursion 😂💀",
        "😹 Beta ek advice — yeh mat kar — seriously apni life mein focus kar 🤡😎",
    ]

    # ─── SHAME LIST (50 texts) ───
    shame_list = [
        "😤 Sharam kar — itna gira hua kaam karte kaise hain tum log 🔥💀",
        "🙅 Bhai teri harkat dekh ke pura group sharam se doob gaya 😂😤",
        "😤 Yeh sab karke tujhe pride feel hoti hai? Really? 💀🔥",
        "🙅 Beta teri harkaten dekh ke maa baap sharmayenge 😂😤",
        "😤 Sharam nahi hai tujhe bilkul — clearly 💀😹",
        "🙅 Bhai itna gira hua kaam dekh ke log muh fer lete hain 😤🔥",
        "😤 Tu itna neeche gira — zameen bhi neeche ho gayi 💀😂",
        "🙅 Beta sharam bhi nahi aata aisa karte hue 😤😹",
        "😤 Yeh harkat dekh ke lagta hai — tujhe value kisi ne nahi sikhaya 💀🔥",
        "🙅 Bhai log tujhe dekh ke aankhein pher lete hain — soch kya kar raha hai 😤😂",
        "😤 Teri galti nahi — environment ki galti — par ab waqt hai change ka 💀😹",
        "🙅 Beta sharam isliye nahi aati kyunki sharam feel karna seekha nahi 😤🔥",
        "😤 Yeh kaam karke tujhe khushi mili? Toh mujhe tujhse zyada chinta hai 💀😂",
        "🙅 Bhai teri harkat pura record hai — aur yeh record kharab hai 😤😹",
        "😤 Tu sochta hai koi dekh nahi raha — sab dekh rahe hain 💀🔥",
        "🙅 Beta aisa behave karta hai — khud se bhi embarrassing lagta hai tu 😤😂",
        "😤 Yeh sab dekh ke lagta hai — teri parwarish kahan gayi 💀😹",
        "🙅 Bhai teri harkaton ka hisaab hoga — aaj nahi toh kal 😤🔥",
        "😤 Tu sharminda nahi hai — woh most shameful cheez hai 💀😂",
        "🙅 Beta logo ne tujhe judge kiya — kyunki tune judge hone wala kaam kiya 😤😹",
        "😤 Yeh bura kaam karke tujhe kya mila — kuch nahi — bas naam barbad 💀🔥",
        "🙅 Bhai sharam karo — itna toh haq hai tumhara 😤😂",
        "😤 Tu yahan cool lagne ki koshish mein sharminda ho gaya 💀😹",
        "🙅 Beta ghalat rasta chhod — vapas aa 😤🔥",
        "😤 Yeh sab karke teri image bani hai — worst category mein 💀😂",
        "🙅 Bhai teri harkat ka review — 0 stars — do not recommend 😤😹",
        "😤 Tu itna neeche gira — recovery mushkil lagti hai 💀🔥",
        "🙅 Beta tujhe samjhana waqt waste hai — par try kar raha hoon 😤😂",
        "😤 Yeh sab dekh ke mujhe tujhse zyada tujhpe gussa nahi — hairaani hai 💀😹",
        "🙅 Bhai sharam se doob — par us mein bhi tujhe help chahiye shayad 😤🔥",
        "😤 Teri harkat ek lesson hai — dusron ke liye kya nahi karna chahiye 💀😂",
        "🙅 Beta teri yeh sab dekh ke khud bhi tujhse door rehna chahta hoon 😤😹",
        "😤 Yeh gaaliyaan nahi — sirf reality check hai 💀🔥",
        "🙅 Bhai sharam tab aati hai jab insaan mein insaniyat hoti hai 😤😂",
        "😤 Tu ek example bana diya khud ko — negative example 💀😹",
        "🙅 Beta tujhe ek baar ruk ke soochna chahiye tha — nahi soocha 😤🔥",
        "😤 Yeh sab karke tu yahan hai — aur sochta hai main galat hoon? 💀😂",
        "🙅 Bhai itna toh bata — tujhe kaisa feel hota hai yeh sab karne ke baad 😤😹",
        "😤 Tu sharminda nahi — tujhe sharminda feel karna chahiye 💀🔥",
        "🙅 Beta yeh rasta galat hai — abhi bhi change ho sakta hai 😤😂",
        "😤 Yeh sab khud se bura nahi tha — tu tha 💀😹",
        "🙅 Bhai teri harkaton ka real world impact sun — sab tujhse dur hain 😤🔥",
        "😤 Tu soch raha hai main overreact kar raha hoon — par tujhe hisaab hoga 💀😂",
        "🙅 Beta tujhe pata hai tu kya kar raha hai — aur phir bhi kar raha hai 😤😹",
        "😤 Yeh sharm ki baat hai — aur tujhe realize karna chahiye 💀🔥",
        "🙅 Bhai tujhe mirror mein dekhna chahiye — ek baar 😤😂",
        "😤 Tu itna bura nahi hai — par yeh kaam bura tha 💀😹",
        "🙅 Beta sharam isliye nahi aati — kyunki tu sochta nahi consequences ke baare mein 😤🔥",
        "😤 Yeh moment tera lowest point hai — aur abhi bhi jaag sakta hai 💀😂",
        "🙅 Bhai aaj ek kaam kar — sharminda ho aur badal — bas itna chahiye 😤😎",
    ]

    # ─── FIRE LIST (50 texts) ───
    fire_list = [
        "🔥 FIRE MODE — teri sab cheez jal rahi hai 😈⚡",
        "🔥🔥 Double fire — tujhe bachaane ka option nahi 💀😂",
        "🔥 Teri har baat pe fire respond karenge — ready? 😈⚡",
        "🔥 Bhai FIRE unleashed — tujhe pata bhi nahi kya aaya 💀😂",
        "🔥 Fire level 10 — teri poori existence threatened 😈🌪️",
        "🔥 Beta teri baatein fire se nahi — mere se jali 💀😂",
        "🔥 FIRE STORM — teri location traced — figuratively 😈⚡",
        "🔥 Bhai mere fire pe paani mat daal — gasoline hai 💀🔥",
        "🔥 Teri baat pe FIRE response — tu ready tha? 😂😈",
        "🔥 Beta ek cheez tujhe batata hoon — yeh fire hai — bhaag ja 💀⚡",
        "🔥 FIRE DROP — teri sab baatein ash ho gayi 😈😂",
        "🔥 Bhai fire mein kaun jata hai? Tu gaya — khud 💀🔥",
        "🔥 Tera attitude fire pe throw kiya — zyada jala 😈⚡",
        "🔥 Beta fire mode mein teri har line ka jawab ek blaze 💀😂",
        "🔥 FIRE BURST — teri defense melt ho gayi 😈🌪️",
        "🔥 Bhai jab fire aata hai toh sab hatate hain — tujhe bhi hatna chahiye 💀😂",
        "🔥 Fire aaya — teri side pe — enjoy karo 😈⚡",
        "🔥 Beta fire nahi karunga — already ka gaya 💀😂",
        "🔥 BLAZING RESPONSE — teri cheez pe aag — already 😈🔥",
        "🔥 Bhai teri poori chat fire ke baad debris hai 💀⚡",
        "🔥 Fire level MAXIMUM — teri area evacuated 😈😂",
        "🔥 Beta fire se darr — yeh meri territory hai 💀🔥",
        "🔥 FIRE ATTACK RESPONSE — yeh tera last message tha? Nahi? Theek hai 😈⚡",
        "🔥 Bhai fire mein koi nahi bachta — sab jal jaate hain 💀😂",
        "🔥 Teri ego fire pe rakh di — gone in seconds 😈🔥",
        "🔥 Beta fire drop — tujhe rona mat — khud aaya tha 💀⚡",
        "🔥 FIRE FINISHER — teri poori team aag mein 😈😂",
        "🔥 Bhai mere fire ke saamne tera ice melts instantly 💀🔥",
        "🔥 Fire mode — tera surrender nahi aaya? Interesting 😈⚡",
        "🔥 Beta fire se mujhe dar nahi — main fire hoon 💀😂",
        "🔥 BLAZING FURY — teri existence burning 😈🌪️",
        "🔥 Bhai teri shikayat fire pe rakh di — dissolve ho gayi 💀😂",
        "🔥 Fire response — tujhe ek hi chahiye tha — yeh lo 😈⚡",
        "🔥 Beta mere fire se bach ke gaya toh winner — nahi gaya toh obvious 💀🔥",
        "🔥 FIRE FINALE — teri poori side: ashes 😈😂",
        "🔥 Bhai fire mein aake cool lagta hai — tujhe pata nahi 💀⚡",
        "🔥 Teri har weakness fire pe react karti hai — too many reactions 😈😂",
        "🔥 Beta fire mein aana galat tha — par aaya toh hai 💀🔥",
        "🔥 MEGA FIRE RAID — teri timeline pe aaya — stay 😈⚡",
        "🔥 Bhai fire aur tu — bad combination 💀😂",
        "🔥 Fire mode COMPLETE — teri side nothing remaining 😈🌪️",
        "🔥 Beta fire se pehle socha nahi — ab sochta hai par late hai 💀😂",
        "🔥 FIRE STORM COMPLETE — tujhe mujhse distance rakhni chahiye thi 😈⚡",
        "🔥 Bhai fire mein kabhi koi jeet nahi sakta — tu jeetha? Nahi 💀🔥",
        "🔥 Beta teri baat fire pe: ash 😈😂",
        "🔥 FIRE LEVEL OVER 9000 — teri side zero se bhi neeche 💀⚡",
        "🔥 Bhai fire mein aake puchha kya tha? Bhool gaya — fire ne bhula diya 😈😂",
        "🔥 Fire drop FINAL — teri poori team scattered 💀🔥",
        "🔥 Beta fire se bacha nahi — fire ne tujhe dhundha 😈⚡",
        "🔥 🔥 FIRE OVER — teri side: lesson learned? Hope so 💀😂",
    ]

    # ─── DEVIL LIST (50 texts) ───
    devil_list = [
        "😈 DEVIL MODE — yahan woh aaya hai jo tujhe deserve karta hai 🔥💀",
        "😈 Beta main devil nahi — main tera worst nightmare hoon 🔥⚡",
        "😈 Devil raid activate — teri poori timeline disturbed 💀😂",
        "😈 Bhai devil pe hath lagaya — ab bhog 🔥💥",
        "😈 DEVIL FURY — teri sab cheez ek baar mein 💀⚡",
        "😈 Beta devil ke saamne hum sab khiladi hain — tu beginner 🔥😂",
        "😈 DEVIL ATTACK — teri defense devil ke touch se fail 💀😈",
        "😈 Bhai devil mode mein koi safe nahi — tu bhi nahi 🔥⚡",
        "😈 Teri galti — devil ko challenge karna 💀😂",
        "😈 Beta devil ki bhasha — punishment aur reward — tu punishment mein hai 🔥😈",
        "😈 DEVIL LEVEL RAGE — teri poori life on line 💀⚡",
        "😈 Bhai devil se lad ke koi nahi jeeta — tu bhi nahi jeetega 🔥😂",
        "😈 Devil mode — tera sab kuch noted — sab 💀😈",
        "😈 Beta DEVIL FIRE — teri poori duniya burn 🔥⚡",
        "😈 DEVIL RAID COMPLETE — tujhe koi nahi bachayega 💀😂",
        "😈 Bhai devil teri har move pe already plan bana chuka 🔥😈",
        "😈 Devil mode — tera future bleak — teri choice thi 💀⚡",
        "😈 Beta devil ne tujhe select kiya — koi bada reason hoga 🔥😂",
        "😈 DEVIL STORM — teri poori squad disbanded 💀😈",
        "😈 Bhai devil ke game mein tera turn tha — abhi mera 🔥⚡",
        "😈 Devil raid engage — now teri responsibility 💀😂",
        "😈 Beta devil level punishment — tujhse tune karaya tha 🔥😈",
        "😈 DEVIL ZONE — nikal ja nahi toh devil ka guest ban 💀⚡",
        "😈 Bhai devil hamesha sunta hai — teri bhi sun li 🔥😂",
        "😈 Devil mode ACTIVATED — teri poori timeline hijacked 💀😈",
        "😈 Beta devil ke saamne sirf ek option — respect ya suffer 🔥⚡",
        "😈 DEVIL FINAL BLOW — teri defense completely gone 💀😂",
        "😈 Bhai devil ne decide kiya — teri loss is inevitable 🔥😈",
        "😈 Devil mein aake dekha — tu deserving nahi tha challenge ka 💀⚡",
        "😈 Beta DEVIL RAIN — teri har cheez soaked in fire 🔥😂",
        "😈 DEVIL vs YOU — spoiler: devil wins 💀😈",
        "😈 Bhai devil ke saamne teri prayers bhi kaam nahi aate 🔥⚡",
        "😈 Devil mode — teri weak spots identified — attack 💀😂",
        "😈 Beta devil ki nazar se tu nahi chhupta 🔥😈",
        "😈 DEVIL JUDGMENT — teri poori history reviewed — verdict: guilty 💀⚡",
        "😈 Bhai devil ki duniya mein tu tourist tha — time up 🔥😂",
        "😈 Devil fury — tere steps already tracked hain 💀😈",
        "😈 Beta DEVIL COUNTER — teri har move ka counter ready tha 🔥⚡",
        "😈 DEVIL FINISH — teri game over — my game continues 💀😂",
        "😈 Bhai devil mode se nikalna — tujhe option nahi 🔥😈",
        "😈 Devil attack — teri soul targeted — figuratively 💀⚡",
        "😈 Beta devil ne kaha — teri aukat nahi — aur devil galat nahi hota 🔥😂",
        "😈 DEVIL STORM OVER — teri side: scorched earth 💀😈",
        "😈 Bhai devil ke rules simple hain — tu follow nahi kiya 🔥⚡",
        "😈 Devil raid — teri position compromised — retreat 💀😂",
        "😈 Beta DEVIL mein aake rota mat — khud aaya tha 🔥😈",
        "😈 DEVIL WAVE — teri har defence erased 💀⚡",
        "😈 Bhai devil ka favorite — log jo khud ko smart samjhte hain — tu 🔥😂",
        "😈 Devil mode DONE — check teri condition 💀😈",
        "😈 Beta devil ne aaj tujhe yaadgaar bana diya — wrong reasons se 🔥⚡",
    ]

    # ─── KARMA LIST (50 texts) ───
    karma_list = [
        "☯️ Karma aaya — teri sab harkat ka hisaab ho raha hai 🔥💀",
        "☯️ Beta karma kisi ki nahi sunta — teri bhi nahi 😂⚡",
        "☯️ KARMA STRIKE — tune jo kiya woh teri taraf wapas aaya 🔥😈",
        "☯️ Bhai karma judge nahi karta — deliver karta hai 💀😂",
        "☯️ Karma mode activate — teri sab galtiyan wapas aa rahi hain 🔥⚡",
        "☯️ Beta karma tujhe bhool nahi gaya — yaad rakha tha 😂💀",
        "☯️ KARMA DELIVERY — teri harkat ka package arrive ho gaya 🔥😈",
        "☯️ Bhai karma se koi nahi bachta — tu bhi nahi bachega 💀⚡",
        "☯️ Karma tujhe dhundh raha tha — dhundh liya 🔥😂",
        "☯️ Beta karma aata hai jab expect nahi karte — sun le 😂💀",
        "☯️ KARMA HITS DIFFERENT — teri sab cheez wapas 🔥⚡",
        "☯️ Bhai karma teri priority nahi thi — karma mein tu priority hai 😂💀",
        "☯️ Karma cycle complete — tune jo kiya tune hi bhoga 🔥😈",
        "☯️ Beta karma slow hota hai par sure hota hai — yeh sure tha 💀⚡",
        "☯️ KARMA CALL — teri line pe aa gaya 🔥😂",
        "☯️ Bhai karma mein koi error nahi — teri galti recorded thi 😂💀",
        "☯️ Karma teri taraf waapis — enjoy 🔥⚡",
        "☯️ Beta karma tera address jaanta tha 😂💀",
        "☯️ KARMA FINAL — teri poori account balance zero 🔥😈",
        "☯️ Bhai karma se lad nahi sakte — tu chhupa nahi karma se 💀⚡",
        "☯️ Karma strike — tune deserve kiya — mila 🔥😂",
        "☯️ Beta karma ko excuse nahi deta — sirf result deta hai 😂💀",
        "☯️ KARMA STORM — teri sab beizzati aaj ekatha aayi 🔥⚡",
        "☯️ Bhai karma tujhse behtar account maintain karta hai 😂💀",
        "☯️ Karma mein tera account — overdraft mein hai 🔥😈",
        "☯️ Beta karma ki speed teri speed se faster hai 💀⚡",
        "☯️ KARMA BLAST — teri sab cheezon ka hisaab 🔥😂",
        "☯️ Bhai karma ko pata tha tune kya kiya — sab record mein hai 😂💀",
        "☯️ Karma kisi pe bhi nahi rulta — teri bhi nahi 🔥⚡",
        "☯️ Beta karma tera future nahi — karma tera present hai 😂💀",
        "☯️ KARMA INVOICE — teri sab galtiyon ka bill aa gaya 🔥😈",
        "☯️ Bhai karma mein koi discount nahi milta — full price pay 💀⚡",
        "☯️ Karma delivered — tune jo bheja wahi mila 🔥😂",
        "☯️ Beta karma tujhse kisi ki nahi sunta — seedha deliver karta hai 😂💀",
        "☯️ KARMA FULL CIRCLE — teri sab harkat ghumke teri hi taraf aayi 🔥⚡",
        "☯️ Bhai karma teri taraf — aur tu prepared nahi tha 😂💀",
        "☯️ Karma hit kiya — tujhe pata tha aayega — aaya 🔥😈",
        "☯️ Beta karma mein interest bhi hota hai — tera compound ho gaya 💀⚡",
        "☯️ KARMA COMPLETE — lesson mila? 🔥😂",
        "☯️ Bhai karma ne tujhe select kiya — deservingly 😂💀",
        "☯️ Karma tujhe yaad dila raha hai — tune kya kiya tha 🔥⚡",
        "☯️ Beta karma ki awaaz nahi hoti — par result loud hota hai 😂💀",
        "☯️ KARMA RESPONSE — teri har cheez ka seedha jawab 🔥😈",
        "☯️ Bhai karma ki list mein tu first position pe tha 💀⚡",
        "☯️ Karma tujhe bhool nahi gaya — teri galti note thi 🔥😂",
        "☯️ Beta karma aur tu — aaj inka meetup schedule tha 😂💀",
        "☯️ KARMA WRAP UP — teri life lesson: yeh tha 🔥⚡",
        "☯️ Bhai karma ne apna kaam kiya — efficient tha 😂💀",
        "☯️ Karma strike final — teri sab cheez balanced ho gayi — zero pe 🔥😈",
        "☯️ Beta karma yaad rakhna — abhi bhi teri account open hai ☯️😂",
    ]

    # ─── GHOST LIST (50 texts) ───
    ghost_list = [
        "👻 GHOST MODE — tujhe pata bhi nahi kab aaya 😂💀",
        "👻 Beta ghost ki tarah silently teri sab cheez note kar liya 🔥😈",
        "👻 GHOST RAID — teri timeline pe tha tu socha nahi 💀⚡",
        "👻 Bhai ghost mode mein sab kuch possible hai — teri nazar se baahar 😂🔥",
        "👻 Ghost strike — teri sab cheez read — tujhe pata nahi 💀😈",
        "👻 Beta ghost se koi nahi chhupta — teri history meri hai 😂⚡",
        "👻 GHOST ATTACK — teri weaknesses identified without you knowing 🔥💀",
        "👻 Bhai ghost mein aaya — teri sab dekha — wapas aaya 😈😂",
        "👻 Ghost mode — tu sooye hua tha main active tha 💀⚡",
        "👻 Beta ghost ki tarah aa aur ja — par lesson chhod 🔥😂",
        "👻 GHOST OBSERVATION — teri sab cheez monitored 💀😈",
        "👻 Bhai ghost ne sab dekha — teri harkaten recorded 😂⚡",
        "👻 Ghost strike final — teri poori plan exposed 🔥💀",
        "👻 Beta ghost mode mein tera koi secret nahi raha 😈😂",
        "👻 GHOST RAID COMPLETE — teri sab cheez ghost ke paas 💀⚡",
        "👻 Bhai ghost tujhse zyada mobile tha 🔥😂",
        "👻 Ghost ne teri sab sun li — seedha sun li 💀😈",
        "👻 Beta ghost se koi hidden nahi — tera bhi nahi 😂⚡",
        "👻 GHOST FINAL — teri sab expose ho gayi silently 🔥💀",
        "👻 Bhai ghost mein ek power hai — invisibility — jo tujhpe use ki 😈😂",
        "👻 Ghost mode — teri baat sun ke ghost ne judge kiya 💀⚡",
        "👻 Beta ghost aaya aur teri sab cheez log kar ke gaya 🔥😂",
        "👻 GHOST PRESENCE — tu feel kar sakta hai par dekh nahi sakta 💀😈",
        "👻 Bhai ghost ne tujhe 24/7 observe kiya — teri knowledge ke bina 😂⚡",
        "👻 Ghost strike — teri poori defense bypass ho gayi 🔥💀",
        "👻 Beta ghost report taiyaar hai — teri life ka full audit 😈😂",
        "👻 GHOST RETURN — wapas aaya — aur tujhe leke ja raha hoon 💀⚡",
        "👻 Bhai ghost ki tarah — nazar nahi aaya par haraaya zaroor 🔥😂",
        "👻 Ghost mode — teri conversations screenshotted 💀😈",
        "👻 Beta ghost ke saamne teri poori timeline open book 😂⚡",
        "👻 GHOST DAMAGE — tujhe pata bhi nahi kya hua 🔥💀",
        "👻 Bhai ghost ki speed mein teri poori history read 😈😂",
        "👻 Ghost raid — teri sab log ki gayi 💀⚡",
        "👻 Beta ghost tujhse pehle arrive kiya — always 🔥😂",
        "👻 GHOST NETWORK — teri sab moves already anticipated 💀😈",
        "👻 Bhai ghost ne tujhe dost banaya — tujhe pata hi nahi chala 😂⚡",
        "👻 Ghost mode complete — teri sab information gathered 🔥💀",
        "👻 Beta ghost tera shadow tha — teri knowledge ke bina 😈😂",
        "👻 GHOST INTEL — teri ek bhi move safe nahi thi 💀⚡",
        "👻 Bhai ghost ke saamne tera defense transparent tha 🔥😂",
        "👻 Ghost final message — sun le — yeh tha 💀😈",
        "👻 Beta ghost raid done — teri sab cheez: compromised 😂⚡",
        "👻 GHOST VANISH — gaya aur teri legacy chhod gaya — for the wrong reasons 🔥💀",
        "👻 Bhai ghost teri poori situation samajh gaya — tu abhi samjha 😈😂",
        "👻 Ghost mode — tera sab kuch pehle se predict tha 💀⚡",
        "👻 Beta ghost ki tarah observe kiya — teri sab weakness note 🔥😂",
        "👻 GHOST COMPLETE — teri poori profile analyzed — done 💀😈",
        "👻 Bhai ghost ne tujhe deliver kiya — message: tu predictable hai 😂⚡",
        "👻 Ghost raid FINAL — enjoy the lesson 🔥💀",
        "👻 Beta ghost ne sun liya — ab teri galti public domain mein hai 😈😂",
    ]

    # ─── LEGEND LIST (50 texts) ───
    legend_list = [
        "👑 LEGEND MODE — tujhse baat karna mera time nahi — par exception 😎🔥",
        "👑 Beta legend ne tujhe notice kiya — galat kaam ke liye 😂💀",
        "👑 LEGEND STRIKE — teri poori position legend ne handle ki 😎⚡",
        "👑 Bhai legend ke saamne teri sab bakwaas — sirf noise 🔥😂",
        "👑 Legend mode — main aaya — tu already haara 😎💀",
        "👑 Beta LEGEND level pe tu exist nahi karta — par exception de raha hoon 😂⚡",
        "👑 LEGEND RAID — teri timeline pe aaya — yaad rahega 🔥😎",
        "👑 Bhai legend se lad ke jeeta kaun? Koi nahi — tu bhi nahi 💀😂",
        "👑 Legend status — tujhe challenge accept nahi karna tha 😎⚡",
        "👑 Beta legend aaya — teri poori squad bhaag gayi 🔥💀",
        "👑 LEGEND BLOW — teri defense — gone 😎😂",
        "👑 Bhai legend ki speed se teri situation analyze ho gayi 🔥⚡",
        "👑 Legend mode on — teri har move already countered 😎💀",
        "👑 Beta LEGEND ka ek rule — woh kabhi lose nahi karta 😂⚡",
        "👑 LEGEND FINISH — teri poori war — legend ki morning exercise thi 🔥😎",
        "👑 Bhai legend ko insult karna — teri worst idea thi 💀😂",
        "👑 Legend ne tujhe acknowledge kiya — that's it — teri privilege khatam 😎⚡",
        "👑 Beta legend ki taraf se — teri sab cheez ka answer: nahi 🔥💀",
        "👑 LEGEND STRIKE FINAL — teri poori side — taken care of 😎😂",
        "👑 Bhai legend se panga — teri bravery ya foolishness? 💀⚡",
        "👑 Legend mode — teri sab galtiyan noted — teri 🔥😎",
        "👑 Beta LEGEND ki baat sun — yeh advice nahi — judgment hai 😂💀",
        "👑 LEGEND RAID COMPLETE — tu ek example ban gaya — negative wala 😎⚡",
        "👑 Bhai legend ke saamne baat karte waqt soch lena tha 🔥😂",
        "👑 Legend status confirm — teri side: unconfirmed 💀😎",
        "👑 Beta LEGEND ne tujhpe ek second spend kiya — teri lucky day thi 😂⚡",
        "👑 LEGEND FURY — teri har defense melt 🔥😎",
        "👑 Bhai legend ka level dekh — aur apna dekh — gap samjha? 💀😂",
        "👑 Legend mode final — teri sab cheez — reviewed — rejected 😎⚡",
        "👑 Beta LEGEND mein sirf ek rule — excellence — teri cheez nahi 🔥💀",
        "👑 LEGEND FINAL MESSAGE — yahi tha — good luck 😎😂",
        "👑 Bhai legend se lad ke teri position — worse than before 💀⚡",
        "👑 Legend raid final wave — teri sab gone 🔥😎",
        "👑 Beta LEGEND ki mercy — tujhe yahan tak aane diya — bas 😂💀",
        "👑 LEGEND COMPLETE — teri story: cautionary tale ban gayi 😎⚡",
        "👑 Bhai legend ne tujhe ek lesson diya — free of charge 🔥😂",
        "👑 Legend mode — tu ek footnote hai meri history mein 💀😎",
        "👑 Beta LEGEND ka visit — teri timeline ka highlight — wrong reasons se 😂⚡",
        "👑 LEGEND OVER — teri war: history — meri war: ongoing 🔥😎",
        "👑 Bhai legend ke saamne tera struggle cute lagta hai 💀😂",
        "👑 Legend mode engaged — tujhe pata bhi nahi kab hua 😎⚡",
        "👑 Beta LEGEND ne tujhe prove kiya — teri theory wrong thi 🔥💀",
        "👑 LEGEND VERDICT — teri poori existence: could do better 😎😂",
        "👑 Bhai legend se seekh — agar seekh sakta hai 💀⚡",
        "👑 Legend raid — teri poori team acknowledged defeat 🔥😎",
        "👑 Beta LEGEND tujhe seriously leta nahi — par professionally handle karta hai 😂💀",
        "👑 LEGEND STAMP — teri chat: closed — meri: continuing 😎⚡",
        "👑 Bhai legend ne tujhe ek cheez diya — perspective — use kar 🔥😂",
        "👑 Legend mode OVER — teri loss: recorded — teri lesson: pending 💀😎",
        "👑 Beta LEGEND ki baat seedhi — tu meri league mein nahi — abhi 😂⚡",
    ]

    # ─── DOOM LIST (50 texts) ───
    doom_list = [
        "💀 DOOM activated — teri poori existence on countdown 🔥😈",
        "💀 Beta doom aaya — tera timer start ho gaya 😂⚡",
        "💀 DOOM STRIKE — teri poori defense wiped 🔥😈",
        "💀 Bhai doom se koi nahi bachta — teri bhi date aane wali thi 😂💀",
        "💀 Doom mode — teri sab cheez: scheduled for deletion 🔥⚡",
        "💀 Beta doom tera waqt dekh ke aaya — perfect timing 😂😈",
        "💀 DOOM RAID — teri poori squad: doomed 🔥💀",
        "💀 Bhai doom pe haath lagaya — yeh result expect karna chahiye tha 😂⚡",
        "💀 Doom finale — teri poori story: ended 🔥😈",
        "💀 Beta doom ki awaaz sunna nahi chahte log — teri aa gayi 😂💀",
        "💀 DOOM COMPLETE — teri sab cheez: finished 🔥⚡",
        "💀 Bhai doom tujhse pehle plan kar ke aaya tha 😂😈",
        "💀 Doom level CRITICAL — teri situation: hopeless 🔥💀",
        "💀 Beta doom ne tujhe select kiya — teri achievement nahi 😂⚡",
        "💀 DOOM COUNTDOWN — teri sab cheez: 3... 2... 1... done 🔥😈",
        "💀 Bhai doom mein rasta ek hi hota hai — neeche 😂💀",
        "💀 Doom activated — teri poori future: uncertain 🔥⚡",
        "💀 Beta doom ki language — teri samajh nahi aati — result aata hai 😂😈",
        "💀 DOOM FINAL — teri poori team: gone 🔥💀",
        "💀 Bhai doom aur tu — aaj ka meetup tera worst tha 😂⚡",
        "💀 Doom mode — tera har step: tracked 🔥😈",
        "💀 Beta doom ne teri position: permanent zero confirm ki 😂💀",
        "💀 DOOM RAIN — teri har cheez: destroyed 🔥⚡",
        "💀 Bhai doom mein mercy nahi hoti — teri request: denied 😂😈",
        "💀 Doom strike — teri sab galtiyan: collected 🔥💀",
        "💀 Beta doom clock — teri ticking: started 😂⚡",
        "💀 DOOM WAVE — teri poori defense: overwhelmed 🔥😈",
        "💀 Bhai doom ki speed mein teri situation resolve ho gayi — badly 😂💀",
        "💀 Doom verdict — teri case: closed — against you 🔥⚡",
        "💀 Beta doom se pehle sun: teri galti — doom aaya 😂😈",
        "💀 DOOM ARRIVAL — teri poori day ruined 🔥💀",
        "💀 Bhai doom ne tujhe apna project bana liya 😂⚡",
        "💀 Doom mode final — teri sab cheez: ash 🔥😈",
        "💀 Beta doom ki ek khasiyat — woh aata zaroor hai 😂💀",
        "💀 DOOM EXECUTION — teri poori plan: failed 🔥⚡",
        "💀 Bhai doom tera number leke aaya tha — mila 😂😈",
        "💀 Doom level MAX — teri recovery: impossible 🔥💀",
        "💀 Beta doom ki taraf se ek gift — teri haari 😂⚡",
        "💀 DOOM COMPLETE CYCLE — teri poori existence reset 🔥😈",
        "💀 Bhai doom tujhse better hai — wait nahi karta 😂💀",
        "💀 Doom mode — teri sab cheez: compromised 🔥⚡",
        "💀 Beta DOOM aur tu — tujhe jeetna tha par doom ka hi naam hai 😂😈",
        "💀 DOOM FINAL WAVE — teri sab: erased 🔥💀",
        "💀 Bhai doom ne tujhe memorable bana diya — galat reasons se 😂⚡",
        "💀 Doom activated final time — teri countdown: zero 🔥😈",
        "💀 Beta DOOM se seekhna tha — tujhe nahi tha pata ab hai 😂💀",
        "💀 DOOM OVER — teri side: collapsed — mine: standing 🔥⚡",
        "💀 Bhai doom ne tera chapter likh diya — R.I.P. chapter 😂😈",
        "💀 Doom final message — tujhe yaad rahega — sahi reasons se nahi 🔥💀",
        "💀 Beta DOOM complete — check teri condition — yahi tha 😂⚡",
    ]

    # ────────────────────────────────────────────────
    #                   JOKE / FUN CONTENT
    # ────────────────────────────────────────────────
    joke_list = [
        "Main apni life mein itna positive hoon... ki blood group bhi B+ hai! 😂",
        "Teacher: Kal absent kyun the? Student: Sir, mujhe bukhar tha. Teacher: Proof? Student: Aaj aa gaya na! 😹",
        "Santa: Main ghar ke bahar khada hun. Banta: Andar aa jao. Santa: Andar wala bhi main hoon! 🤣",
        "Meri girlfriend ne kaha — tujhse better koi nahi. Phir chali gayi. Better koi mila hoga shayad 😂",
        "Doctor: Patient ko hawa ki zaroorat hai. Nurse: Kya karein? Doctor: Fan on karo. Nurse: Ceiling se pakad ke? 😹",
        "Ghar mein sabse zyada kaam mera — internet chalaana! 😂",
        "Padhai karo beta future bright hoga. Maine padhi — future gaya andhera mein. Lying wasn't their first language 🤣",
        "Wo bolti hai 'I need space' — main bola ठीक है, NASA se contact karo! 😂",
    ]

    riddle_list = [
        "Kya cheez hai jo khata hai par pet nahi hota? — Aag (Fire) 🔥",
        "Woh kaunsi cheez hai jo bolta hai 'Main aaya' par nahi aata? — Kal (Tomorrow) ⏰",
        "Jitna zyada liya jaaye utna chhota hota hai — kya? — Ek gaddha (hole in the ground) 🕳️",
        "Mere paas aankhein hain par dekh nahi sakta — kya hoon main? — Sooee (needle) 🧵",
        "Vo kya cheez hai jo haath se chhoone pe bhi nahi lagti? — Khoobsoorti! 😄",
    ]

    fact_list = [
        "🧠 Insaan ka dimag 75% paani se bana hai!",
        "🐙 Octopus ke teen dil hote hain!",
        "🌙 Chand par mobile signal nahi hai — par WiFi aata hai ek satellite se! (Future plan 😂)",
        "🍯 Sahi tarike se rakha hua honey kabhi kharab nahi hota!",
        "⚡ Bijli ka ek bolt 5 times zyada garam hota hai sun ki surface se!",
        "🦈 Shark insaan se zyada purana hai — dinasors se bhi pehle!",
        "👁️ Insaan ki aankh 10 million rangon ko differentiate kar sakti hai!",
        "🐝 Ek machhar ek second mein 600 baar apne pankh hilata hai!",
    ]

    truth_list = [
        "Sach bolo — last baar kab jhooth bola tha? 🤥",
        "Teri life ka sabse bada secret kya hai jo kisi ko nahi pata? 🤫",
        "Kisi pe crush tha jo ab dost hai? 😳",
        "Kabhi kisi ki baat repeat ki thi jo confidence mein batai gayi thi? 😬",
        "Woh kaun hai jis par sabse zyada trust karte ho? ❤️",
        "Life mein sabse bada regret kya hai? 💭",
        "Kabhi class ya office se bina bataye bhaage ho? 😂",
    ]

    dare_list = [
        "Abhi apni maa ko call kar ke bol — 'Main tujhse pyaar karta hoon' 📞❤️",
        "Apni sabse embarrassing photo share kar group mein 📸😹",
        "Kisi bhi friend ko abhi message kar — 'Bhai mujhe pata chal gaya' — aur reaction dekho 😈",
        "10 seconds ke liye khud se hi baat karo — loud 🗣️",
        "Abhi ek push-up kar aur photo bhejo 💪",
        "Apne crush ko 'Hi' bol — screenshot bhejo 😳",
        "Khud ki roast karo ek paragraph mein — seriously 😂",
    ]

    pickup_list = [
        "Kya tum WiFi ho? Kyunki main teri taraf khinchat chala aa raha hoon 📶😂",
        "Tujhe dekh ke soch raha tha — yeh image real nahi ho sakti 🖼️❤️",
        "Kya tum dictionary ho? Kyunki tujhme meaning hai 📖✨",
        "Tu itna sweet hai ke mujhe diabetes ka darr ho gaya 🍭😹",
        "Teri eyes mein stars hain ya stars tujhe dekh ke sharminde ho gaye? ⭐❤️",
    ]

    compliment_list = [
        "Bhai tu bahut positive energy rakhta hai — seriously 🌟",
        "Teri thinking bahut alag hai — creative hai tu 🧠✨",
        "Tu jo bhi karta hai dil se karta hai — yeh rare hai ❤️",
        "Teri sense of humor? Top tier 😂👑",
        "Tujhse baat karna genuinely enjoyable hota hai 🗣️✨",
    ]

    quote_list = [
        "💭 'Sapne woh nahi jo sote waqt aate hain, sapne woh hain jo sone nahi dete.' — APJ Abdul Kalam",
        "💭 'Mehnat karo itna ki luck ko bhi mauka mile tujhe dhundhne ka.' — Unknown",
        "💭 'Duniya ka sabse bada teacher: failure hai.' — Unknown",
        "💭 'Ek accha dost aur ek accha kitaab — dono hi tujhe better banate hain.' — Unknown",
        "💭 'Zindagi ek echo hai — jo bejhoge woh wapas aayega.' — Unknown",
    ]

    # ────────────────────────────────────────────────
    #                   DECORATOR
    # ────────────────────────────────────────────────
    commands = {}

    def register_cmd(name: str, needs_reply: bool = False, group_only: bool = False):
        def decorator(func):
            key = (name or "").lower().strip()
            if not key:
                raise ValueError("Command name cannot be empty")
            if key in commands:
                raise ValueError(f"Duplicate command registered: {key}")
            commands[key] = {
                "func": func, "needs_reply": bool(needs_reply), "group_only": bool(group_only),
            }
            return func
        return decorator

    # ────────────────────────────────────────────────
    #                 FASTGC ENGINE
    # ────────────────────────────────────────────────
    async def fast_title_edit(chat_id, title):
        safe_title = (title or "").strip()[:255]
        if not safe_title: return False
        try:
            await bot(functions.channels.EditTitleRequest(channel=chat_id, title=safe_title))
            return True
        except Exception:
            try:
                await bot(functions.messages.EditChatTitleRequest(chat_id=chat_id, title=safe_title))
                return True
            except Exception as e:
                print(f"[FastGC] Title edit failed → {str(e)[:80]}")
                return False

    async def gc_fast_loop(chat_id):
        try:
            while True:
                if not FASTGC_STATE.get("active"): break
                template = FASTGC_STATE.get("template")
                if not template: break
                try: emoji = random.choice(GC_FAST_EMOJIS)
                except: emoji = "⚡"
                try: new_title = template.replace("{emoji}", emoji)
                except: await asyncio.sleep(2); continue
                ok = await fast_title_edit(chat_id, new_title)
                try:
                    if ok: await asyncio.sleep(max(1, GC_FAST_INTERVAL))
                    else: await asyncio.sleep(5)
                except: await asyncio.sleep(3)
        except asyncio.CancelledError: return
        except Exception as e: print(f"[FastGC Loop Crash] → {str(e)[:80]}")

    # ────────────────────────────────────────────────
    #                   MENU COMMANDS
    # ────────────────────────────────────────────────
    @register_cmd("menu")
    async def cmd_menu(event, _):
        global menu_banner_msg
        menu = (
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "  ⚡️  𝗗𝗘𝗩  𝗨𝗦𝗘𝗥𝗕𝗢𝗧  𝗩𝟯  ⚡️\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "\n"
    "  👑  𝗢𝘄𝗻𝗲𝗿   ›  𝗗𝗲𝘃\n"
    "  📦  𝗖𝗺𝗱𝘀    ›  𝟱𝟬𝟬+ 𝗖𝗼𝗺𝗺𝗮𝗻𝗱𝘀\n"
    "  🔥  𝗣𝗿𝗲𝗳𝗶𝘅  ›  .  (𝗗𝗼𝘁)\n"
    "  ⚔️  𝗥𝗮𝗶𝗱𝘀   ›  𝟮𝟮 𝗧𝘆𝗽𝗲𝘀\n"
    "\n"
    "┌──────────────────────────────────┐\n"
    "│         📋  𝗠𝗘𝗡𝗨  𝗣𝗔𝗚𝗘𝗦          │\n"
    "├──────────────────────────────────┤\n"
    "│  .𝗺𝗲𝗻𝘂𝟭  →  👑 𝗔𝗱𝗺𝗶𝗻 & 🔇 𝗠𝘂𝘁𝗲       │\n"
    "│  .𝗺𝗲𝗻𝘂𝟮  →  ⚔️ 𝗥𝗮𝗶𝗱 𝗘𝗻𝗴𝗶𝗻𝗲 (𝗢𝗿𝗶𝗴)   │\n"
    "│  .𝗺𝗲𝗻𝘂𝟯  →  💣 𝗦𝗽𝗮𝗺 & 📝 𝗧𝗲𝘅𝘁 𝗠𝗴𝗿   │\n"
    "│  .𝗺𝗲𝗻𝘂𝟰  →  🛡️ 𝗣𝗿𝗼𝘁𝗲𝗰𝘁𝗶𝗼𝗻          │\n"
    "│  .𝗺𝗲𝗻𝘂𝟱  →  🛠️ 𝗧𝗼𝗼𝗹𝘀 & 🎵 𝗠𝘂𝘀𝗶𝗰     │\n"
    "│  .𝗺𝗲𝗻𝘂𝟲  →  🔥 𝗙𝗶𝗴𝗵𝘁𝗶𝗻𝗴 𝗥𝗮𝗶𝗱𝘀       │\n"
    "│  .𝗺𝗲𝗻𝘂𝟳  →  ⚙️ 𝗨𝘁𝗶𝗹𝗶𝘁𝘆 𝗧𝗼𝗼𝗹𝘀        │\n"
    "│  .𝗺𝗲𝗻𝘂𝟴  →  🎮 𝗙𝘂𝗻 & 𝗚𝗮𝗺𝗲𝘀          │\n"
    "│  .𝗰𝗺𝗱𝘀   →  📜 𝗔𝗹𝗹 𝗖𝗼𝗺𝗺𝗮𝗻𝗱𝘀         │\n"
    "└──────────────────────────────────┘\n"
    "\n"
    "🔥  𝗣𝗼𝘄𝗲𝗿𝗲𝗱 𝗕𝘆 𝗧𝗘𝗖𝗛 𝗭𝗢𝗡𝗘  🔥"
        )
        await safe_edit(event, menu)
        if menu_banner_msg:
            chat_id, msg_id = menu_banner_msg
            try:
                msg = await bot.get_messages(chat_id, ids=msg_id)
                await bot.send_file(event.chat_id, file=msg.media, caption="⚡ 𝗗𝗲𝘃 𝗘𝗻𝘁𝗲𝗿𝘀 ❤️‍🔥")
            except: pass


    @register_cmd("menu1")
    async def cmd_menu1(event, _):
        menu = (
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "   👑  𝗔𝗗𝗠𝗜𝗡  •  🔇  𝗠𝗨𝗧𝗘  •  🧹  𝗚𝗥𝗢𝗨𝗣\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "\n"
    "【 👑 𝗔𝗗𝗠𝗜𝗡 𝗖𝗢𝗡𝗧𝗥𝗢𝗟 】\n"
    "  ✦ .admins      → Admin list dekhna\n"
    "  ✦ .addadmin    → Admin add karo\n"
    "  ✦ .deladmin    → Admin hatao\n"
    "\n"
    "【 🔇 𝗠𝗨𝗧𝗘 𝗦𝗬𝗦𝗧𝗘𝗠 】\n"
    "  ✦ .mute        → User mute karo\n"
    "  ✦ .unmute      → User unmute karo\n"
    "  ✦ .gmute       → Global mute\n"
    "  ✦ .gunmute     → Global unmute\n"
    "  ✦ .mutelist    → Muted list\n"
    "\n"
    "【 🧹 𝗚𝗥𝗢𝗨𝗣 𝗠𝗢𝗗 】\n"
    "  ✦ .lock / .unlock   → Group lock\n"
    "  ✦ .purge             → Messages saaf\n"
    "  ✦ .throw             → User throw\n"
    "  ✦ .addbots           → Bots add karo\n"
    "\n"
    "【 ⚖️ 𝗗𝗜𝗦𝗖𝗜𝗣𝗟𝗜𝗡𝗘 】\n"
    "  ✦ .ban / .unban      → Ban system\n"
    "  ✦ .kick              → Kick user\n"
    "  ✦ .promote / .demote → Admin rights\n"
    "  ✦ .warn              → User warn karo\n"
    "  ✦ .warnlist          → Warn list\n"
    "  ✦ .clearwarn         → Warn clear\n"
    "  ✦ .pin / .unpin      → Pin message\n"
    "  ✦ .groupinfo         → Group info\n"
    "  ✦ .membercount       → Members count\n"
    "  ✦ .invitelink        → Invite link\n"
    "\n"
    "📌  .menu → Main menu wapas"
        )
        await safe_edit(event, menu)


    @register_cmd("menu2")
    async def cmd_menu2(event, _):
        menu = (
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "      ⚔️  𝗥𝗔𝗜𝗗  𝗘𝗡𝗚𝗜𝗡𝗘  (𝗢𝗥𝗜𝗚𝗜𝗡𝗔𝗟)\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "\n"
    "  💡 𝗨𝘀𝗲: .cmdname @username\n"
    "  🛑 𝗦𝘁𝗼𝗽: .s + cmdname\n"
    "\n"
    "┌────────────────────────────────┐\n"
    "│  𝗥𝗔𝗜𝗗   │  𝗦𝗧𝗔𝗥𝗧      │  𝗦𝗧𝗢𝗣   │\n"
    "├────────────────────────────────┤\n"
    "│  💬 Reply │  .reply     │  .sreply │\n"
    "│  🤣 RR    │  .rr        │  .srr    │\n"
    "│  🚩 Flag  │  .flag      │  .sflag  │\n"
    "│  💗 Heart │  .hrr       │  .shrr   │\n"
    "│  😈 God   │  .replygod  │  .sgod   │\n"
    "└────────────────────────────────┘\n"
    "\n"
    "【 🎯 𝗟𝗜𝗠𝗜𝗧𝗘𝗗 𝗥𝗔𝗜𝗗 】\n"
    "  ✦ .replydev <text> <count>\n"
    "  ✦ .sstop  → Limited raid stop\n"
    "\n"
    "📌  .menu6 → 🔥 NEW 400 Fighting Raids"
        )
        await safe_edit(event, menu)


    @register_cmd("menu3")
    async def cmd_menu3(event, _):
        menu = (
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "      💣  𝗦𝗣𝗔𝗠  𝗘𝗡𝗚𝗜𝗡𝗘  &  📝  𝗧𝗘𝗫𝗧\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "\n"
    "【 💣 𝗦𝗣𝗔𝗠 𝗦𝗬𝗦𝗧𝗘𝗠 】\n"
    "  ✦ .spray          → Spam karo\n"
    "  ✦ .dspray         → Delete & spam\n"
    "  ✦ .tspray <n> <t> → Timed spray\n"
    "  ✦ .rspray         → Random text spam\n"
    "  ✦ .multispray     → Multi line spam\n"
    "  ✦ .countspray <n> → N baar spray\n"
    "  ✦ .spraydelay <s> → Speed set karo\n"
    "\n"
    "【 📝 𝗧𝗘𝗫𝗧 𝗠𝗔𝗡𝗔𝗚𝗘𝗥 】\n"
    "  ✦ .addtext  <text>  → Text save karo\n"
    "  ✦ .listtexts        → Saved texts\n"
    "  ✦ .edittext <n> <t> → Text edit karo\n"
    "  ✦ .deltext  <n>     → Text delete\n"
    "  ✦ .cleartext        → Sab clear\n"
    "\n"
    "【 ⚡ 𝗙𝗔𝗦𝗧 𝗚𝗖 𝗘𝗡𝗚𝗜𝗡𝗘 】\n"
    "  ✦ .fastgc set {emoji} <template>\n"
    "  ✦ .fastgc stop  → FastGC band karo\n"
    "\n"
    "📌  .menu → Main menu wapas"
        )
        await safe_edit(event, menu)


    @register_cmd("menu4")
    async def cmd_menu4(event, _):
        menu = (
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "   🛡️  𝗣𝗥𝗢𝗧𝗘𝗖𝗧𝗜𝗢𝗡  &  🖼️  𝗣𝗙𝗣  &  ❤️  𝗔𝗨𝗧𝗢\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "\n"
    "【 🛡️ 𝗔𝗡𝗧𝗜-𝗗𝗘𝗟𝗘𝗧𝗘 】\n"
    "  ✦ .antidel on     → Anti-delete on\n"
    "  ✦ .antidel off    → Anti-delete off\n"
    "  ✦ .antidel status → Status check\n"
    "\n"
    "【 👁️ 𝗦𝗣𝗔𝗠 𝗪𝗔𝗧𝗖𝗛 】\n"
    "  ✦ .watchspam @user <limit> <sec>\n"
    "  ✦ .unwatchspam @user\n"
    "  ✦ .watchlist → Watch list dekho\n"
    "\n"
    "【 🖼️ 𝗚𝗥𝗢𝗨𝗣 𝗣𝗙𝗣 】\n"
    "  ✦ .setgpfp    → Group PFP set\n"
    "  ✦ .addgpfp    → PFP add karo\n"
    "  ✦ .listgpfp   → PFP list\n"
    "  ✦ .autogpfp   → Auto rotate\n"
    "  ✦ .stopgpfp   → Auto PFP band\n"
    "\n"
    "【 ❤️ 𝗔𝗨𝗧𝗢 𝗥𝗘𝗔𝗖𝗧 】\n"
    "  ✦ .ar <emoji>  → Auto react on\n"
    "  ✦ .sar         → Auto react off\n"
    "\n"
    "📌  .menu → Main menu wapas"
        )
        await safe_edit(event, menu)


    @register_cmd("menu5")
    async def cmd_menu5(event, _):
        menu = (
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "    🛠️  𝗧𝗢𝗢𝗟𝗦  •  🎵  𝗠𝗨𝗦𝗜𝗖  •  👤  𝗣𝗥𝗢𝗙\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "\n"
    "【 🛠️ 𝗠𝗔𝗜𝗡 𝗧𝗢𝗢𝗟𝗦 】\n"
    "  ✦ .tts <text>    → Text to voice\n"
    "  ✦ .qrcode <text> → QR code banao\n"
    "  ✦ .fancy <text>  → Fancy text\n"
    "  ✦ .style <text>  → Style text\n"
    "  ✦ .calc <expr>   → Calculator\n"
    "  ✦ .weather <city>→ Mausam check\n"
    "  ✦ .ip <ip>       → IP info\n"
    "  ✦ .short <url>   → URL short karo\n"
    "\n"
    "【 🎵 𝗠𝗨𝗦𝗜𝗖 】\n"
    "  ✦ .music <song>  → Song download\n"
    "  ✦ .dmusic <song> → Direct download\n"
    "\n"
    "【 🧠 𝗡𝗢𝗧𝗘𝗦 𝗦𝗬𝗦𝗧𝗘𝗠 】\n"
    "  ✦ .notesadd   → Note save karo\n"
    "  ✦ .noteslist  → Notes dekho\n"
    "  ✦ .notesdelete→ Note delete\n"
    "\n"
    "【 👤 𝗣𝗥𝗢𝗙𝗜𝗟𝗘 】\n"
    "  ✦ .setname <name>   → Name badlo\n"
    "  ✦ .setbio <text>    → Bio set karo\n"
    "  ✦ .setpp (reply)    → Profile pic\n"
    "  ✦ .getpp (reply)    → Get user pic\n"
    "  ✦ .copy / .normal   → Clone/Restore\n"
    "\n"
    "【 🖼️ 𝗕𝗔𝗡𝗡𝗘𝗥 】\n"
    "  ✦ .banner   → Banner set karo\n"
    "  ✦ .rembanner→ Banner hatao\n"
    "\n"
    "📌  .menu7 & .menu8 → Aur tools"
        )
        await safe_edit(event, menu)


    @register_cmd("menu6")
    async def cmd_menu6(event, _):
        menu = (
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "   🔥  𝗙𝗜𝗚𝗛𝗧𝗜𝗡𝗚  𝗥𝗔𝗜𝗗𝗦  —  𝟴𝟬𝟬  𝗧𝗘𝗫𝗧𝗦\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "\n"
    "  💡 𝗨𝘀𝗲: .cmdname @username\n"
    "  🛑 𝗦𝘁𝗼𝗽: .s + cmdname\n"
    "\n"
    "┌──────────────────────────────────┐\n"
    "│  𝗥𝗔𝗜𝗗 𝗧𝗬𝗣𝗘  │    𝗦𝗧𝗔𝗥𝗧    │   𝗦𝗧𝗢𝗣   │\n"
    "├──────────────────────────────────┤\n"
    "│  ⚔️ Attack  │  .attack  │ .sattack │\n"
    "│  🎤 Roast   │  .roast   │ .sroast  │\n"
    "│  💀 Diss    │  .diss    │ .sdiss   │\n"
    "│  💣 War     │  .war     │ .swar    │\n"
    "│  😈 Savage  │  .savage  │ .ssavage │\n"
    "│  🌪️ Ultra   │  .ultra   │ .sultra  │\n"
    "│  👑 GodWar  │  .godwar  │ .sgodwar │\n"
    "│  💥 Combo   │  .combo   │ .scombo  │\n"
    "│  🤡 Troll   │  .troll   │ .stroll  │\n"
    "│  😤 Shame   │  .shame   │ .sshame  │\n"
    "│  🔥 Fire    │  .fire    │ .sfire   │\n"
    "│  😈 Devil   │  .devil   │ .sdevil  │\n"
    "│  ☯️ Karma   │  .karma   │ .skarma  │\n"
    "│  👻 Ghost   │  .ghost   │ .sghost  │\n"
    "│  👑 Legend  │  .legend  │ .slegend │\n"
    "│  💀 Doom    │  .doom    │ .sdoom   │\n"
    "└──────────────────────────────────┘\n"
    "\n"
    "  🛑 .stopall  → 𝗦𝗮𝗮𝗿𝗲 raids ek saath band\n"
    "  📊 .raidstatus → Active raids check\n"
    "\n"
    "⚡ 𝟭𝟲 𝗥𝗮𝗶𝗱 𝗧𝘆𝗽𝗲𝘀 × 𝟱𝟬 𝗧𝗲𝘅𝘁𝘀 = 𝟴𝟬𝟬 𝗙𝗶𝗴𝗵𝘁𝗶𝗻𝗴 𝗧𝗲𝘅𝘁𝘀 🔥"
        )
        await safe_edit(event, menu)


    @register_cmd("menu7")
    async def cmd_menu7(event, _):
        menu = (
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "         ⚙️  𝗨𝗧𝗜𝗟𝗜𝗧𝗬  𝗧𝗢𝗢𝗟𝗦\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "\n"
    "【 📝 𝗧𝗘𝗫𝗧 𝗧𝗢𝗢𝗟𝗦 】\n"
    "  ✦ .upper <text>   → CAPITAL letters\n"
    "  ✦ .lower <text>   → small letters\n"
    "  ✦ .reverse <text> → txet esreveR\n"
    "  ✦ .len <text>     → Character count\n"
    "  ✦ .wcount <text>  → Word count\n"
    "  ✦ .bold <text>    → **Bold** text\n"
    "  ✦ .italic <text>  → __Italic__ text\n"
    "  ✦ .mono <text>    → `Mono` text\n"
    "  ✦ .camel <text>   → camelCase\n"
    "  ✦ .repeat <n> <t> → N baar repeat\n"
    "\n"
    "【 🎨 𝗦𝗧𝗬𝗟𝗘 𝗧𝗢𝗢𝗟𝗦 】\n"
    "  ✦ .big <text>     → 𝗕𝗜𝗚 text\n"
    "  ✦ .small <text>   → ꜱᴍᴀʟʟ text\n"
    "  ✦ .shadow <text>  → ░▒▓ Shadow ▓▒░\n"
    "  ✦ .zalgo <text>   → Z̷̴̵a̴l̷g̵o text\n"
    "  ✦ .leet <text>    → L33T text\n"
    "\n"
    "【 🔐 𝗖𝗥𝗬𝗣𝗧𝗢 & 𝗘𝗡𝗖𝗢𝗗𝗘 】\n"
    "  ✦ .encode <text>  → Base64 encode\n"
    "  ✦ .decode <b64>   → Base64 decode\n"
    "  ✦ .rot13 <text>   → ROT13 cipher\n"
    "  ✦ .morse <text>   → .- Morse code\n"
    "  ✦ .binary <text>  → 01010 Binary\n"
    "  ✦ .md5 <text>     → MD5 hash\n"
    "  ✦ .sha256 <text>  → SHA256 hash\n"
    "  ✦ .b64 <text>     → Base64\n"
    "  ✦ .b64d <text>    → Base64 decode\n"
    "  ✦ .uuid           → UUID generate\n"
    "  ✦ .password <len> → Strong password\n"
    "\n"
    "【 ⏰ 𝗧𝗜𝗠𝗘 & 𝗦𝗬𝗦𝗧𝗘𝗠 】\n"
    "  ✦ .time    → Current IST time\n"
    "  ✦ .date    → Aaj ki date\n"
    "  ✦ .uptime  → Bot ka uptime\n"
    "  ✦ .myip    → Server IP\n"
    "  ✦ .ping    → Latency check\n"
    "\n"
    "【 🔢 𝗠𝗔𝗧𝗛 】\n"
    "  ✦ .random <min> <max> → Random number\n"
    "  ✦ .calc <expression>  → Calculator\n"
    "  ✦ .tempconv <C/F> <n> → Temp convert\n"
    "\n"
    "【 👤 𝗨𝗦𝗘𝗥 𝗜𝗡𝗙𝗢 】\n"
    "  ✦ .id       → Apna ID dekho\n"
    "  ✦ .chatid   → Chat ID\n"
    "  ✦ .whois    → User info\n"
    "  ✦ .mention  → User mention\n"
    "\n"
    "【 🆕 𝗘𝗫𝗧𝗥𝗔 𝗧𝗢𝗢𝗟𝗦 】\n"
    "  ✦ .hex / .octal / .ascii / .nato\n"
    "  ✦ .palindrome / .vowels / .wordfreq\n"
    "  ✦ .charcount / .lettercount / .charinfo\n"
    "  ✦ .bmi / .age / .prime / .factorial\n"
    "  ✦ .fibonacci / .square / .roman / .table\n"
    "  ✦ .percentage / .number / .countdown\n"
    "  ✦ .titlecase / .snake / .shout / .mock\n"
    "  ✦ .alternating / .spaceit / .removespaces\n"
    "  ✦ .clap / .mirror / .flip_text / .tinytext\n"
    "  ✦ .bubble / .square_text / .boxtext\n"
    "  ✦ .encrypt / .decrypt / .sha1 / .sha512\n"
    "  ✦ .strike / .spoiler / .typetest\n"
    "  ✦ .coin / .lucky / .roll / .timer\n"
    "  ✦ .sysinfo / .randname / .randcolor\n"
    "  ✦ .truncate / .wordgame / .emoji2text\n"
    "\n"
    "📌  .menu → Main menu wapas"
        )
        await safe_edit(event, menu)


    @register_cmd("menu8")
    async def cmd_menu8(event, _):
        menu = (
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "      🎮  𝗙𝗨𝗡  •  𝗚𝗔𝗠𝗘𝗦  •  𝗠𝗔𝗦𝗧𝗜\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "\n"
    "【 🎲 𝗚𝗔𝗠𝗘𝗦 】\n"
    "  ✦ .flip          → Coin flip 🪙\n"
    "  ✦ .dice          → Roll dice 🎲\n"
    "  ✦ .rps <r/p/s>   → Rock Paper Scissors ✊\n"
    "  ✦ .8ball <ques>  → Magic 8-Ball 🎱\n"
    "  ✦ .choose <a|b>  → Random pick 🎯\n"
    "\n"
    "【 😄 𝗙𝗨𝗡 𝗖𝗢𝗠𝗠𝗔𝗡𝗗𝗦 】\n"
    "  ✦ .joke          → Random joke 😂\n"
    "  ✦ .riddle        → Paheli 🧩\n"
    "  ✦ .fact          → Interesting fact 🤯\n"
    "  ✦ .quote         → Quote 💭\n"
    "  ✦ .truth         → Truth question 😳\n"
    "  ✦ .dare          → Dare challenge 😈\n"
    "  ✦ .pickup        → Pickup line 😏\n"
    "  ✦ .compliment    → Compliment 🌹\n"
    "  ✦ .roastme       → Khud ko roast 🔥\n"
    "\n"
    "【 💬 𝗠𝗘𝗦𝗦𝗔𝗚𝗘 𝗧𝗢𝗢𝗟𝗦 】\n"
    "  ✦ .del           → Message delete\n"
    "  ✦ .echo <text>   → Echo karo\n"
    "  ✦ .react <emoji> → React lagao\n"
    "  ✦ .read          → Read mark\n"
    "  ✦ .typing <sec>  → Typing show\n"
    "  ✦ .online        → Online set\n"
    "\n"
    "【 📊 𝗦𝗧𝗔𝗧𝗦 】\n"
    "  ✦ .status     → Bot stats 📈\n"
    "  ✦ .raidstatus → Active raids 🔥\n"
    "  ✦ .ping       → Latency check ⚡\n"
    "\n"
    "📌  .menu → Main menu wapas"
        )
        await safe_edit(event, menu)


    @register_cmd("cmds")
    async def cmd_cmds(event, _):
        cmds = (
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "   📜  𝗗𝗘𝗩  𝗩𝟯  —  𝗙𝗨𝗟𝗟  𝗖𝗠𝗗𝗦\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "\n"
    "👑 𝗔𝗗𝗠𝗜𝗡:\n"
    "  .admins .addadmin .deladmin\n"
    "\n"
    "🔇 𝗠𝗨𝗧𝗘:\n"
    "  .mute .unmute .gmute .gunmute .mutelist\n"
    "\n"
    "🧹 𝗚𝗥𝗢𝗨𝗣 𝗠𝗢𝗗:\n"
    "  .lock .unlock .purge .throw .addbots\n"
    "  .ban .unban .kick .promote .demote\n"
    "  .warn .warnlist .clearwarn\n"
    "  .pin .unpin .groupinfo .membercount .invitelink\n"
    "\n"
    "⚔️ 𝗥𝗔𝗜𝗗𝗦 (𝗢𝗥𝗜𝗚):\n"
    "  .reply .rr .flag .hrr .replygod .replydev\n"
    "  stop: .sreply .srr .sflag .shrr .sgod .sstop\n"
    "\n"
    "🔥 𝗥𝗔𝗜𝗗𝗦 (𝗡𝗘𝗪 𝟴𝟬𝟬 𝗧𝗘𝗫𝗧𝗦):\n"
    "  .attack .roast .diss .war .savage\n"
    "  .ultra .godwar .combo .troll .shame\n"
    "  .fire .devil .karma .ghost .legend .doom\n"
    "  stop: .s<name>  |  all: .stopall\n"
    "\n"
    "💣 𝗦𝗣𝗔𝗠:\n"
    "  .spray .dspray .tspray .rspray\n"
    "  .multispray .countspray .spraydelay\n"
    "\n"
    "📝 𝗧𝗘𝗫𝗧 𝗠𝗚𝗥:\n"
    "  .addtext .listtexts .edittext .deltext .cleartext\n"
    "\n"
    "🛡️ 𝗣𝗥𝗢𝗧𝗘𝗖𝗧𝗜𝗢𝗡:\n"
    "  .antidel .watchspam .unwatchspam .watchlist\n"
    "\n"
    "🖼️ 𝗣𝗙𝗣:\n"
    "  .setgpfp .addgpfp .listgpfp .autogpfp .stopgpfp\n"
    "\n"
    "❤️ 𝗔𝗨𝗧𝗢:\n"
    "  .ar .sar .fastgc\n"
    "\n"
    "🛠️ 𝗧𝗢𝗢𝗟𝗦 (𝗢𝗥𝗜𝗚):\n"
    "  .tts .qrcode .fancy .style .emoji .calc\n"
    "  .weather .ip .short .info\n"
    "\n"
    "📝 𝗧𝗘𝗫𝗧 𝗧𝗢𝗢𝗟𝗦:\n"
    "  .upper .lower .reverse .len .wcount\n"
    "  .bold .italic .mono .camel .repeat\n"
    "  .big .small .shadow .zalgo .leet\n"
    "\n"
    "🔐 𝗖𝗥𝗬𝗣𝗧𝗢:\n"
    "  .encode .decode .rot13 .morse .binary\n"
    "  .md5 .sha256 .b64 .b64d .uuid .password\n"
    "\n"
    "⏰ 𝗦𝗬𝗦𝗧𝗘𝗠 & 𝗢𝗪𝗡𝗘𝗥:\n"
    "  .time .date .uptime .myip .ping\n"
    "  .setprefix .prefix -own .owners\n"
    "\n"
    "🔢 𝗠𝗔𝗧𝗛:\n"
    "  .random .calc .tempconv\n"
    "\n"
    "👤 𝗨𝗦𝗘𝗥:\n"
    "  .id .chatid .whois .mention\n"
    "  .getpp .setname .setbio .setpp\n"
    "\n"
    "🎵 𝗠𝗨𝗦𝗜𝗖:\n"
    "  .music .dmusic\n"
    "\n"
    "🧠 𝗡𝗢𝗧𝗘𝗦:\n"
    "  .notesadd .noteslist .notesdelete\n"
    "\n"
    "🎮 𝗙𝗨𝗡:\n"
    "  .flip .dice .rps .8ball .choose\n"
    "  .joke .riddle .fact .quote\n"
    "  .truth .dare .pickup .compliment .roastme\n"
    "\n"
    "💬 𝗠𝗦𝗚 𝗧𝗢𝗢𝗟𝗦:\n"
    "  .del .echo .react .read .typing .online\n"
    "\n"
    "👤 𝗣𝗥𝗢𝗙𝗜𝗟𝗘:\n"
    "  .copy .normal .banner .rembanner\n"
    "\n"
    "📊 𝗦𝗧𝗔𝗧𝗦:\n"
    "  .status .raidstatus .ping\n"
    "\n"
    "📖 𝗠𝗘𝗡𝗨:\n"
    "  .menu .menu1 .menu2 .menu3 .menu4\n"
    "  .menu5 .menu6 .menu7 .menu8 .cmds\n"
    "\n"
    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
    "⚡ 𝟱𝟬𝟬+ 𝗖𝗺𝗱𝘀  |  🔥 𝗣𝗿𝗲𝗳𝗶𝘅: .  |  𝗩𝟯"
        )
        await safe_edit(event, cmds)

    # ────────────────────────────────────────────────
    #              ORIGINAL COMMANDS (Unchanged)
    # ────────────────────────────────────────────────

    @register_cmd("banner", needs_reply=True)
    async def cmd_banner(event, _):
        global menu_banner_msg
        reply = await event.get_reply_message()
        if not reply:
            return await safe_edit(event, "❌ 𝐍ᴏ 𝐑ᴇᴘʟʏ\n👉 𝐑ᴇᴘʟʏ 𝐓ᴏ 𝐏ʜᴏᴛᴏ / 𝐕ɪᴅᴇᴏ")
        if not reply.media:
            return await safe_edit(event, "❌ 𝐈ɴᴠᴀʟɪᴅ 𝐌ᴇᴅɪᴀ\n👉 𝐎ɴʟʏ 𝐏ʜᴏᴛᴏ / 𝐕ɪᴅᴇᴏ")
        await safe_edit(event, "⚡ 𝐏ʀᴏᴄᴇssɪɴɢ 𝐁ᴀɴɴᴇʀ...\n━━━━━━━━━━━━━━━")
        try:
            try: saved = await reply.forward_to("me")
            except Exception:
                file = await reply.download_media(file=bytes)
                if not file: return await safe_edit(event, "❌ 𝐌ᴇᴅɪᴀ 𝐃ᴏᴡɴʟᴏᴀᴅ 𝐅ᴀɪʟ")
                bio = BytesIO(file); bio.name = "banner"
                saved = await bot.send_file("me", bio)
            menu_banner_msg = (saved.chat_id, saved.id)
            save_banner()
            text = f"🖼️ 𝐁ᴀɴɴᴇʀ 𝐒ᴇᴛ\n━━━━━━━━━━━━━━━\n📌 𝐒ᴀᴠᴇᴅ 𝐈ᴅ → `{saved.id}`"
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐁ᴀɴɴᴇʀ 𝐄ʀʀ → `{str(e)[:50]}`")


    @register_cmd("rembanner")
    async def cmd_rembanner(event, _):
        global menu_banner_msg
        if not menu_banner_msg:
            return await safe_edit(event, "⚠️ 𝐍ᴏ 𝐁ᴀɴɴᴇʀ 𝐒ᴇᴛ")
        await safe_edit(event, "⚡ 𝐑ᴇᴍᴏᴠɪɴɢ 𝐁ᴀɴɴᴇʀ...\n━━━━━━━━━━━━━━━")
        try:
            chat_id, msg_id = menu_banner_msg
            try: await bot.delete_messages(chat_id, [msg_id])
            except: pass
            menu_banner_msg = None; save_banner()
            text = "🗑️ 𝐁ᴀɴɴᴇʀ 𝐑ᴇᴍᴏᴠᴇᴅ\n━━━━━━━━━━━━━━━"
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐑ᴇᴍᴏᴠᴇ 𝐄ʀʀ → `{str(e)[:50]}`")


    @register_cmd("addadmin", needs_reply=True)
    async def cmd_addadmin(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ 𝐍ᴏ 𝐕ᴀʟɪᴅ 𝐓ᴀʀɢᴇᴛ\n👉 𝐑ᴇᴘʟʏ / @username / ID")
            await safe_edit(event, "⚡ 𝐏ʀᴏᴄᴇssɪɴɢ 𝐀ᴅᴍɪɴ 𝐀ᴅᴅ...\n━━━━━━━━━━━━━━━")
            added, already, skipped_owner = [], [], []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                if _is_owner_sender(uid): skipped_owner.append(str(uid)); continue
                if uid in admins: already.append(str(uid))
                else: admins.add(uid); added.append(str(uid))
            try: save_admins()
            except: pass
            parts = []
            if added: parts.append(f"✅ 𝐀ᴅᴍɪɴ 𝐀ᴅᴅᴇᴅ → `{', '.join(added)}`")
            if already: parts.append(f"⚠️ 𝐀ʟʀᴇᴀᴅʏ 𝐀ᴅᴍɪɴ → `{', '.join(already)}`")
            if skipped_owner: parts.append(f"👑 𝐎ᴡɴᴇʀ 𝐒ᴋɪᴘᴘᴇᴅ → `{', '.join(skipped_owner)}`")
            if not parts: parts.append("❌ 𝐍ᴏ 𝐂ʜᴀɴɢᴇs 𝐌ᴀᴅᴇ")
            text = "\n".join(parts)
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐀ᴅᴍɪɴ 𝐀ᴅᴅ 𝐄ʀʀ → `{str(e)[:50]}`")


    @register_cmd("deladmin", needs_reply=True)
    async def cmd_deladmin(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ 𝐍ᴏ 𝐕ᴀʟɪᴅ 𝐓ᴀʀɢᴇᴛ\n👉 𝐑ᴇᴘʟʏ / @username / ID")
            await safe_edit(event, "⚡ 𝐏ʀᴏᴄᴇssɪɴɢ 𝐀ᴅᴍɪɴ 𝐑ᴇᴍᴏᴠᴇ...\n━━━━━━━━━━━━━━━")
            removed, not_admin, skipped_owner = [], [], []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                if _is_owner_sender(uid): skipped_owner.append(str(uid)); continue
                if uid in admins: admins.remove(uid); removed.append(str(uid))
                else: not_admin.append(str(uid))
            try: save_admins()
            except: pass
            parts = []
            if removed: parts.append(f"🗑️ 𝐀ᴅᴍɪɴ 𝐑ᴇᴍᴏᴠᴇᴅ → `{', '.join(removed)}`")
            if not_admin: parts.append(f"⚠️ 𝐍ᴏᴛ 𝐀ᴅᴍɪɴ → `{', '.join(not_admin)}`")
            if skipped_owner: parts.append(f"👑 𝐎ᴡɴᴇʀ 𝐏ʀᴏᴛᴇᴄᴛᴇᴅ → `{', '.join(skipped_owner)}`")
            if not parts: parts.append("❌ 𝐍ᴏ 𝐂ʜᴀɴɢᴇs 𝐌ᴀᴅᴇ")
            text = "\n".join(parts)
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐀ᴅᴍɪɴ 𝐑ᴇᴍᴏᴠᴇ 𝐄ʀʀ → `{str(e)[:50]}`")


    @register_cmd("admins")
    async def cmd_admins(event, _):
        try:
            await safe_edit(event, "⚡ 𝐅ᴇᴛᴄʜɪɴɢ 𝐀ᴅᴍɪɴ 𝐋ɪsᴛ...\n━━━━━━━━━━━━━━━")
            _sync_shared_configs()
            admin_list = "\n".join(f"• `{a}`" for a in sorted(admins)) if admins else "⚠️ 𝐍ᴏ 𝐄xᴛʀᴀ 𝐀ᴅᴍɪɴs"
            g_list = ", ".join(f"`{x}`" for x in sorted(GLOBAL_OWNERS)) if GLOBAL_OWNERS else "`None`"
            txt = f"👑 𝐀ᴅᴍɪɴ 𝐋ɪsᴛ\n━━━━━━━━━━━━━━━\n👑 𝐎ᴡɴᴇʀ → `{OWNER_ID}`\n🌐 𝐆𝐥𝐨𝐛𝐚𝐥 𝐎𝐰𝐧𝐞𝐫𝐬 → {g_list}\n\n{admin_list}\n\n📊 𝐓ᴏᴛᴀʟ → `{len(admins)}`"
            await safe_edit(event, txt)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐀ᴅᴍɪɴ 𝐋ɪsᴛ 𝐄ʀʀ → `{str(e)[:50]}`")


    @register_cmd("fighthelp")
    async def cmd_fighthelp(event, _):
        try:
            txt = (
                "╔══════════════════════════════════╗\n"
                "║  ⚔️  𝗕𝗘𝗦𝗧 𝗙𝗜𝗚𝗛𝗧𝗜𝗡𝗚 𝗖𝗢𝗠𝗠𝗔𝗡𝗗𝗦  ⚔️  ║\n"
                "╚══════════════════════════════════╝\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🔥 𝗥𝗔𝗜𝗗 𝗔𝗧𝗧𝗔𝗖𝗞𝗦  (reply karke use karo)\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "`.attack`     💥 Direct attack — seedha maaro\n"
                "`.roast`      🔥 Roast bomb — izzat utaaro\n"
                "`.diss`       😤 Heavy diss — insult level MAX\n"
                "`.savage`     😈 Savage mode — brutal replies\n"
                "`.war`        ⚔️ War mode — continuous attack\n"
                "`.ultra`      ⚡ Ultra power — 3x damage\n"
                "`.doom`       💀 Doom attack — hardest hit\n"
                "`.legend`     👑 Legend mode — GOD level raid\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🔁 𝗔𝗨𝗧𝗢-𝗥𝗘𝗣𝗟𝗬 𝗥𝗔𝗜𝗗𝗦  (chhod do, khud chalega)\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "`.reply`      🗡️ Auto reply — har msg pe reply\n"
                "`.rr`         🤣 Random reply — alag alag jawab\n"
                "`.hrr`        💗 Heart reply — emoji se chido\n"
                "`.flag`       🚩 Flag raid — flag se bhardo\n"
                "`.replygod`   😈 GOD reply — 3x power, brutal\n"
                "`.replydev <text> <count>`\n"
                "              🎯 Limit raid — X baar reply\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "💥 𝗦𝗣𝗔𝗠 / 𝗦𝗣𝗥𝗔𝗬  (chat bhar do)\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "`.spray <text>`        🌊 Spray — ruko mat, bhejo\n"
                "`.spam <n> <text>`     📨 N baar same msg bhejo\n"
                "`.rspam <n> <text>`    💀 Reply + Spam combo (BEAST)\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🔇 𝗠𝗨𝗧𝗘 / 𝗦𝗜𝗟𝗘𝗡𝗖𝗘\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "`.mute`       🔇 Local mute — is chat mein\n"
                "`.gmute`      🔕 Global mute — har jagah\n"
                "`.purge <n>`  🧹 N msgs delete karo\n"
                "`.throw`      👞 Group se bahar nikalo\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🛑 𝗦𝗧𝗢𝗣 𝗖𝗢𝗠𝗠𝗔𝗡𝗗𝗦\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "`.stop`  /  `.stopattack`  — Sab band karo\n"
                "`.sreply` — Auto reply band\n"
                "`.stopspray` — Spray band\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "💡 𝗧𝗜𝗣𝗦:\n"
                "• Pehle reply karo target pe, phir command\n"
                "• `.stop` se sab instantly band hoga\n"
                "• `.replygod` + `.spray` combo = 💀 MAX POWER\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🌟 𝗗𝗘𝗩 𝗔𝗗𝗩𝗔𝗡𝗖𝗘 𝗩𝟯 — 500+ Commands"
            )
            if event.out:
                await safe_edit(event, txt)
            else:
                await event.reply(txt)
        except Exception as e:
            await safe_edit(event, f"❌ Err → `{str(e)[:40]}`")


    @register_cmd("protect")
    async def cmd_protect(event, arg):
        """Protect YOURSELF from someone — their msgs auto-delete when they message you."""
        try:
            targets = await get_targets(event, arg)
            if not targets:
                enemy_list = ', '.join(str(x) for x in sorted(ENEMY_IDS)) or 'None'
                return await safe_edit(event,
                    "🛡️ **SELF PROTECTION**\n━━━━━━━━━━━━━━━\n"
                    f"Currently blocking: `{enemy_list}`\n\n"
                    "Usage: `.protect` (reply) ya `.protect <id>`\n"
                    "↳ Us insaan ke messages apne aap delete ho jaayenge\n"
                    "Remove: `.unprotect` (reply) ya `.unprotect <id>`"
                )
            added = []
            for uid in targets:
                ENEMY_IDS.add(uid)
                added.append(str(uid))
            await safe_edit(event,
                f"🛡️ **Self Protection ON** → `{', '.join(added)}`\n"
                "↳ Inke messages ab apne aap delete honge ✅"
            )
        except Exception as e:
            await safe_edit(event, f"❌ Protect Err → `{str(e)[:40]}`")


    @register_cmd("unprotect")
    async def cmd_unprotect(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ No target. Reply ya ID do.")
            removed = []
            for uid in targets:
                if uid in ENEMY_IDS:
                    ENEMY_IDS.discard(uid)
                    removed.append(str(uid))
            if removed:
                await safe_edit(event, f"🔓 **Protection Hata Di** → `{', '.join(removed)}`\n"
                    "↳ Ab inke messages delete nahi honge.")
            else:
                await safe_edit(event, "⚠️ Yeh IDs protect list mein nahi the.")
        except Exception as e:
            await safe_edit(event, f"❌ Unprotect Err → `{str(e)[:40]}`")


    @register_cmd("protectlist")
    async def cmd_protectlist(event, _):
        try:
            if not ENEMY_IDS:
                return await safe_edit(event, "🛡️ Koi bhi protect list mein nahi hai.")
            lines = "\n".join(f"• `{uid}`" for uid in sorted(ENEMY_IDS))
            await safe_edit(event,
                f"🛡️ **Self Protection List** ({len(ENEMY_IDS)})\n━━━━━━━━━━━━━━━\n{lines}\n"
                "↳ Inke messages apne aap delete hote hain"
            )
        except Exception as e:
            await safe_edit(event, f"❌ Err → `{str(e)[:40]}`")


    # ── FULL PROTECT — koi bhi userbot command owner ko target kare → auto-delete ──
    @register_cmd("fullprotect")
    async def cmd_fullprotect(event, arg):
        """
        .fullprotect on   → Agar koi tumhare message pe reply mein .command use kare → auto-delete + block
        .fullprotect off  → Band karo
        .fullprotect      → Status dekho
        """
        global full_protect
        try:
            a = arg.strip().lower()
            if a == "on":
                full_protect = True
                await safe_edit(event,
                    "🛡️ **Full Protect ON** ✅\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "Ab agar koi tumhare message pe reply mein koi bhi\n"
                    "userbot command chalaye → message auto-delete +\n"
                    "woh auto-block ho jaayega 🔒\n\n"
                    "💡 `.retaliate on` bhi on karo — attacker global mute bhi ho"
                )
            elif a == "off":
                full_protect = False
                await safe_edit(event, "🔓 **Full Protect OFF**\nAb commands delete nahi honge.")
            else:
                status = "🟢 ON" if full_protect else "🔴 OFF"
                await safe_edit(event,
                    f"🛡️ **Full Protect** → {status}\n\n"
                    "`.fullprotect on` — on karo\n"
                    "`.fullprotect off` — off karo\n"
                    "↳ Koi reply mein .command use kare toh auto-delete"
                )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    # ── SHIELD ALL — har jagah sab ke .commands delete karo ──
    @register_cmd("shield")
    async def cmd_shield(event, arg):
        """
        .shield on  → Har kisi ke userbot commands SARE chats mein auto-delete
        .shield off → Band karo
        """
        global shield_all
        try:
            a = arg.strip().lower()
            if a == "on":
                shield_all = True
                await safe_edit(event,
                    "⚔️ **SHIELD ALL ON** ✅\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "Ab har kisi ka har .command har chat mein\n"
                    "auto-delete ho jaayega — sirf tum commands chala sakte ho 👑\n\n"
                    "⚠️ Note: Yeh aggressive mode hai — sabke commands delete honge\n"
                    "`.shield off` se band karo jab chahiye"
                )
            elif a == "off":
                shield_all = False
                await safe_edit(event, "🔓 **Shield OFF**\nNormal mode restored.")
            else:
                status = "🟢 ON" if shield_all else "🔴 OFF"
                await safe_edit(event,
                    f"⚔️ **Shield All** → {status}\n\n"
                    "`.shield on` — Sabke .commands delete karo (max protection)\n"
                    "`.shield off` — Normal mode\n"
                    "↳ Is mode mein SIRF tum commands chala sakte ho"
                )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    # ── RETALIATE — attacker ko auto block+mute karo ──
    @register_cmd("retaliate")
    async def cmd_retaliate(event, arg):
        """
        .retaliate on  → Attacker auto ENEMY + global mute
        .retaliate off → Sirf delete, block mat karo
        """
        global auto_retaliate
        try:
            a = arg.strip().lower()
            if a == "on":
                auto_retaliate = True
                await safe_edit(event,
                    "⚡ **Auto Retaliate ON** ✅\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "Jo bhi tumhare upar .command use karega:\n"
                    "• Unka message delete ✅\n"
                    "• Auto ENEMY list mein add ✅\n"
                    "• Global mute ✅\n"
                    "Yeh sab automatically hoga 🔥"
                )
            elif a == "off":
                auto_retaliate = False
                await safe_edit(event,
                    "🔇 **Auto Retaliate OFF**\n"
                    "Ab sirf message delete hoga, block nahi."
                )
            else:
                status = "🟢 ON" if auto_retaliate else "🔴 OFF"
                await safe_edit(event,
                    f"⚡ **Auto Retaliate** → {status}\n\n"
                    "`.retaliate on` — Attacker auto block+mute\n"
                    "`.retaliate off` — Sirf delete, block nahi"
                )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    # ── PROTECTION STATUS — sab ek jagah dekho ──
    @register_cmd("protectionstatus")
    async def cmd_protectionstatus(event, _):
        try:
            fp  = "🟢 ON" if full_protect  else "🔴 OFF"
            sh  = "🟢 ON" if shield_all    else "🔴 OFF"
            ret = "🟢 ON" if auto_retaliate else "🔴 OFF"
            ad  = "🟢 ON" if antidel_enabled else "🔴 OFF"
            enemy_count  = len(ENEMY_IDS)
            muted_count  = len(global_muted) + len(muted_users)
            blocked_cmds = (
                ".mute .gmute .ban .kick .raid .attack .roast .diss\n"
                "   .war .savage .ultra .godwar .combo .troll .shame\n"
                "   .fire .devil .karma .ghost .legend .doom .spray\n"
                "   .rspam .countdown .spam .watchspam .lock .warn\n"
                "   .purge .pin .promote .demote .add .addbot ..."
            )
            await safe_edit(event,
                "╔══════════════════════════════════╗\n"
                "║  🛡️  𝗙𝗨𝗟𝗟 𝗣𝗥𝗢𝗧𝗘𝗖𝗧𝗜𝗢𝗡 𝗦𝗧𝗔𝗧𝗨𝗦  🛡️  ║\n"
                "╚══════════════════════════════════╝\n\n"
                f"🛡️ **Full Protect** → {fp}\n"
                f"   ↳ Koi reply mein command use kare → auto-delete\n\n"
                f"⚔️ **Shield All** → {sh}\n"
                f"   ↳ Sab ke commands har jagah delete\n\n"
                f"⚡ **Auto Retaliate** → {ret}\n"
                f"   ↳ Attacker auto enemy+muted\n\n"
                f"👁️ **Anti-Delete** → {ad}\n\n"
                f"📋 **Stats**\n"
                f"   Blocked users (ENEMY): `{enemy_count}`\n"
                f"   Muted users: `{muted_count}`\n\n"
                f"🔒 **Protected Commands** (auto-deleted):\n"
                f"   {blocked_cmds}\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "💡 Full protection ke liye:\n"
                "   `.shield on` + `.retaliate on`\n"
                "⚡ Dev"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    # ══════════════════════════════════════════════════════════════
    #              ⚡ GOD-LEVEL FEATURES (15 NEW COMMANDS) ⚡
    # ══════════════════════════════════════════════════════════════

    # ── 1. SHADOW BAN (stealth mute) ─────────────────────────────
    @register_cmd("smute")
    async def cmd_smute(event, arg):
        """Shadow mute — victim ke messages silently delete, unhe pata nahi chalega."""
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ Reply ya ID do.")
            added = [str(uid) for uid in targets]
            stealth_muted.update(targets)
            await safe_edit(event,
                f"👻 **Shadow Ban ON** → `{', '.join(added)}`\n"
                "↳ Inke messages silently delete honge — unhe pata nahi chalega 🤫"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    @register_cmd("sunmute")
    async def cmd_sunmute(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ Reply ya ID do.")
            removed = [str(uid) for uid in targets if uid in stealth_muted]
            stealth_muted -= targets
            await safe_edit(event, f"✅ Shadow ban hata diya → `{', '.join(removed) or 'None'}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    @register_cmd("smutelist")
    async def cmd_smutelist(event, _):
        try:
            if not stealth_muted:
                return await safe_edit(event, "👻 Koi shadow muted nahi hai.")
            lines = "\n".join(f"• `{x}`" for x in sorted(stealth_muted))
            await safe_edit(event, f"👻 **Shadow Muted** ({len(stealth_muted)})\n{lines}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── 2. GHOST PING ─────────────────────────────────────────────
    @register_cmd("ghostping")
    async def cmd_ghostping(event, arg):
        """Ping bhejo aur instantly delete — koi trace nahi."""
        try:
            target_msg = await event.get_reply_message()
            if not target_msg:
                return await safe_edit(event, "❌ Kisi ke message pe reply karo.")
            count = min(int(arg.strip()), 10) if arg.strip().isdigit() else 1
            for _ in range(count):
                try:
                    m = await bot.send_message(
                        event.chat_id,
                        f"[👻](tg://user?id={target_msg.sender_id})",
                        reply_to=target_msg.id
                    )
                    await asyncio.sleep(0.3)
                    await m.delete()
                except FloodWaitError as fw:
                    await asyncio.sleep(fw.seconds)
                except: pass
            try: await event.delete()
            except: pass
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── 3. STALK MODE ─────────────────────────────────────────────
    @register_cmd("stalk")
    async def cmd_stalk(event, arg):
        """Track karo jab target online aaye — Saved Messages mein alert."""
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ Reply ya ID do.")
            stalk_users.update(targets)
            added = [str(uid) for uid in targets]
            await safe_edit(event,
                f"👁️ **Stalk Mode ON** → `{', '.join(added)}`\n"
                "↳ Online aate hi Saved Messages mein alert aayega 🔔"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    @register_cmd("unstalk")
    async def cmd_unstalk(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ Reply ya ID do.")
            removed = [str(uid) for uid in targets if uid in stalk_users]
            stalk_users -= targets
            await safe_edit(event, f"✅ Stalk band → `{', '.join(removed) or 'None'}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    @register_cmd("stalklist")
    async def cmd_stalklist(event, _):
        try:
            if not stalk_users:
                return await safe_edit(event, "👁️ Koi stalk list mein nahi hai.")
            lines = "\n".join(f"• `{x}`" for x in sorted(stalk_users))
            await safe_edit(event, f"👁️ **Stalk List** ({len(stalk_users)})\n{lines}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── 4. GROUP NUKER ─────────────────────────────────────────────
    @register_cmd("nuke")
    async def cmd_nuke(event, arg):
        """God-level: Group ke sabhi non-admin members ko ban karo."""
        try:
            if arg.strip().lower() != "confirm":
                return await safe_edit(event,
                    "💣 **GROUP NUKER**\n━━━━━━━━━━━━━━━\n"
                    "Group ke sabhi non-admin members ban ho jaayenge!\n\n"
                    "⚠️ Confirm: `.nuke confirm`\n"
                    "🔴 Yeh action reversible nahi hai!"
                )
            msg = await safe_edit(event, "💣 **NUKING...** Please wait...")
            banned = 0
            failed = 0
            async for member in bot.iter_participants(event.chat_id, aggressive=True):
                if _is_owner_sender(member.id): continue
                if member.id in PROTECTED_IDS: continue
                p = getattr(member, "participant", None)
                if p and (getattr(p, "admin_rights", None) or getattr(p, "is_creator", False)):
                    continue
                try:
                    await bot(functions.channels.EditBannedRequest(
                        event.chat_id, member.id,
                        types.ChatBannedRights(until_date=None, view_messages=True)
                    ))
                    banned += 1
                    await asyncio.sleep(0.4)
                except FloodWaitError as fw:
                    await asyncio.sleep(fw.seconds)
                except:
                    failed += 1
            await safe_edit(msg,
                f"💣 **NUKE COMPLETE**\n━━━━━━━━━━━━━━━\n"
                f"✅ Banned: `{banned}`\n❌ Failed: `{failed}`\n\n💥 Group destroyed!"
            )
        except Exception as e:
            await safe_edit(event, f"❌ Nuke Err → `{str(e)[:60]}`")

    # ── 5. MASS DM ────────────────────────────────────────────────
    @register_cmd("massdm")
    async def cmd_massdm(event, arg):
        """Group ke har member ko DM bhejo."""
        try:
            if not arg.strip():
                return await safe_edit(event,
                    "📨 **MASS DM**\nUsage: `.massdm Tera message yahan`\n"
                    "↳ Group ke har member ko DM jaayega"
                )
            msg_text = arg.strip()
            msg = await safe_edit(event, "📨 **Mass DM shuru...** Please wait")
            sent = failed = 0
            async for member in bot.iter_participants(event.chat_id):
                if _is_owner_sender(member.id) or member.bot: continue
                try:
                    await bot.send_message(member.id, msg_text)
                    sent += 1
                    await asyncio.sleep(2)
                except FloodWaitError as fw:
                    await asyncio.sleep(fw.seconds + 5)
                except:
                    failed += 1
            await safe_edit(msg,
                f"📨 **Mass DM Done**\n✅ Sent: `{sent}`\n❌ Failed: `{failed}`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ MassDM Err → `{str(e)[:60]}`")

    # ── 6. STICKER BOMB & GIF BOMB ───────────────────────────────
    @register_cmd("stickerbomb")
    async def cmd_stickerbomb(event, arg):
        """Reply to sticker aur bomb karo."""
        try:
            target = await event.get_reply_message()
            if not target or not target.sticker:
                return await safe_edit(event, "❌ Kisi sticker pe reply karo.")
            count = min(int(arg.strip()), 30) if arg.strip().isdigit() else 5
            try: await event.delete()
            except: pass
            for _ in range(count):
                try:
                    await bot.send_file(event.chat_id, target.sticker)
                    await asyncio.sleep(0.2)
                except FloodWaitError as fw:
                    await asyncio.sleep(fw.seconds)
                except: break
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    @register_cmd("gifbomb")
    async def cmd_gifbomb(event, arg):
        """Reply to GIF aur bomb karo."""
        try:
            target = await event.get_reply_message()
            if not target or not (target.gif or target.video):
                return await safe_edit(event, "❌ Kisi GIF/video pe reply karo.")
            count = min(int(arg.strip()), 20) if arg.strip().isdigit() else 5
            file = target.gif or target.media
            try: await event.delete()
            except: pass
            for _ in range(count):
                try:
                    await bot.send_file(event.chat_id, file)
                    await asyncio.sleep(0.4)
                except FloodWaitError as fw:
                    await asyncio.sleep(fw.seconds)
                except: break
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── 7. KEYWORD ALERT ─────────────────────────────────────────
    @register_cmd("kalert")
    async def cmd_kalert(event, arg):
        """Kisi keyword pe alert set karo — Saved Messages mein notify."""
        try:
            if not arg.strip():
                if not kalert_keywords:
                    return await safe_edit(event,
                        "🔔 **Keyword Alert**\nUsage: `.kalert keyword`\n"
                        "Remove: `.unkalert keyword`"
                    )
                lines = "\n".join(f"• `{k}`" for k in kalert_keywords)
                return await safe_edit(event, f"🔔 **Active Alerts** ({len(kalert_keywords)})\n{lines}")
            kw = arg.strip().lower()
            kalert_keywords[kw] = kw
            await safe_edit(event,
                f"🔔 **Keyword Alert ON** → `{kw}`\n"
                "↳ Jab bhi koi yeh word kahe — alert milega"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    @register_cmd("unkalert")
    async def cmd_unkalert(event, arg):
        try:
            kw = arg.strip().lower()
            if kw in kalert_keywords:
                del kalert_keywords[kw]
                await safe_edit(event, f"✅ Alert hata diya → `{kw}`")
            else:
                await safe_edit(event, f"⚠️ `{kw}` list mein nahi tha.")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── 8. PROFILE CYCLER ─────────────────────────────────────────
    @register_cmd("cyclename")
    async def cmd_cyclename(event, arg):
        """Auto-rotate naam.\nUsage: .cyclename 30 Name1|Name2|Name3\nStop: .cyclename stop"""
        try:
            if arg.strip().lower() == "stop":
                t = cycle_tasks.pop("name", None)
                if t: t.cancel()
                return await safe_edit(event, "⏹️ Name cycling band.")
            parts = arg.strip().split(None, 1)
            if len(parts) < 2 or "|" not in parts[1]:
                return await safe_edit(event,
                    "🔄 **Cycle Name**\nUsage: `.cyclename 30 Name1|Name2|Name3`\nStop: `.cyclename stop`"
                )
            interval = max(10, int(parts[0]))
            names = [n.strip() for n in parts[1].split("|") if n.strip()]
            if len(names) < 2:
                return await safe_edit(event, "❌ Kam se kam 2 naam do.")
            t = cycle_tasks.pop("name", None)
            if t: t.cancel()
            async def _name_cycle(names=names, interval=interval):
                i = 0
                while True:
                    try:
                        await bot(functions.account.UpdateProfileRequest(first_name=names[i % len(names)]))
                        i += 1
                    except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                    except: pass
                    await asyncio.sleep(interval)
            cycle_tasks["name"] = asyncio.ensure_future(_name_cycle())
            await safe_edit(event,
                f"🔄 **Name Cycling ON** ✅\n"
                f"Names: `{'` → `'.join(names)}`\n"
                f"Interval: `{interval}s`\nStop: `.cyclename stop`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    @register_cmd("cyclebio")
    async def cmd_cyclebio(event, arg):
        """Auto-rotate bio.\nUsage: .cyclebio 60 Bio1|Bio2|Bio3\nStop: .cyclebio stop"""
        try:
            if arg.strip().lower() == "stop":
                t = cycle_tasks.pop("bio", None)
                if t: t.cancel()
                return await safe_edit(event, "⏹️ Bio cycling band.")
            parts = arg.strip().split(None, 1)
            if len(parts) < 2 or "|" not in parts[1]:
                return await safe_edit(event,
                    "🔄 **Cycle Bio**\nUsage: `.cyclebio 60 Bio1|Bio2|Bio3`\nStop: `.cyclebio stop`"
                )
            interval = max(10, int(parts[0]))
            bios = [b.strip() for b in parts[1].split("|") if b.strip()]
            t = cycle_tasks.pop("bio", None)
            if t: t.cancel()
            async def _bio_cycle(bios=bios, interval=interval):
                i = 0
                while True:
                    try:
                        await bot(functions.account.UpdateProfileRequest(about=bios[i % len(bios)]))
                        i += 1
                    except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                    except: pass
                    await asyncio.sleep(interval)
            cycle_tasks["bio"] = asyncio.ensure_future(_bio_cycle())
            await safe_edit(event,
                f"🔄 **Bio Cycling ON** ✅\nInterval: `{interval}s`\nStop: `.cyclebio stop`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── 9. AUTO-REJOIN ────────────────────────────────────────────
    @register_cmd("autorejoin")
    async def cmd_autorejoin(event, arg):
        global auto_rejoin_enabled
        try:
            a = arg.strip().lower()
            if a == "on":
                auto_rejoin_enabled = True
                await safe_edit(event,
                    "🔄 **Auto-Rejoin ON** ✅\n"
                    "↳ Agar kick/ban ho → automatic rejoin karega"
                )
            elif a == "off":
                auto_rejoin_enabled = False
                await safe_edit(event, "⏹️ Auto-Rejoin OFF.")
            else:
                s = "🟢 ON" if auto_rejoin_enabled else "🔴 OFF"
                await safe_edit(event, f"🔄 **Auto-Rejoin** → {s}\n`.autorejoin on/off`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── 10. PANIC MODE ────────────────────────────────────────────
    @register_cmd("panic")
    async def cmd_panic(event, _):
        """Emergency stop — sab raids, sprays, cycles, schedules band."""
        global full_protect, shield_all, auto_rejoin_enabled
        try:
            for t in list(spray_tasks.values()):
                try: t.cancel()
                except: pass
            spray_tasks.clear()
            for t in list(cycle_tasks.values()):
                try: t.cancel()
                except: pass
            cycle_tasks.clear()
            for t in list(sched_tasks.values()):
                try: t.cancel()
                except: pass
            sched_tasks.clear()
            for s in [reply_users, rr_users, flag_users, hrr_users, replygod_users,
                      attack_users, roast_users, diss_users, war_users, savage_users,
                      ultra_users, godwar_users, combo_users, troll_users, shame_users,
                      fire_users, devil_users, karma_users, ghost_users, legend_users, doom_users]:
                s.clear()
            replydev_users.clear()
            rspam_users.clear()
            full_protect = False
            shield_all = False
            auto_rejoin_enabled = False
            try:
                if os.path.exists(CLUSTER_FILE): os.remove(CLUSTER_FILE)
            except: pass
            await safe_edit(event,
                "🚨 **PANIC MODE** 🚨\n━━━━━━━━━━━━━━━\n"
                "✅ Sab raids stopped\n✅ Sab sprays stopped\n"
                "✅ Sab cycles stopped\n✅ Scheduled tasks cleared\n"
                "✅ Cluster raid cancelled\n✅ Protection modes reset\n\n"
                "⚡ Userbot clean state mein hai."
            )
        except Exception as e:
            await safe_edit(event, f"❌ Panic Err → `{str(e)[:60]}`")

    # ── 11. SCHEDULER ─────────────────────────────────────────────
    @register_cmd("sched")
    async def cmd_sched(event, arg):
        """Schedule karo koi bhi command.\nUsage: .sched 10m .attack @user\nTime: s/m/h"""
        try:
            a = arg.strip()
            if a == "list":
                if not sched_tasks:
                    return await safe_edit(event, "📅 Koi scheduled task nahi hai.")
                lines = "\n".join(f"• `{k}`" for k in sched_tasks)
                return await safe_edit(event, f"📅 **Scheduled** ({len(sched_tasks)})\n{lines}")
            if a == "clear":
                for t in list(sched_tasks.values()):
                    try: t.cancel()
                    except: pass
                sched_tasks.clear()
                return await safe_edit(event, "✅ Sab tasks cancel.")
            parts = a.split(None, 1)
            if len(parts) < 2:
                return await safe_edit(event,
                    "📅 **Scheduler**\nUsage: `.sched 30s .attack @user`\n"
                    "       `.sched 10m .spray Hello`\n"
                    "Time: `s`=sec  `m`=min  `h`=hour\n"
                    "List: `.sched list`  Clear: `.sched clear`"
                )
            time_str, cmd_text = parts[0], parts[1]
            t_unit = time_str[-1] if time_str[-1] in "smh" else "s"
            t_val  = time_str[:-1] if time_str[-1] in "smh" else time_str
            secs = int(t_val) * (1 if t_unit == "s" else 60 if t_unit == "m" else 3600)
            secs = min(secs, 86400)
            task_id = f"sched_{int(time.time())}"
            chat_id = event.chat_id
            async def _run_sched(secs=secs, cmd_text=cmd_text, chat_id=chat_id, tid=task_id):
                await asyncio.sleep(secs)
                try:
                    tmp = await bot.send_message(chat_id, cmd_text)
                    await asyncio.sleep(2)
                    await tmp.delete()
                except: pass
                sched_tasks.pop(tid, None)
            sched_tasks[task_id] = asyncio.ensure_future(_run_sched())
            unit_label = {"s": "seconds", "m": "minutes", "h": "hours"}.get(t_unit, "seconds")
            await safe_edit(event,
                f"📅 **Scheduled** ✅\n⏱ Run in: `{t_val} {unit_label}`\n"
                f"📝 Command: `{cmd_text}`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ Sched Err → `{str(e)[:60]}`")

    # ── 12. CHAIN BLAST ───────────────────────────────────────────
    @register_cmd("chain")
    async def cmd_chain(event, arg):
        """Rapid chain blast.\nUsage: .chain 5 Hello  or  .chain 3 Msg1|Msg2|Msg3"""
        try:
            parts = arg.strip().split(None, 1)
            if len(parts) < 2:
                return await safe_edit(event,
                    "⛓️ **Chain Blast**\nUsage: `.chain 5 Hello World`\n"
                    "       `.chain 3 Msg1|Msg2|Msg3`\nMax: 50"
                )
            count = min(int(parts[0]), 50)
            texts = [t.strip() for t in parts[1].split("|") if t.strip()]
            if not texts: return await safe_edit(event, "❌ Message do.")
            try: await event.delete()
            except: pass
            for i in range(count):
                try:
                    await bot.send_message(event.chat_id, texts[i % len(texts)])
                    await asyncio.sleep(0.15)
                except FloodWaitError as fw:
                    await asyncio.sleep(fw.seconds)
                except: break
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── 13. CLUSTER RAID ──────────────────────────────────────────
    @register_cmd("cluster")
    async def cmd_cluster(event, arg):
        """Sab hosted userbots ek saath attack karenge!\nUsage: .cluster attack @target\n.cluster stop"""
        try:
            a = arg.strip()
            if a.lower() == "stop":
                try:
                    if os.path.exists(CLUSTER_FILE): os.remove(CLUSTER_FILE)
                except: pass
                return await safe_edit(event, "⏹️ Cluster raid stop signal bheja.")
            parts = a.split(None, 1)
            if len(parts) < 2:
                return await safe_edit(event,
                    "🌐 **CLUSTER RAID** — Sab accounts ek saath attack!\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "`.cluster attack @target`\n`.cluster roast @target`\n"
                    "`.cluster war @target`\n`.cluster spray YourText`\n"
                    "`.cluster stop`\n\n⚡ Sab hosted userbots simultaneously fire!"
                )
            cmd_type, target_arg = parts[0].lower(), parts[1].strip()
            target_id = None
            try:
                ent = await bot.get_entity(target_arg)
                target_id = ent.id
            except:
                try: target_id = int(target_arg)
                except: pass
            if not target_id:
                return await safe_edit(event, "❌ Target nahi mila.")
            cluster_data = {
                "cmd": cmd_type, "target": target_id, "chat": event.chat_id,
                "issued_by": OWNER_ID, "expires": time.time() + 3600,
                "issued_at": time.time()
            }
            with open(CLUSTER_FILE, "w") as f:
                json.dump(cluster_data, f)
            await safe_edit(event,
                f"🌐 **CLUSTER RAID LAUNCHED** 🚀\n━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"💥 Command: `{cmd_type}`\n🎯 Target: `{target_id}`\n"
                "📡 Sab hosted userbots ko signal bheja gaya!\n\n"
                "⚡ DEV — GOD LEVEL RAID"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:60]}`")

    # ── 14. GHOST MODE ────────────────────────────────────────────
    @register_cmd("ghostmode")
    async def cmd_ghostmode(event, arg):
        """Invisible mode — no read receipts, no typing indicator."""
        global ghost_mode
        try:
            a = arg.strip().lower()
            if a in ("on", ""):
                ghost_mode = True
                await safe_edit(event,
                    "👻 **Ghost Mode ON** ✅\n━━━━━━━━━━━━━━━\n"
                    "• Auto read receipts: OFF\n"
                    "• Koi typing indicator nahi\n"
                    "• Completely invisible\n\n"
                    "Off: `.ghostmode off`"
                )
            elif a == "off":
                ghost_mode = False
                await safe_edit(event, "👁️ Ghost Mode OFF — Normal mode.")
            else:
                s = "🟢 ON" if ghost_mode else "🔴 OFF"
                await safe_edit(event, f"👻 **Ghost Mode** → {s}\n`.ghostmode on/off`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── 15. GOD STATS DASHBOARD ───────────────────────────────────
    @register_cmd("godstats")
    async def cmd_godstats(event, _):
        """God-level comprehensive dashboard."""
        try:
            up = int(time.time() - START_TIME)
            h, r = divmod(up, 3600); m, s = divmod(r, 60)
            uptime_str = f"{h}h {m}m {s}s"
            total_raid = sum(len(x) for x in [
                reply_users, rr_users, flag_users, hrr_users, replygod_users,
                attack_users, roast_users, diss_users, war_users, savage_users,
                ultra_users, godwar_users, combo_users, troll_users, shame_users,
                fire_users, devil_users, karma_users, ghost_users, legend_users, doom_users
            ])
            fp  = "🟢" if full_protect      else "🔴"
            sh  = "🟢" if shield_all        else "🔴"
            ret = "🟢" if auto_retaliate    else "🔴"
            gm  = "🟢" if ghost_mode        else "🔴"
            ar  = "🟢" if auto_rejoin_enabled else "🔴"
            ad  = "🟢" if antidel_enabled   else "🔴"
            cl  = "🟢 ACTIVE" if os.path.exists(CLUSTER_FILE) else "🔴 None"
            await safe_edit(event,
                "╔══════════════════════════════════╗\n"
                "║    ⚡  𝗗𝗘𝗩 𝗚𝗢𝗗 𝗗𝗔𝗦𝗛𝗕𝗢𝗔𝗥𝗗  ⚡    ║\n"
                "╚══════════════════════════════════╝\n\n"
                f"⏱️ Uptime: `{uptime_str}`\n\n"
                f"💀 **ATTACK**\n"
                f"   Raid targets: `{total_raid}` | Sprays: `{len(spray_tasks)}`\n"
                f"   Scheduled: `{len(sched_tasks)}` | Cycles: `{len(cycle_tasks)}`\n"
                f"   Cluster: {cl}\n\n"
                f"🛡️ **PROTECTION**\n"
                f"   {fp} FullProtect  {sh} Shield  {ret} Retaliate\n"
                f"   {gm} GhostMode   {ar} AutoRejoin  {ad} AntiDel\n\n"
                f"🚫 **BLOCKED**\n"
                f"   Enemy: `{len(ENEMY_IDS)}` | Shadow: `{len(stealth_muted)}`\n"
                f"   Muted: `{len(muted_users)}` | GMuted: `{len(global_muted)}`\n\n"
                f"👁️ **MONITORING**\n"
                f"   Stalk: `{len(stalk_users)}` | "
                f"Alerts: `{len(kalert_keywords)}` | "
                f"WatchSpam: `{len(watch_spam)}`\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "⚡ **Dev** — GOD LEVEL"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:60]}`")

    # ══════════════════════════════════════════════════════════════
    #        ☠️  WORLD-FIRST UNIQUE COMMANDS — NEVER SEEN BEFORE ☠️
    # ══════════════════════════════════════════════════════════════

    # ── RAGEGOD — 16 raid types simultaneously on one target ─────
    @register_cmd("ragegod")
    async def cmd_ragegod(event, arg):
        """Nuclear option: ALL 16 raid types simultaneously on one target."""
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event,
                    "☠️ **RAGEGOD** — Nuclear Option\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "Ek hi target pe **16 raid types** simultaneously!\n"
                    "Usage: `.ragegod` (reply) ya `.ragegod @user`\n"
                    "Stop: `.stopall`"
                )
            for uid in targets:
                for s in [attack_users, roast_users, diss_users, war_users,
                          savage_users, ultra_users, godwar_users, combo_users,
                          troll_users, shame_users, fire_users, devil_users,
                          karma_users, ghost_users, legend_users, doom_users,
                          reply_users, replygod_users, flag_users, hrr_users]:
                    s.add(uid)
            names = ', '.join(f'`{u}`' for u in targets)
            await safe_edit(event,
                f"☠️ **RAGEGOD ACTIVATED** ☠️\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🎯 Target(s): {names}\n"
                f"💥 **20 attack modes** simultaneously LIVE\n"
                f"🔥 Har message pe 20 alag raids fire honge\n\n"
                f"⚡ Stop: `.stopall`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── SYMBIOTE — reply to EVERYONE who speaks in a chat ────────
    @register_cmd("symbiote")
    async def cmd_symbiote(event, arg):
        """Possession mode: reply to EVERY person who speaks with a personalized attack."""
        try:
            a = arg.strip().lower()
            if a == "off" or a == "stop":
                symbiote_chats.discard(event.chat_id)
                return await safe_edit(event, "⏹️ Symbiote mode OFF.")
            symbiote_chats.add(event.chat_id)
            await safe_edit(event,
                "🦠 **SYMBIOTE MODE ON** ✅\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "Is chat mein ab **har insaan** jo message karega\n"
                "usse ek personalized attack reply milega.\n\n"
                "Group feel karega ki woh possessed hai 👻\n"
                "Off: `.symbiote off`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── VOODOO — Zalgo chaos message that lags/breaks clients ────
    @register_cmd("voodoo")
    async def cmd_voodoo(event, arg):
        """Client-breaking Zalgo + Unicode chaos message — lags weak Telegram clients."""
        try:
            base = arg.strip() or "ᴅᴇᴠ"
            zalgo_text = _make_zalgo(base, intensity=10)
            rtl = "\u202e"   # Right-to-left override
            zwsp = "\u200b"  # Zero-width space
            chaos = (
                f"{rtl}{''.join([c + zwsp for c in '💀☠️🩸👁️🔥'])}\n"
                f"{zalgo_text}\n"
                f"{'̸̡̛̞̟̠͇̤͓͚͖͍͎̮̯̲̳͉̖͕̖̣̘̙̙̥̦̦̪̼̗͕̠͕͎͎̺͍͙͖̯͇͈̩͈̪̘͚̮̩̺̝͎̯̯̯̥͖͙̟͓̘̤̺̟͕̺͕' * 1}\n"
                f"{rtl}{'ꮤꮋꮬ'.join(['⛧'] * 5)}\n"
                f"{''.join([chr(0x1D400 + i % 52) for i in range(20)])}\n"
                f"☠️{' ̶' * 15}☠️"
            )
            try: await event.delete()
            except: pass
            await bot.send_message(event.chat_id, chaos)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── DARKARTS — 5-step escalating psychological warfare ───────
    @register_cmd("darkarts")
    async def cmd_darkarts(event, arg):
        """5-part escalating psychological warfare — makes target's soul tremble."""
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event,
                    "🌑 **DARK ARTS**\n"
                    "Usage: `.darkarts` (reply) ya `.darkarts @user`\n"
                    "↳ 5-step escalating psychological attack"
                )
            for uid in targets:
                if uid in darkarts_running:
                    return await safe_edit(event, f"⚠️ Dark arts already running on `{uid}`")
                darkarts_running.add(uid)
                async def _run_darkarts(target_id=uid, chat=event.chat_id):
                    delays = [0, 4, 8, 14, 22]
                    for i, (delay, msg) in enumerate(zip(delays, _DARK_ARTS)):
                        await asyncio.sleep(delay)
                        try:
                            await bot.send_message(chat, msg, reply_to=event.reply_to_msg_id)
                        except FloodWaitError as fw:
                            await asyncio.sleep(fw.seconds)
                        except: pass
                    darkarts_running.discard(target_id)
                asyncio.ensure_future(_run_darkarts())
            await safe_edit(event,
                f"🌑 **DARK ARTS INITIATED** 🌑\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"5 psychological messages fire honge...\n"
                f"Har message pehle se zyada devastating.\n"
                f"⏳ Total duration: ~22 seconds\n\n"
                f"🩸 Rooh kaap jaayegi..."
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── GODMODE — Everything ON simultaneously ───────────────────
    @register_cmd("godmode")
    async def cmd_godmode(event, arg):
        """Activate EVERYTHING: all shields + all attacks. Become untouchable."""
        global god_mode_active, full_protect, shield_all, auto_retaliate, ghost_mode, auto_rejoin_enabled
        try:
            a = arg.strip().lower()
            if a == "off":
                god_mode_active = False
                full_protect = False
                shield_all = False
                return await safe_edit(event, "⏹️ God Mode OFF. Normal mode.")
            # ACTIVATE ALL
            god_mode_active = True
            full_protect = True
            shield_all = True
            auto_retaliate = True
            ghost_mode = True
            auto_rejoin_enabled = True
            await safe_edit(event,
                "👑 **G O D   M O D E   A C T I V A T E D** 👑\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "✅ Shield All — Sabke commands delete\n"
                "✅ Full Protect — Koi target nahi kar sakta\n"
                "✅ Auto Retaliate — Attacker auto-blocked\n"
                "✅ Ghost Mode — Completely invisible\n"
                "✅ Auto-Rejoin — Kick proof\n\n"
                "🔱 **TUM AB FULLY UNTOUCHABLE HO** 🔱\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "Off: `.godmode off`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── PESTILENCE — Attack ALL group members simultaneously ─────
    @register_cmd("pestilence")
    async def cmd_pestilence(event, arg):
        """Digital plague: attack EVERY member of the group at once."""
        try:
            a = arg.strip().lower()
            if a == "stop":
                t = pestilence_tasks.pop(event.chat_id, None)
                if t:
                    try: t.cancel()
                    except: pass
                # Remove only members that were added by pestilence for this chat
                p_members = pestilence_tasks.get(f"members_{event.chat_id}", set())
                for uid in p_members:
                    attack_users.discard(uid)
                    roast_users.discard(uid)
                    war_users.discard(uid)
                pestilence_tasks.pop(f"members_{event.chat_id}", None)
                return await safe_edit(event, "⏹️ Pestilence stopped. Targets cleared.")
            msg = await safe_edit(event, "🦠 **PESTILENCE scanning group...**")
            members = []
            async for m in bot.iter_participants(event.chat_id):
                if _is_owner_sender(m.id) or m.bot: continue
                if m.id in PROTECTED_IDS: continue
                members.append(m.id)
            if not members:
                return await safe_edit(msg, "❌ Koi target nahi mila.")
            # Store member list so stop can selectively remove them
            pestilence_tasks[f"members_{event.chat_id}"] = set(members)
            for uid in members:
                attack_users.add(uid)
                roast_users.add(uid)
                war_users.add(uid)
            await safe_edit(msg,
                f"🦠 **PESTILENCE UNLEASHED** 🦠\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"☠️ Infected: `{len(members)}` members\n"
                f"💀 3 raid types on EVERY member\n"
                f"🔥 Har message pe group mein attack fire hoga\n\n"
                f"Yeh group ab mera hai. 😈\n"
                f"Stop: `.pestilence stop`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:60]}`")

    # ── VOID — Omniscient one-shot psychological nuke ─────────────
    @register_cmd("void")
    async def cmd_void(event, arg):
        """Single devastating psychological strike — makes target feel completely watched."""
        try:
            target_msg = await event.get_reply_message()
            target_name = ""
            if target_msg:
                try:
                    sender = await target_msg.get_sender()
                    target_name = getattr(sender, "first_name", "") or ""
                except: pass
            strike = random.choice(_VOID_MSGS)
            if target_name:
                strike = f"**{target_name}**,\n\n{strike}"
            prefix = (
                "┌──────────────────────────┐\n"
                "│  💀  V O I D  S T R I K E  💀  │\n"
                "└──────────────────────────┘\n\n"
            )
            try: await event.delete()
            except: pass
            await bot.send_message(
                event.chat_id, prefix + strike,
                reply_to=getattr(target_msg, "id", None)
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── HAUNT — React + reply to EVERY message from a target ─────
    @register_cmd("haunt")
    async def cmd_haunt(event, arg):
        """Haunt a target: react to and reply to every single message they send."""
        try:
            targets = await get_targets(event, arg)
            if not targets:
                if not haunt_users:
                    return await safe_edit(event,
                        "👻 **HAUNT**\nUsage: `.haunt` (reply) ya `.haunt @user`\n"
                        "↳ Target ke har message pe react + reply\nStop: `.unhaunt` (reply)"
                    )
                lines = "\n".join(f"• `{x}`" for x in haunt_users)
                return await safe_edit(event, f"👻 **Haunting** ({len(haunt_users)})\n{lines}")
            haunt_users.update(targets)
            names = ', '.join(f'`{u}`' for u in targets)
            await safe_edit(event,
                f"👻 **HAUNT ACTIVATED** → {names}\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "Inke **har message** pe:\n"
                "👁️ Auto-react karunga\n"
                "💀 Auto-reply karunga\n\n"
                "Yeh feel karega ki woh haunted hai.\nStop: `.unhaunt` (reply)"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    @register_cmd("unhaunt")
    async def cmd_unhaunt(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ Reply ya ID do.")
            removed = [str(uid) for uid in targets if uid in haunt_users]
            haunt_users -= targets
            await safe_edit(event, f"✅ Haunt band → `{', '.join(removed) or 'None'}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── ECHO — Forward target's own messages back to them ────────
    @register_cmd("echo")
    async def cmd_echo(event, arg):
        """Forward target's last N messages back to the chat — confront with their history."""
        try:
            target_msg = await event.get_reply_message()
            if not target_msg:
                return await safe_edit(event,
                    "🔊 **ECHO**\nKisi ke message pe reply karke `.echo 5`\n"
                    "↳ Unke last N messages wapas bhejega"
                )
            target_id = target_msg.sender_id
            n = min(int(arg.strip()), 20) if arg.strip().isdigit() else 5
            msgs = []
            async for m in bot.iter_messages(event.chat_id, from_user=target_id, limit=n):
                if m.text: msgs.append(m.text)
            if not msgs:
                return await safe_edit(event, "❌ Koi text message nahi mila.")
            try: await event.delete()
            except: pass
            header = await bot.send_message(
                event.chat_id,
                f"🔊 **[ECHO]** — Tumhari khud ki baatein:\n━━━━━━━━━━━━━━━",
                reply_to=target_msg.id
            )
            for txt in reversed(msgs):
                try:
                    await bot.send_message(event.chat_id, f"│ _{txt[:300]}_")
                    await asyncio.sleep(0.5)
                except FloodWaitError as fw:
                    await asyncio.sleep(fw.seconds)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── TIMEBOMB — Self-destructing message ──────────────────────
    @register_cmd("timebomb")
    async def cmd_timebomb(event, arg):
        """Send a message that self-destructs after N seconds."""
        try:
            parts = arg.strip().split(None, 1)
            if len(parts) < 2:
                return await safe_edit(event,
                    "💣 **TIME BOMB**\nUsage: `.timebomb 10 Your message`\n"
                    "↳ Message N seconds baad apne aap delete ho jaayega"
                )
            secs = min(int(parts[0]), 300)
            text = parts[1]
            try: await event.delete()
            except: pass
            m = await bot.send_message(
                event.chat_id, f"💣 **[{secs}s]** {text}",
                reply_to=event.reply_to_msg_id
            )
            async def _destruct(msg=m, s=secs):
                for remaining in range(s, 0, -max(1, s//5)):
                    await asyncio.sleep(max(1, s//5))
                    try: await msg.edit(f"💣 **[{remaining}s]** {text}")
                    except: pass
                await asyncio.sleep(1)
                try: await msg.delete()
                except: pass
            asyncio.ensure_future(_destruct())
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── LOCKDOWN — Complete multi-layered block on one target ────
    @register_cmd("lockdown")
    async def cmd_lockdown(event, arg):
        """Ultimate block: enemy + shadow mute + global mute + watchspam all at once."""
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event,
                    "🔒 **LOCKDOWN**\nUsage: `.lockdown` (reply) ya `.lockdown @user`\n"
                    "↳ 5-layer simultaneous block — target completely silenced"
                )
            for uid in targets:
                ENEMY_IDS.add(uid)
                stealth_muted.add(uid)
                global_muted.add(uid)
                muted_users.add(uid)
                watch_spam[(event.chat_id, uid)] = {"limit": 0, "seconds": 999, "times": []}
            names = ', '.join(f'`{u}`' for u in targets)
            await safe_edit(event,
                f"🔒 **LOCKDOWN ENGAGED** → {names}\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "✅ Layer 1: ENEMY list\n"
                "✅ Layer 2: Shadow mute (invisible)\n"
                "✅ Layer 3: Global mute\n"
                "✅ Layer 4: Local mute\n"
                "✅ Layer 5: WatchSpam (0 msg tolerance)\n\n"
                "🔱 Target ab **completely silenced** hai."
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── MATRIX — Digital rain visual bomb ────────────────────────
    @register_cmd("matrix")
    async def cmd_matrix(event, arg):
        """Send Matrix digital rain spam — visually overwhelming."""
        try:
            lines = min(int(arg.strip()), 15) if arg.strip().isdigit() else 8
            try: await event.delete()
            except: pass
            for _ in range(lines):
                rain = "".join(random.choice(_MATRIX_CHARS) for _ in range(random.randint(20, 35)))
                color_rain = f"`{rain}`"
                try:
                    await bot.send_message(event.chat_id, color_rain)
                    await asyncio.sleep(0.2)
                except FloodWaitError as fw:
                    await asyncio.sleep(fw.seconds)
                except: break
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── APOCALYPSE — Ultimate devastation: ragegod + lockdown ────
    @register_cmd("apocalypse")
    async def cmd_apocalypse(event, arg):
        """The ultimate weapon: ragegod + lockdown + darkarts + void simultaneously."""
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event,
                    "💀 **APOCALYPSE** — The Final Weapon\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "RAGEGOD + LOCKDOWN + DARK ARTS + VOID\n"
                    "Sab ek saath. Koi wapas nahi aata.\n\n"
                    "Usage: `.apocalypse` (reply) ya `.apocalypse @user`\n"
                    "⚠️ IRREVERSIBLE — Use wisely."
                )
            for uid in targets:
                # RAGEGOD — all 20 raid types
                for s in [attack_users, roast_users, diss_users, war_users,
                          savage_users, ultra_users, godwar_users, combo_users,
                          troll_users, shame_users, fire_users, devil_users,
                          karma_users, ghost_users, legend_users, doom_users,
                          reply_users, replygod_users, flag_users, hrr_users]:
                    s.add(uid)
                # LOCKDOWN — all 5 mute layers
                ENEMY_IDS.add(uid)
                stealth_muted.add(uid)
                global_muted.add(uid)
                muted_users.add(uid)
                watch_spam[(event.chat_id, uid)] = {"limit": 0, "seconds": 999, "times": []}
                # HAUNT
                haunt_users.add(uid)
                # DARK ARTS
                if uid not in darkarts_running:
                    darkarts_running.add(uid)
                    async def _da(target_id=uid, chat=event.chat_id):
                        for delay, msg_text in zip([0, 5, 10, 16, 24], _DARK_ARTS):
                            await asyncio.sleep(delay)
                            try: await bot.send_message(chat, msg_text)
                            except: pass
                        darkarts_running.discard(target_id)
                    asyncio.ensure_future(_da())

            # VOID strike
            strike = random.choice(_VOID_MSGS)
            try:
                await bot.send_message(
                    event.chat_id,
                    "┌──────────────────────────┐\n"
                    "│  ☠️  A P O C A L Y P S E  ☠️  │\n"
                    "└──────────────────────────┘\n\n" + strike,
                    reply_to=event.reply_to_msg_id
                )
            except: pass

            names = ', '.join(f'`{u}`' for u in targets)
            await safe_edit(event,
                f"☠️ **A P O C A L Y P S E** ☠️\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🎯 Target(s): {names}\n\n"
                f"✅ RAGEGOD — 20 raids simultaneously\n"
                f"✅ LOCKDOWN — 5-layer complete silence\n"
                f"✅ HAUNT — har message haunted\n"
                f"✅ DARK ARTS — 5-step psy-war (24s)\n"
                f"✅ VOID STRIKE — soul shattered\n\n"
                f"🩸 **Koi wapas nahi aata.** 🩸\n"
                f"⚡ Dev — GOD LEVEL"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:60]}`")

    # ── HEAL STATUS — Full self-healing dashboard ────────────────
    @register_cmd("healstatus")
    async def cmd_healstatus(event, _):
        """Show complete self-healing system status."""
        try:
            status = "🟢 ACTIVE" if _heal_autofix_enabled else "🔴 PAUSED"
            atk    = "⚠️ SLOWED" if _heal_attacks_paused else "✅ Normal"
            net    = f"{'🔴' if _heal_connection_fails >= 3 else '🟢'} Fails: `{_heal_connection_fails}`"
            mem    = (
                f"Stalk cache: `{len(stalk_last_seen)}`\n"
                f"   Sched tasks: `{len(sched_tasks)}`  Cycle tasks: `{len(cycle_tasks)}`\n"
                f"   Antidel cache: `{len(antidel_cache)}`\n"
                f"   DarkArts active: `{len(darkarts_running)}`"
            )
            log_lines = "\n".join(f"  `{l}`" for l in (_heal_fix_log[-8:] or ["No fixes yet"]))
            await safe_edit(event,
                "╔══════════════════════════════════╗\n"
                "║  🔧  S E L F - H E A L  S Y S T E M  🔧  ║\n"
                "╚══════════════════════════════════╝\n\n"
                f"🤖 **AutoFix Engine:** {status}\n"
                f"⚡ **Attack Speed:** {atk} → `{SPRAY_DELAY:.2f}s/msg`\n"
                f"📡 **Connection:** {net}\n\n"
                f"🧠 **Memory Health**\n"
                f"   {mem}\n\n"
                f"📋 **Recent Auto-Fixes** (last 8)\n"
                f"{log_lines}\n\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"Toggle: `.autofix on/off`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:60]}`")

    # ── AUTOFIX — Toggle self-healing on/off ─────────────────────
    @register_cmd("autofix")
    async def cmd_autofix(event, arg):
        """Enable/disable the self-healing system."""
        global _heal_autofix_enabled
        try:
            a = arg.strip().lower()
            if a == "off":
                _heal_autofix_enabled = False
                await safe_edit(event,
                    "⏹️ **AutoFix OFF**\n"
                    "Self-healing system paused.\n"
                    "Watchdog, memory doctor, error monitor — sab band.\n"
                    "On karne ke liye: `.autofix on`"
                )
            elif a == "on" or a == "":
                _heal_autofix_enabled = True
                await safe_edit(event,
                    "✅ **AutoFix ON** 🔧\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "🛡️ Connection Watchdog: active\n"
                    "🧹 Memory Doctor: active\n"
                    "📊 Error Rate Monitor: active\n"
                    "💥 Spray Crash Guard: active\n\n"
                    "Bot ab khud apni problems fix karega 🚀"
                )
            else:
                s = "🟢 ON" if _heal_autofix_enabled else "🔴 OFF"
                await safe_edit(event, f"🔧 **AutoFix** → {s}\n`.autofix on/off`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── BLACKOUT — Delete ALL messages in group (admin) ──────────
    @register_cmd("blackout")
    async def cmd_blackout(event, arg):
        """Admin power: delete ALL messages in the group. Complete wipe."""
        try:
            if arg.strip().lower() != "confirm":
                return await safe_edit(event,
                    "⬛ **BLACKOUT**\n"
                    "Group ke SARE messages delete ho jaayenge!\n"
                    "Confirm: `.blackout confirm`\n"
                    "⚠️ Admin rights required."
                )
            msg = await safe_edit(event, "⬛ **BLACKOUT in progress...**")
            deleted = 0
            async for m in bot.iter_messages(event.chat_id, limit=3000):
                try:
                    await m.delete()
                    deleted += 1
                    if deleted % 50 == 0:
                        try: await msg.edit(f"⬛ Deleted: `{deleted}`...")
                        except: pass
                    await asyncio.sleep(0.05)
                except FloodWaitError as fw:
                    await asyncio.sleep(fw.seconds)
                except: pass
            try:
                await bot.send_message(
                    event.chat_id,
                    f"⬛ **BLACKOUT COMPLETE**\n🗑️ Deleted: `{deleted}` messages\n⚡ Dev"
                )
            except: pass
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:60]}`")

    # ── Kiss GIF URLs (randomly picked each loop iteration) ───────
    # ── Kiss GIF cache — fetched live from Tenor on first use ─────
    _KISS_GIFS: list = []   # filled at runtime via _load_kiss_gifs()
    _KISS_GIFS_LOADED = False

    async def _load_kiss_gifs():
        """Fetch anime-kiss GIFs from Tenor API — uses built-in urllib only."""
        global _KISS_GIFS, _KISS_GIFS_LOADED
        try:
            import urllib.request as _ur
            import json as _json
            queries = ["anime kiss muah", "muah kiss cute", "anime couple kiss"]
            urls: list = []

            def _fetch_tenor(q: str):
                api = (
                    "https://tenor.googleapis.com/v2/search"
                    f"?q={q.replace(' ', '+')}"
                    "&key=AIzaSyAyimkuYQYF_FXVALexPuGQctUWRURdCyk"
                    "&client_key=dev_bot&limit=8&media_filter=gif"
                )
                with _ur.urlopen(api, timeout=8) as r:
                    return _json.loads(r.read().decode())

            for q in queries:
                try:
                    data = await asyncio.to_thread(_fetch_tenor, q)
                    for result in data.get("results", []):
                        try:
                            gif_url = result["media_formats"]["gif"]["url"]
                            urls.append(gif_url)
                        except Exception:
                            pass
                except Exception:
                    pass

            if urls:
                _KISS_GIFS = urls
                _KISS_GIFS_LOADED = True
                print(f"[KISS] Loaded {len(urls)} GIFs from Tenor ✅")
            else:
                raise ValueError("No results")
        except Exception as e:
            # Fallback: static Giphy CDN links guaranteed to work
            print(f"[KISS] Tenor fetch failed ({e}), using fallback GIFs")
            _KISS_GIFS = [
                "https://media0.giphy.com/media/G3va31oEEnIkM/giphy.gif",
                "https://media0.giphy.com/media/FqBTvSNjNzeZW/giphy.gif",
                "https://media0.giphy.com/media/ZbecNMPsM21c4/giphy.gif",
                "https://media0.giphy.com/media/yoJC2K6rCzwNsuWyqI/giphy.gif",
                "https://media0.giphy.com/media/dTJd5ygpxkzWo/giphy.gif",
                "https://media0.giphy.com/media/4TuRSvk5PvjyeMJuHM/giphy.gif",
                "https://media0.giphy.com/media/6ra84Uso2hoir3HCpx/giphy.gif",
                "https://media0.giphy.com/media/l0Nwvo3slpo9vDMXK/giphy.gif",
            ]
            _KISS_GIFS_LOADED = True

    # ── Muah captions — har GIF ke saath ek alag caption ─────────
    _KISS_CAPTIONS = [
        "Muah 💋",
        "Muah Muah 💋💋",
        "💋 Muah~ ",
        "Muah 😘💋",
        "💋 Pyaar se~",
        "Muah 💋❤️",
        "😘 Muah!",
        "💋💋 Muah Muah!",
        "Muah 💋🌹",
        "Muah~ 😍💋",
    ]

    # ── kiss tasks dict (chat_id → Task) ─────────────────────────
    kiss_tasks: Dict[int, asyncio.Task] = {}

    @register_cmd("kiss")
    async def cmd_kiss(event, _):
        try:
            chat_id = event.chat_id

            # Agar pehle se chal raha hai to cancel karke naya shuru
            old = kiss_tasks.pop(chat_id, None)
            if old:
                old.cancel()

            # Reply context
            reply_to   = None
            target_name = "Chat"
            if event.is_reply:
                rep = await event.get_reply_message()
                reply_to = rep.id
                try:
                    sender = await rep.get_sender()
                    target_name = sender.first_name if sender else "Unhe"
                except:
                    pass

            await safe_edit(event,
                f"💋 **Kiss GIF loop shuru!**\n"
                f"🎯 Target → `{target_name}`\n"
                f"🌊 Baar baar GIF + Muah jaata rahega~\n"
                f"⏹️ Band karo: `.stopkiss`"
            )

            async def _kiss_loop():
                # Pehle GIFs load karo agar nahi hain
                if not _KISS_GIFS_LOADED or not _KISS_GIFS:
                    await _load_kiss_gifs()
                idx = 0
                while True:
                    try:
                        gif_url = _KISS_GIFS[idx % len(_KISS_GIFS)]
                        caption = _KISS_CAPTIONS[idx % len(_KISS_CAPTIONS)]
                        idx += 1
                        try:
                            # GIF + caption — ek saath bhejo
                            await bot.send_file(
                                chat_id,
                                file=gif_url,
                                caption=caption,
                                reply_to=reply_to,
                            )
                        except Exception:
                            # GIF fail ho to sirf text bhejo
                            await bot.send_message(chat_id, caption, reply_to=reply_to)

                        delay = max(1.5, _human_delay() if _humanize_enabled else SPRAY_DELAY)
                        await asyncio.sleep(delay)

                    except FloodWaitError as fw:
                        await asyncio.sleep(fw.seconds + 1)
                    except asyncio.CancelledError:
                        break
                    except Exception:
                        await asyncio.sleep(2)

            task = asyncio.ensure_future(_kiss_loop())
            kiss_tasks[chat_id] = task

        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    @register_cmd("stopkiss")
    async def cmd_stopkiss(event, _):
        try:
            task = kiss_tasks.pop(event.chat_id, None)
            if task:
                task.cancel()
                await safe_edit(event, "⏹️ Kiss loop band ho gaya 💔")
            else:
                await safe_edit(event, "⚠️ Koi kiss loop chal nahi raha.")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    @register_cmd("ping")
    async def cmd_ping(event, _):
        try:
            t0 = time.perf_counter()
            try:
                if event.out: msg = await event.edit("🏓 𝐏ɪɴɢ...")
                else: msg = await event.reply("🏓 𝐏ɪɴɢ...")
            except: msg = None
            t1 = time.perf_counter()
            ms = round((t1 - t0) * 1000)
            try:
                if msg: await msg.edit(f"🏓 𝐏ᴏɴɢ → `{ms} ms`")
                else: await event.reply(f"🏓 𝐏ᴏɴɢ → `{ms} ms`")
            except: pass
        except Exception as e:
            await safe_edit(event, f"❌ 𝐏ɪɴɢ 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("alive")
    async def cmd_alive(event, _):
        try:
            # ── Live stats ──────────────────────────────────────────────
            elapsed  = int(time.time() - START_TIME)
            h, r     = divmod(elapsed, 3600)
            m,  s    = divmod(r, 60)
            uptime_str = f"{h}h {m}m {s}s"
            try:
                me    = await bot.get_me()
                uname = f"@{me.username}" if me.username else me.first_name
                fname = me.first_name or "User"
            except:
                uname = "Unknown"; fname = "Boss"

            t0    = time.time()
            await bot(functions.updates.GetStateRequest())
            ping  = round((time.time() - t0) * 1000, 1)

            total_cmds = len(commands)

            # ── Status badges ───────────────────────────────────────────
            fw_badge  = "🏰 FORTRESS"   if _fortress_mode      else "〰️ Normal"
            hu_badge  = "🎲 HUMANIZE"   if _humanize_enabled   else "📏 Fixed"
            af_badge  = "🔧 AUTO-FIX"   if _heal_autofix_enabled else "⚪ Manual"
            gm_badge  = "👻 GHOST"      if ghost_mode          else "👁️ Visible"

            # ── Active attack count ─────────────────────────────────────
            atk_count  = sum(1 for v in spray_tasks.values() if not v.done()) if spray_tasks else 0
            raid_count = sum(len(x) for x in [
                attack_users, roast_users, diss_users, war_users,
                savage_users, ultra_users, godwar_users, combo_users,
            ])

            txt = (
                "╔══════════════════════════════════════╗\n"
                "║                                      ║\n"
                "║   ░█▀▄▀█ ░█─░█ ▀▀█▀▀ ░█▀▀▀█ ░█▀▀▀   ║\n"
                "║   ░█░█░█ ░█▀▀█ ─░█── ░█──░█ ░█▀▀▀   ║\n"
                "║   ░█──░█ ░█─░█ ─░█── ░█▄▄▄█ ░█▄▄▄   ║\n"
                "║                                      ║\n"
                f"║          𝗗𝗘𝗩  𝗔𝗗𝗩𝗔𝗡𝗖𝗘  𝗩𝟯           ║\n"
                "║      ⚡ ᴘᴏᴡᴇʀᴇᴅ ʙʏ ᴛᴇᴄʜ ᴢᴏɴᴇ ⚡      ║\n"
                "╚══════════════════════════════════════╝\n\n"

                "┌─────────────  📡  𝗦𝗬𝗦𝗧𝗘𝗠  ─────────────┐\n"
                f"│  🟢  Status    »  **ALIVE & RUNNING** ✅\n"
                f"│  👤  Account   »  `{uname}`\n"
                f"│  ⚡  Ping      »  `{ping} ms`\n"
                f"│  ⏱️  Uptime    »  `{uptime_str}`\n"
                f"│  📦  Commands  »  `{total_cmds}+` registered\n"
                f"│  🔥  Version   »  `Dev Advance V3`\n"
                "└──────────────────────────────────────┘\n\n"

                "┌─────────────  🛡️  𝗠𝗢𝗗𝗘𝗦  ──────────────┐\n"
                f"│  {fw_badge}   {hu_badge}\n"
                f"│  {af_badge}   {gm_badge}\n"
                f"│  🗡️  Active Raids   »  `{raid_count}`\n"
                f"│  💥  Active Sprays  »  `{atk_count}`\n"
                f"│  ☠️  Enemies        »  `{len(ENEMY_IDS)}`\n"
                f"│  🔇  Shadow Muted  »  `{len(stealth_muted)}`\n"
                "└──────────────────────────────────────┘\n\n"

                "╔══════════════════════════════════════╗\n"
                "║       ⚡  𝗖𝗢𝗠𝗠𝗔𝗡𝗗  𝗠𝗘𝗡𝗨  ⚡        ║\n"
                "╚══════════════════════════════════════╝\n\n"

                "🔴 ─── ⚔️  𝗥𝗔𝗜𝗗 / 𝗙𝗜𝗚𝗛𝗧 ───────────── 🔴\n"
                "  `.attack`  `.roast`  `.diss`  `.war`\n"
                "  `.savage`  `.ultra`  `.doom`  `.legend`\n"
                "  `.godwar`  `.troll`  `.combo` `.strike`\n"
                "  ⏹️ Stop: `.stopall` | Info: `.raidstatus`\n\n"

                "🟠 ─── 💥  𝗚𝗢𝗗-𝗟𝗘𝗩𝗘𝗟 𝗔𝗧𝗧𝗔𝗖𝗞𝗦 ──────── 🟠\n"
                "  `.ragegod`    `.apocalypse`  `.pestilence`\n"
                "  `.blackout`   `.timebomb`    `.lockdown`\n"
                "  `.matrix`     `.void`        `.darkarts`\n"
                "  `.voodoo`     `.symbiote`    `.nuke confirm`\n\n"

                "🟡 ─── 💫  𝗦𝗣𝗥𝗔𝗬 / 𝗦𝗣𝗔𝗠 ───────────── 🟡\n"
                "  `.spray`    `.dspray`   `.tspray`\n"
                "  `.multispray` `.countspray` `.stickerbomb`\n"
                "  `.gifbomb`  `.massdm`\n"
                "  ⏹️ Stop: `.stopspray` | Speed: `.delay`\n\n"

                "🟢 ─── 🔁  𝗔𝗨𝗧𝗢-𝗥𝗘𝗣𝗟𝗬 ──────────────── 🟢\n"
                "  `.reply`  `.rr`  `.flag`  `.hrr`\n"
                "  `.replygod`  `.replydev`  `.rspam`\n"
                "  `.symbiote`  `.haunt` / `.unhaunt`\n\n"

                "🔵 ─── 🔇  𝗠𝗨𝗧𝗘 / 𝗕𝗔𝗡 ──────────────── 🔵\n"
                "  `.mute`  `.unmute`  `.gmute`  `.gunmute`\n"
                "  `.smute` `.sunmute` `.smutelist`\n"
                "  `.ban`   `.unban`   `.kick`    `.throw`\n\n"

                "🟣 ─── 👁️  𝗦𝗧𝗘𝗔𝗟𝗧𝗛 / 𝗪𝗔𝗧𝗖𝗛 ──────────── 🟣\n"
                "  `.ghostmode`  `.stalk` / `.unstalk`\n"
                "  `.stalklist`  `.haunt`  `.antidel`\n"
                "  `.watchspam`  `.kalert` / `.unkalert`\n"
                "  `.protect`    `.fullprotect`  `.shield`\n\n"

                "⚪ ─── 🏰  𝗜𝗡𝗗𝗘𝗦𝗧𝗥𝗨𝗖𝗧𝗜𝗕𝗟𝗘 ──────────── ⚪\n"
                "  `.fortress`       `.indestructible`\n"
                "  `.healstatus`     `.autofix on/off`\n"
                "  `.humanize on/off` `.stealthtype on/off`\n"
                "  `.savestate`      `.loadstate`\n"
                "  `.setprefix`      `-own <uid>`\n\n"

                "🔶 ─── ⏱️  𝗦𝗖𝗛𝗘𝗗𝗨𝗟𝗘𝗥 / 𝗖𝗬𝗖𝗟𝗘 ──────── 🔶\n"
                "  `.sched`   `.chain`   `.cluster`\n"
                "  `.cyclename` `.cyclebio` `.autorejoin`\n"
                "  `.timer`   `.countdown`\n\n"

                "🔷 ─── 👑  𝗚𝗥𝗢𝗨𝗣 𝗔𝗗𝗠𝗜𝗡 ─────────────── 🔷\n"
                "  `.promote`  `.demote`  `.pin`  `.unpin`\n"
                "  `.purge`    `.lock`    `.unlock`\n"
                "  `.admins`   `.warn`    `.clearwarn`\n\n"

                "🎨 ─── ✍️  𝗧𝗘𝗫𝗧 𝗦𝗧𝗬𝗟𝗘 / 𝗙𝗨𝗡 ──────────── 🎨\n"
                "  `.bold` `.italic` `.mono` `.fancy` `.big`\n"
                "  `.bubble` `.zalgo` `.leet` `.morse` `.ascii`\n"
                "  `.mock`  `.clap`  `.flip` `.mirror` `.nato`\n\n"

                "🧮 ─── 🛠️  𝗨𝗧𝗜𝗟𝗜𝗧𝗬 𝗧𝗢𝗢𝗟𝗦 ──────────── 🧮\n"
                "  `.calc`  `.bmi`  `.age`  `.weather`\n"
                "  `.tts`   `.qrcode` `.b64` `.md5`\n"
                "  `.encrypt` `.decrypt` `.password`\n\n"

                "📝 ─── 🗒️  𝗡𝗢𝗧𝗘𝗦 ──────────────────────── 📝\n"
                "  `.notesadd`  `.noteslist`  `.notesdelete`\n\n"

                "╔══════════════════════════════════════╗\n"
                "║  💡 .menu1 .menu2 … .menu8 = details ║\n"
                "║  📋 .cmds = poori list                ║\n"
                "║  ❓ .help = guide with examples       ║\n"
                "╚══════════════════════════════════════╝\n\n"

                "▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄\n"
                "   ⚡ 𝗗𝗘𝗩 — 𝗗𝗘𝗙𝗘𝗔𝗧 𝗜𝗠𝗣𝗢𝗦𝗦𝗜𝗕𝗟𝗘 ⚡\n"
                "▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀"
            )
            if event.out:
                await safe_edit(event, txt)
            else:
                await event.reply(txt)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐀𝐥𝐢𝐯𝐞 𝐄𝐫𝐫 → `{str(e)[:40]}`")


    @register_cmd("help")
    async def cmd_help_userbot(event, _):
        try:
            txt = (
                "╔══════════════════════════════╗\n"
                "║  📖  𝗖𝗢𝗠𝗠𝗔𝗡𝗗 𝗚𝗨𝗜𝗗𝗘  📖  ║\n"
                "╚══════════════════════════════╝\n\n"
                "💡 𝐏𝐫𝐞𝐟𝐢𝐱: `.`  (𝐝𝐨𝐭)\n"
                "💡 𝐔𝐬𝐞: 𝐀𝐩𝐧𝐚 𝐦𝐞𝐬𝐬𝐚𝐠𝐞 𝐛𝐡𝐞𝐣𝐨 𝐲𝐚 𝐫𝐞𝐩𝐥𝐲 𝐤𝐚𝐫𝐨\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "⚡ 𝗕𝗔𝗦𝗜𝗖 (𝐤𝐚𝐡𝐢 𝐛𝐡𝐢 𝐛𝐡𝐞𝐣𝐨)\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "`.alive`  — Bot alive hai ya nahi check karo\n"
                "`.ping`   — Speed test (ms mein)\n"
                "`.status` — Uptime aur info dekho\n"
                "`.id`     — Apna / kisi ka Telegram ID lo\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "⚔️ 𝗥𝗔𝗜𝗗 (𝐤𝐢𝐬𝐢 𝐤𝐨 𝐫𝐞𝐩𝐥𝐲 𝐤𝐚𝐫𝐤𝐞)\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "`.attack` — Attack shuru karo\n"
                "`.roast`  — Roast karo\n"
                "`.diss`   — Diss maaro\n"
                "`.war`    — War mode on\n"
                "`.savage` — Savage reply\n"
                "`.ultra`  — Ultra power raid\n"
                "`.doom`   — Doom level attack\n"
                "`.legend` — Legend mode\n\n"
                "📌 𝐒𝐭𝐨𝐩: `.stop` 𝐲𝐚 `.stopattack`\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "💥 𝗦𝗣𝗥𝗔𝗬 / 𝗦𝗣𝗔𝗠\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "`.spray <text>`    — Spray shuru\n"
                "`.stopspray`       — Spray band karo\n"
                "`.spam <n> <text>` — N baar bhejo\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🔁 𝗔𝗨𝗧𝗢-𝗥𝗘𝗣𝗟𝗬 (𝐤𝐢𝐬𝐢 𝐤𝐨 𝐫𝐞𝐩𝐥𝐲 𝐤𝐚𝐫𝐤𝐞)\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "`.reply`    — Auto reply on\n"
                "`.rreply`   — Fun auto reply\n"
                "`.replygod` — Triple power reply\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🛠️ 𝗨𝗧𝗜𝗟𝗜𝗧𝗬\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "`.tts <text>`  — Text to voice\n"
                "`.qr <text>`   — QR code banao\n"
                "`.ytdl <url>`  — YouTube download\n"
                "`.setname <n>` — Naam badlo\n"
                "`.setbio <b>`  — Bio badlo\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "📋 𝐏𝐨𝐨𝐫𝐢 𝐥𝐢𝐬𝐭: `.cmds`\n"
                "🌟  𝗗𝗲𝘃"
            )
            if event.out:
                await safe_edit(event, txt)
            else:
                await event.reply(txt)
        except Exception as e:
            await safe_edit(event, f"❌ Help Err → `{str(e)[:40]}`")


    @register_cmd("cmdlist")
    async def cmd_cmdlist(event, _):
        try:
            txt = (
                "╔══════════════════════════════════╗\n"
                "║    ⚡  𝗗𝗘𝗩 𝗔𝗗𝗩𝗔𝗡𝗖𝗘 𝗩𝟮 — 𝗖𝗠𝗗𝗦  ⚡    ║\n"
                "╚══════════════════════════════════╝\n\n"

                "🔰 ━━━━  𝗕𝗔𝗦𝗜𝗖  ━━━━ 🔰\n"
                "`.alive` `.ping` `.status` `.uptime`\n"
                "`.id` `.info` `.whois` `.chatid`\n\n"

                "⚔️ ━━━━  𝗥𝗔𝗜𝗗 / 𝗙𝗜𝗚𝗛𝗧  ━━━━ ⚔️\n"
                "`.attack` `.roast` `.diss` `.war`\n"
                "`.savage` `.ultra` `.godwar` `.troll`\n"
                "`.shame` `.fire` `.devil` `.karma`\n"
                "`.ghost` `.legend` `.doom` `.combo`\n"
                "🛑 Stop: `.stopall` | Status: `.raidstatus`\n\n"

                "🔁 ━━━━  𝗔𝗨𝗧𝗢-𝗥𝗘𝗣𝗟𝗬  ━━━━ 🔁\n"
                "`.reply` `.rr` `.flag` `.hrr`\n"
                "`.replygod` `.replydev` `.rspam`\n"
                "🛑 Stop: `.sreply` `.srr` `.sflag`\n"
                "        `.shrr` `.sgod` `.sstop`\n\n"

                "💥 ━━━━  𝗦𝗣𝗥𝗔𝗬 / 𝗦𝗣𝗔𝗠  ━━━━ 💥\n"
                "`.spray` `.dspray` `.tspray` `.rspray`\n"
                "`.multispray` `.countspray` `.spraydelay`\n"
                "`.addtext` `.listtexts` `.edittext`\n"
                "`.deltext` `.cleartext`\n\n"

                "🛡️ ━━━━  𝗣𝗥𝗢𝗧𝗘𝗖𝗧𝗜𝗢𝗡  ━━━━ 🛡️\n"
                "`.protect` — Apne aap ko protect karo\n"
                "`.unprotect` — Protection hatao\n"
                "`.protectlist` — Protected list dekho\n"
                "`.antidel` — Deleted messages dekho\n"
                "`.watchspam` — Spam monitor on\n"
                "`.unwatchspam` — Spam monitor off\n"
                "`.watchlist` — Watch list dekho\n"
                "`.lock` `.unlock` — Group lock/unlock\n"
                "`.mute` `.unmute` — User mute karo\n"
                "`.gmute` `.gunmute` — Global mute\n\n"

                "👑 ━━━━  𝗚𝗥𝗢𝗨𝗣 𝗔𝗗𝗠𝗜𝗡  ━━━━ 👑\n"
                "`.ban` `.unban` `.kick` `.promote`\n"
                "`.demote` `.pin` `.unpin` `.purge`\n"
                "`.warn` `.warnlist` `.clearwarn`\n"
                "`.groupinfo` `.membercount` `.invitelink`\n\n"

                "🎭 ━━━━  𝗖𝗟𝗢𝗡𝗘 / 𝗣𝗥𝗢𝗙𝗜𝗟𝗘  ━━━━ 🎭\n"
                "`.copy` — Kisi ka profile clone karo\n"
                "`.normal` — Normal profile restore karo\n"
                "`.setname` `.setbio` `.setpp`\n"
                "`.getpp` `.mention`\n\n"

                "🛠️ ━━━━  𝗨𝗧𝗜𝗟𝗜𝗧𝗬  ━━━━ 🛠️\n"
                "`.tts` `.qr` `.fancy` `.style`\n"
                "`.calc` `.weather` `.ip` `.short`\n"
                "`.music` `.dmusic` `.ytdl`\n"
                "`.encode` `.decode` `.b64` `.b64d`\n"
                "`.md5` `.sha256` `.binary` `.morse`\n"
                "`.setprefix` `.prefix` `-own` `.owners`\n\n"

                "🎮 ━━━━  𝗙𝗨𝗡  ━━━━ 🎮\n"
                "`.joke` `.fact` `.quote` `.riddle`\n"
                "`.truth` `.dare` `.pickup` `.roastme`\n"
                "`.8ball` `.rps` `.choose` `.flip`\n"
                "`.dice` `.react` `.echo`\n\n"

                "📝 ━━━━  𝗧𝗘𝗫𝗧 𝗧𝗢𝗢𝗟𝗦  ━━━━ 📝\n"
                "`.upper` `.lower` `.reverse` `.bold`\n"
                "`.italic` `.mono` `.zalgo` `.leet`\n"
                "`.camel` `.snake` `.shout` `.shadow`\n"
                "`.rot13` `.big` `.small` `.spaceit`\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "⚡ 𝗣𝗼𝘄𝗲𝗿𝗲𝗱 𝗕𝘆 𝗧𝗘𝗖𝗛 𝗭𝗢𝗡𝗘 | 500+ 𝗖𝗺𝗱𝘀"
            )
            await safe_edit(event, txt)
        except Exception as e:
            await safe_edit(event, f"❌ CmdList Err → `{str(e)[:40]}`")


    @register_cmd("protection")
    async def cmd_protection_info(event, _):
        try:
            txt = (
                "╔══════════════════════════════════╗\n"
                "║   🛡️  𝗗𝗘𝗩 𝗣𝗥𝗢𝗧𝗘𝗖𝗧𝗜𝗢𝗡 𝗦𝗬𝗦𝗧𝗘𝗠  🛡️   ║\n"
                "╚══════════════════════════════════╝\n\n"

                "⚔️ ━━━━  𝗙𝗨𝗟𝗟 𝗣𝗥𝗢𝗧𝗘𝗖𝗧𝗜𝗢𝗡 (𝗡𝗘𝗪)  ━━━━ ⚔️\n"
                "`.shield on` — Sabke .commands har jagah delete 👑\n"
                "   ↳ SIRF tum commands chala sakte ho\n"
                "`.fullprotect on` — Koi reply mein .command use kare → delete\n"
                "`.retaliate on` — Attacker auto enemy+muted\n"
                "`.protectionstatus` — Sab protection status ek jagah\n\n"

                "🔰 ━━━━  𝗦𝗘𝗟𝗙 𝗣𝗥𝗢𝗧𝗘𝗖𝗧𝗜𝗢𝗡  ━━━━ 🔰\n"
                "`.protect` — Reply karke khud ko protect karo\n"
                "   ↳ Us insaan ke messages apne aap delete honge\n"
                "`.unprotect` — Protection hatao\n"
                "`.protectlist` — Kaun block hai list dekho\n\n"

                "👁️ ━━━━  𝗔𝗡𝗧𝗜-𝗗𝗘𝗟𝗘𝗧𝗘  ━━━━ 👁️\n"
                "`.antidel` — ON/OFF karo\n"
                "   ↳ Jab koi message delete kare — tum dekh sakte ho\n\n"

                "🔍 ━━━━  𝗦𝗣𝗔𝗠 𝗪𝗔𝗧𝗖𝗛  ━━━━ 🔍\n"
                "`.watchspam` — Reply karke spam monitor on karo\n"
                "`.unwatchspam` — Monitor band karo\n"
                "`.watchlist` — Active monitors dekho\n\n"

                "🔒 ━━━━  𝗚𝗥𝗢𝗨𝗣 𝗟𝗢𝗖𝗞  ━━━━ 🔒\n"
                "`.lock` `.unlock` — Group lock/unlock\n\n"

                "🤫 ━━━━  𝗠𝗨𝗧𝗘 𝗦𝗬𝗦𝗧𝗘𝗠  ━━━━ 🤫\n"
                "`.mute` `.unmute` `.gmute` `.gunmute` `.mutelist`\n\n"

                "⚠️ ━━━━  𝗪𝗔𝗥𝗡 / 𝗕𝗔𝗡  ━━━━ ⚠️\n"
                "`.warn` `.warnlist` `.clearwarn`\n"
                "`.ban` `.unban` `.kick`\n\n"

                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "💡 𝐌𝐚𝐱 𝐏𝐫𝐨𝐭𝐞𝐜𝐭𝐢𝐨𝐧:\n"
                "   `.shield on` + `.retaliate on` + `.antidel`\n"
                "⚡ 𝗗𝗲𝘃"
            )
            await safe_edit(event, txt)
        except Exception as e:
            await safe_edit(event, f"❌ Protection Err → `{str(e)[:40]}`")


    @register_cmd("status")
    async def cmd_status(event, _):
        try:
            now = time.time()
            try: uptime = int(now - START_TIME)
            except: uptime = 0
            if uptime < 0: uptime = 0
            try: admin_count = len(admins)
            except: admin_count = 0
            txt = (
                "✅ 𝐔sᴇʀʙᴏᴛ 𝐒ᴛᴀᴛᴜs 𝐕𝟐\n"
                "━━━━━━━━━━━━━━━\n"
                f"⏱️ 𝐔ᴘᴛɪᴍᴇ → `{uptime}s`\n"
                f"👑 𝐀ᴅᴍɪɴs → `{admin_count}`\n"
                f"⚔️ 𝐑𝐚𝐢𝐝 𝐒𝐞𝐭𝐬 → `16 types`\n"
                f"📦 𝐂𝐨𝐦𝐦𝐚𝐧𝐝𝐬 → `500+`\n"
                f"⚙️ 𝐌ᴏᴅᴇ → `Operational`"
            )
            if event.out: await safe_edit(event, txt)
            else: await event.reply(txt)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒ᴛᴀᴛᴜs 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("flip")
    async def cmd_flip(event, _):
        try:
            result = random.choice(["🪙 𝐇ᴇᴀᴅs", "🪙 𝐓ᴀɪʟs"])
            text = f"🎲 𝐂ᴏɪɴ 𝐅ʟɪᴘ\n━━━━━━━━━━━━━━━\n👉 𝐑ᴇsᴜʟᴛ → {result}"
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐅ʟɪᴘ 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("dice")
    async def cmd_dice(event, _):
        try:
            num = random.randint(1, 6)
            faces = {1:"⚀",2:"⚁",3:"⚂",4:"⚃",5:"⚄",6:"⚅"}
            text = f"🎲 𝐃ɪᴄᴇ 𝐑ᴏʟʟ\n━━━━━━━━━━━━━━━\n👉 {faces.get(num, str(num))} → `{num}`"
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐃ɪᴄᴇ 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("mute", needs_reply=True)
    async def cmd_mute(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ 𝐍ᴏ 𝐓ᴀʀɢᴇᴛ\n👉 `.mute` (reply / @username / id)")
            await safe_edit(event, "⚡ 𝐏ʀᴏᴄᴇssɪɴɢ 𝐌ᴜᴛᴇ...\n━━━━━━━━━━━━━━━")
            added, already = [], []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                if uid in muted_users: already.append(str(uid))
                else: muted_users.add(uid); added.append(str(uid))
            parts = []
            if added: parts.append(f"🔇 𝐌ᴜᴛᴇᴅ → `{', '.join(added)}`")
            if already: parts.append(f"⚠️ 𝐀ʟʀᴇᴀᴅʏ → `{', '.join(already)}`")
            if not parts: parts.append("❌ 𝐍ᴏ 𝐂ʜᴀɴɢᴇ")
            msg = "\n".join(parts)
            if event.out: await safe_edit(event, msg)
            else: await event.reply(msg)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐌ᴜᴛᴇ 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("unmute", needs_reply=True)
    async def cmd_unmute(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ 𝐍ᴏ 𝐓ᴀʀɢᴇᴛ\n👉 `.unmute` (reply / @username / id)")
            await safe_edit(event, "⚡ 𝐏ʀᴏᴄᴇssɪɴɢ 𝐔ɴᴍᴜᴛᴇ...\n━━━━━━━━━━━━━━━")
            removed, not_muted = [], []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                if uid in muted_users: muted_users.remove(uid); removed.append(str(uid))
                else: not_muted.append(str(uid))
            parts = []
            if removed: parts.append(f"🗣️ 𝐔ɴᴍᴜᴛᴇ → `{', '.join(removed)}`")
            if not_muted: parts.append(f"⚠️ 𝐍ᴏᴛ 𝐌ᴜᴛᴇᴅ → `{', '.join(not_muted)}`")
            if not parts: parts.append("❌ 𝐍ᴏ 𝐂ʜᴀɴɢᴇ")
            msg = "\n".join(parts)
            if event.out: await safe_edit(event, msg)
            else: await event.reply(msg)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐔ɴᴍᴜᴛᴇ 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("gmute", needs_reply=True)
    async def cmd_gmute(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ 𝐍ᴏ 𝐓ᴀʀɢᴇᴛ")
            await safe_edit(event, "⚡ 𝐏ʀᴏᴄᴇssɪɴɢ 𝐆ᴍᴜᴛᴇ...\n━━━━━━━━━━━━━━━")
            added, already = [], []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                if uid in global_muted: already.append(str(uid))
                else: global_muted.add(uid); added.append(str(uid))
            parts = []
            if added: parts.append(f"🔕 𝐆ᴍᴜᴛᴇ → `{', '.join(added)}`")
            if already: parts.append(f"⚠️ 𝐀ʟʀᴇᴀᴅʏ → `{', '.join(already)}`")
            if not parts: parts.append("❌ 𝐍ᴏ 𝐂ʜᴀɴɢᴇ")
            msg = "\n".join(parts)
            if event.out: await safe_edit(event, msg)
            else: await event.reply(msg)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐆ᴍᴜᴛᴇ 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("gunmute", needs_reply=True)
    async def cmd_gunmute(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ 𝐍ᴏ 𝐓ᴀʀɢᴇᴛ")
            await safe_edit(event, "⚡ 𝐏ʀᴏᴄᴇssɪɴɢ 𝐆ᴜɴᴍᴜᴛᴇ...\n━━━━━━━━━━━━━━━")
            removed, not_muted = [], []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                if uid in global_muted: global_muted.remove(uid); removed.append(str(uid))
                else: not_muted.append(str(uid))
            parts = []
            if removed: parts.append(f"🔊 𝐆ᴜɴᴍᴜᴛᴇ → `{', '.join(removed)}`")
            if not_muted: parts.append(f"⚠️ 𝐍ᴏᴛ 𝐆ᴍᴜᴛᴇᴅ → `{', '.join(not_muted)}`")
            if not parts: parts.append("❌ 𝐍ᴏ 𝐂ʜᴀɴɢᴇ")
            msg = "\n".join(parts)
            if event.out: await safe_edit(event, msg)
            else: await event.reply(msg)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐆𝐔𝐍𝐌𝐔𝐓𝐄 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("mutelist")
    async def cmd_mutelist(event, _):
        try:
            local_list = "\n".join(f"• `{x}`" for x in sorted(muted_users)) if muted_users else "None"
            global_list = "\n".join(f"• `{x}`" for x in sorted(global_muted)) if global_muted else "None"
            text = (
                "🔇 𝐌𝐔𝐓𝐄 𝐋𝐈𝐒𝐓\n"
                "━━━━━━━━━━━━━━━\n"
                f"🔇 𝐋𝐨𝐜𝐚𝐥:\n{local_list}\n\n"
                f"🔕 𝐆𝐥𝐨𝐛𝐚𝐥:\n{global_list}"
            )
            await safe_edit(event, text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐌𝐔𝐓𝐄𝐋𝐈𝐒𝐓 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("purge")
    async def cmd_purge(event, arg):
        try:
            try: count = int(arg) if arg else 50
            except: count = 50
            if count < 1: count = 1
            if count > 200: count = 200
            await safe_edit(event, "⚡ 𝐏ᴜʀɢɪɴɢ 𝐌ᴇssᴀɢᴇs...\n━━━━━━━━━━━━━━━")
            msgs = []
            async for m in bot.iter_messages(event.chat_id, limit=count + 1):
                msgs.append(m.id)
            if not msgs:
                return await safe_edit(event, "⚠️ 𝐍ᴏ 𝐌ᴇssᴀɢᴇs 𝐅ᴏᴜɴᴅ")
            try: await bot.delete_messages(event.chat_id, msgs)
            except FloodWaitError as fw:
                await asyncio.sleep(fw.seconds)
                await bot.delete_messages(event.chat_id, msgs)
            except RPCError: pass
            text = f"🧹 𝐏ᴜʀɢᴇ 𝐂ᴏᴍᴘʟᴇᴛᴇ\n━━━━━━━━━━━━━━━\n🗑️ 𝐃ᴇʟᴇᴛᴇᴅ → `{max(len(msgs)-1,0)}`"
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐏ᴜʀɢᴇ 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("throw", needs_reply=True, group_only=True)
    async def cmd_throw(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ 𝐍ᴏ 𝐓ᴀʀɢᴇᴛ")
            try:
                perms = await bot.get_permissions(event.chat_id, 'me')
                if not perms.is_admin:
                    return await safe_edit(event, "❌ 𝐍ᴏ 𝐀ᴅᴍɪɴ 𝐑ɪɢʜᴛs")
            except:
                return await safe_edit(event, "❌ 𝐏ᴇʀᴍɪssɪᴏɴ 𝐂ʜᴇᴄᴋ 𝐅ᴀɪʟ")
            await safe_edit(event, "⚡ 𝐊ɪᴄᴋɪɴɢ 𝐓ᴀʀɢᴇᴛs...\n━━━━━━━━━━━━━━━")
            kicked, failed, skipped = [], [], []
            me = await bot.get_me()
            for uid in targets:
                try: uid = int(uid)
                except: continue
                if uid == me.id: skipped.append(str(uid)); continue
                try: await bot.kick_participant(event.chat_id, uid); kicked.append(str(uid))
                except: failed.append(str(uid))
            parts = []
            if kicked: parts.append(f"👞 𝐊ɪᴄᴋᴇᴅ → `{', '.join(kicked)}`")
            if failed: parts.append(f"⚠️ 𝐅ᴀɪʟᴇᴅ → `{', '.join(failed)}`")
            if skipped: parts.append(f"👑 𝐒ᴇʟғ 𝐒ᴋɪᴘ → `{', '.join(skipped)}`")
            if not parts: parts.append("❌ 𝐍ᴏ 𝐀ᴄᴛɪᴏɴ")
            msg = "\n".join(parts)
            if event.out: await safe_edit(event, msg)
            else: await event.reply(msg)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐓ʜʀᴏᴡ 𝐄ʀʀ → `{str(e)[:40]}`")


    # ─── LOCK / UNLOCK ───
    @register_cmd("lock", group_only=True)
    async def cmd_lock(event, _):
        try:
            group_locks.add(event.chat_id)
            await safe_edit(event, "🔒 𝐆ʀᴏᴜᴘ 𝐋ᴏᴄᴋᴇᴅ — 𝐎ɴʟʏ 𝐀ᴅᴍɪɴs 𝐂ᴀɴ 𝐌ᴇssᴀɢᴇ")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐋ᴏᴄᴋ 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("unlock", group_only=True)
    async def cmd_unlock(event, _):
        try:
            group_locks.discard(event.chat_id)
            await safe_edit(event, "🔓 𝐆ʀᴏᴜᴘ 𝐔ɴʟᴏᴄᴋᴇᴅ — 𝐄𝐯𝐞𝐫𝐲𝐨𝐧𝐞 𝐂𝐚𝐧 𝐌ᴇssᴀɢᴇ")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐔ɴʟᴏᴄᴋ 𝐄ʀʀ → `{str(e)[:40]}`")


    # ─── ADDBOTS ───
    @register_cmd("addbots")
    async def cmd_addbots(event, arg):
        try:
            try: count = max(1, min(int(arg), len(ADD_BOTS_LIST))) if arg else len(ADD_BOTS_LIST)
            except: count = len(ADD_BOTS_LIST)
            await safe_edit(event, f"⚡ 𝐀ᴅᴅɪɴɢ {count} 𝐁ᴏᴛs...\n━━━━━━━━━━━━━━━")
            added, failed = [], []
            for b in ADD_BOTS_LIST[:count]:
                try:
                    await bot(functions.messages.AddChatUserRequest(chat_id=event.chat_id, user_id=b, fwd_limit=10))
                    added.append(b)
                except:
                    try:
                        await bot(functions.channels.InviteToChannelRequest(channel=event.chat_id, users=[b]))
                        added.append(b)
                    except: failed.append(b)
                await asyncio.sleep(1)
            parts = []
            if added: parts.append(f"✅ 𝐀ᴅᴅᴇᴅ → `{len(added)}`")
            if failed: parts.append(f"⚠️ 𝐅ᴀɪʟᴇᴅ → `{len(failed)}`")
            await safe_edit(event, "\n".join(parts) or "❌ 𝐍𝐨 𝐑𝐞𝐬𝐮𝐥𝐭")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐀𝐃𝐃𝐁𝐎𝐓𝐒 𝐄ʀʀ → `{str(e)[:40]}`")


    # ─── ORIGINAL RAID COMMANDS ───
    @register_cmd("reply", needs_reply=True)
    async def cmd_reply(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event, "❌ 𝐍ᴏ 𝐓ᴀʀɢᴇᴛ")
            for uid in targets: reply_users.add(uid)
            await safe_edit(event, f"⚔️ 𝐑ᴇᴘʟʏ 𝐑𝐚𝐢𝐝 𝐎𝐧 → `{len(targets)}` ᴛᴀʀɢᴇᴛs")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐑𝐞𝐩𝐥𝐲 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("sreply")
    async def cmd_sreply(event, arg):
        try:
            targets = await get_targets(event, arg)
            if targets:
                stopped = [str(uid) for uid in targets if uid in reply_users]
                for uid in targets: reply_users.discard(uid)
                await safe_edit(event, f"🛑 𝐑ᴇᴘʟʏ 𝐎ғғ → `{', '.join(stopped)}`" if stopped else "⚠️ 𝐍ᴏᴛ 𝐀ᴄᴛɪᴠᴇ")
            else:
                reply_users.clear()
                await safe_edit(event, "🛑 𝐑ᴇᴘʟʏ 𝐎ғғ — 𝐀ʟʟ 𝐔sᴇʀs")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐑𝐄𝐏𝐋𝐘 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("rr", needs_reply=True)
    async def cmd_rr(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets: return await safe_edit(event, "❌ 𝐍ᴏ 𝐓ᴀʀɢᴇᴛ")
            for uid in targets: rr_users.add(uid)
            await safe_edit(event, f"🤣 𝐑𝐑 𝐑𝐚𝐢𝐝 𝐎𝐧 → `{len(targets)}` ᴛᴀʀɢᴇᴛs")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐑𝐑 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("srr")
    async def cmd_srr(event, arg):
        try:
            targets = await get_targets(event, arg)
            if targets:
                for uid in targets: rr_users.discard(uid)
                await safe_edit(event, "🛑 𝐑𝐑 𝐎ғғ")
            else:
                rr_users.clear()
                await safe_edit(event, "🛑 𝐑𝐑 𝐎ғғ — 𝐀ʟʟ 𝐔sᴇʀs")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐑𝐑 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("flag", needs_reply=True)
    async def cmd_flag(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets: return await safe_edit(event, "❌ 𝐍ᴏ 𝐓ᴀʀɢᴇᴛ")
            for uid in targets: flag_users.add(uid)
            await safe_edit(event, f"🚩 𝐅ʟᴀɢ 𝐑𝐚𝐢𝐝 𝐎𝐧 → `{len(targets)}` ᴛᴀʀɢᴇᴛs")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐅ʟᴀɢ 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("sflag")
    async def cmd_sflag(event, arg):
        try:
            targets = await get_targets(event, arg)
            if targets:
                for uid in targets: flag_users.discard(uid)
                await safe_edit(event, "🛑 𝐅ʟᴀɢ 𝐎ғғ")
            else:
                flag_users.clear()
                await safe_edit(event, "🛑 𝐅ʟᴀɢ 𝐎ғғ — 𝐀ʟʟ")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐅𝐋𝐀𝐆 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("hrr", needs_reply=True)
    async def cmd_hrr(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets: return await safe_edit(event, "❌ 𝐍ᴏ 𝐓ᴀʀɢᴇᴛ")
            for uid in targets: hrr_users.add(uid)
            await safe_edit(event, f"💗 𝐇𝐞𝐚𝐫𝐭 𝐑𝐚𝐢𝐝 𝐎𝐧 → `{len(targets)}` ᴛᴀʀɢᴇᴛs")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐇𝐑𝐑 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("shrr")
    async def cmd_shrr(event, arg):
        try:
            targets = await get_targets(event, arg)
            if targets:
                for uid in targets: hrr_users.discard(uid)
                await safe_edit(event, "🛑 𝐇𝐞𝐚𝐫𝐭 𝐎ғғ")
            else:
                hrr_users.clear()
                await safe_edit(event, "🛑 𝐇𝐑𝐑 𝐎ғғ — 𝐀ʟʟ")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐇𝐑𝐑 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("replygod", needs_reply=True)
    async def cmd_replygod(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets: return await safe_edit(event, "❌ 𝐍ᴏ 𝐓ᴀʀɢᴇᴛ")
            for uid in targets: replygod_users.add(uid)
            await safe_edit(event, f"😈 𝐆𝐨𝐝 𝐑𝐚𝐢𝐝 𝐎𝐧 → `{len(targets)}` ᴛᴀʀɢᴇᴛs")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐑𝐄𝐏𝐋𝐘𝐆𝐎𝐃 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("sgod")
    async def cmd_sgod(event, arg):
        try:
            targets = await get_targets(event, arg)
            if targets:
                for uid in targets: replygod_users.discard(uid)
                await safe_edit(event, "🛑 𝐆𝐨𝐝 𝐎ғғ")
            else:
                replygod_users.clear()
                await safe_edit(event, "🛑 𝐆𝐨𝐝 𝐎ғғ — 𝐀ʟʟ")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐆𝐎𝐃 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("replydev", needs_reply=True)
    async def cmd_replydev(event, arg):
        try:
            targets = await get_targets(event, "")
            parts = arg.strip().rsplit(None, 1) if arg else []
            if len(parts) < 2:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.replydev <text> <count>`")
            text_part = parts[0].strip()
            try: count = int(parts[1].strip())
            except: return await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐜𝐨𝐮𝐧𝐭")
            count = max(1, min(count, 500))
            if not targets: return await safe_edit(event, "❌ 𝐍𝐨 𝐭𝐚𝐫𝐠𝐞𝐭")
            for uid in targets:
                replydev_users[uid] = {"text": text_part, "count": count}
            await safe_edit(event, f"🎯 𝐋𝐢𝐦𝐢𝐭 𝐑𝐚𝐢𝐝 𝐎𝐧 → `{count}` 𝐫𝐞𝐩𝐥𝐢𝐞𝐬")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐑𝐘 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("sstop")
    async def cmd_sstop(event, arg):
        try:
            targets = await get_targets(event, arg)
            if targets:
                for uid in targets: replydev_users.pop(uid, None)
                await safe_edit(event, "🛑 𝐋𝐢𝐦𝐢𝐭 𝐑𝐚𝐢𝐝 𝐎ғғ")
            else:
                replydev_users.clear()
                await safe_edit(event, "🛑 𝐀𝐥𝐥 𝐋𝐢𝐦𝐢𝐭 𝐑𝐚𝐢𝐝𝐬 𝐒𝐭𝐨𝐩𝐩𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐒𝐓𝐎𝐏 𝐄ʀʀ → `{str(e)[:40]}`")


    # ─── MEGA COMBO ──────────────────────────────────────────────────────────────
    @register_cmd("combo", needs_reply=True)
    async def cmd_combo(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event,
                    "⚡ **COMBO**\n━━━━━━━━━━━━━━━\n"
                    "Usage: reply karke `.combo` bhejo\n"
                    "Optional: `.combo <spray_text>`\n\n"
                    "Kya karta hai:\n"
                    "🗡️ Auto reply ON\n"
                    "🤣 Random reply ON\n"
                    "💗 Heart reply ON\n"
                    "😈 God reply ON\n"
                    "🚩 Flag raid ON\n"
                    "🌊 Spray shuru (text optional)\n\n"
                    "Sab band karne ke liye → `.stopcombo`"
                )

            spray_text = arg.strip() if arg.strip() else "😂💀🔥"

            # Activate all raid sets on targets
            for uid in targets:
                reply_users.add(uid)
                rr_users.add(uid)
                hrr_users.add(uid)
                replygod_users.add(uid)
                flag_users.add(uid)

            # Also start spray in background
            async def _spray_loop():
                for _ in range(500):
                    try:
                        await event.respond(spray_text)
                        await asyncio.sleep(SPRAY_DELAY)
                    except FloodWaitError as fw:
                        await asyncio.sleep(fw.seconds)
                    except asyncio.CancelledError:
                        break
                    except:
                        break

            task = asyncio.ensure_future(_spray_loop())
            spray_tasks[event.chat_id] = task

            uid_list = ", ".join(f"`{u}`" for u in targets)
            await safe_edit(event,
                "╔══════════════════════════════╗\n"
                "║  💀  𝗠𝗘𝗚𝗔 𝗖𝗢𝗠𝗕𝗢 𝗔𝗖𝗧𝗜𝗩𝗔𝗧𝗘𝗗  💀  ║\n"
                "╚══════════════════════════════╝\n\n"
                f"🎯 𝗧𝗮𝗿𝗴𝗲𝘁𝘀 → {uid_list}\n\n"
                "🗡️ Auto Reply     → ✅ ON\n"
                "🤣 Random Reply   → ✅ ON\n"
                "💗 Heart Reply    → ✅ ON\n"
                "😈 God Reply      → ✅ ON\n"
                "🚩 Flag Raid      → ✅ ON\n"
                f"🌊 Spray          → ✅ ON (`{spray_text}`)\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🛑 Band karne ke liye → `.stopcombo`\n"
                "🌟 𝗗𝗘𝗩 𝗔𝗗𝗩𝗔𝗡𝗖𝗘 — MAX POWER 💀"
            )
        except Exception as e:
            await safe_edit(event, f"❌ Combo Err → `{str(e)[:40]}`")


    @register_cmd("stopcombo")
    async def cmd_stopcombo(event, arg):
        try:
            targets = await get_targets(event, arg)

            # Stop all raid sets for targets (or all if no target)
            if targets:
                for uid in targets:
                    reply_users.discard(uid)
                    rr_users.discard(uid)
                    hrr_users.discard(uid)
                    replygod_users.discard(uid)
                    flag_users.discard(uid)
                    replydev_users.pop(uid, None)
            else:
                reply_users.clear()
                rr_users.clear()
                hrr_users.clear()
                replygod_users.clear()
                flag_users.clear()
                replydev_users.clear()

            # Stop spray
            task = spray_tasks.pop(event.chat_id, None)
            if task:
                task.cancel()

            await safe_edit(event,
                "🛑 **COMBO STOPPED**\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "✅ Auto Reply    → OFF\n"
                "✅ Random Reply  → OFF\n"
                "✅ Heart Reply   → OFF\n"
                "✅ God Reply     → OFF\n"
                "✅ Flag Raid     → OFF\n"
                "✅ Spray         → OFF\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "Sab kuch band ho gaya ✌️"
            )
        except Exception as e:
            await safe_edit(event, f"❌ StopCombo Err → `{str(e)[:40]}`")


    # ══════════════════════════════════════════════════════════════════════════
    #   .allraid  — EK COMMAND, SABHI REPLY RAIDS EKTARAF
    #   Use: reply karo  → .allraid
    #        mention se  → .allraid @username
    #        dono        → .allraid @user1 @user2
    #   Stop: .stopallraid   (reply / mention / sab)
    # ══════════════════════════════════════════════════════════════════════════

    @register_cmd("allraid")
    async def cmd_allraid(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets:
                return await safe_edit(event,
                    "⚡ **ALLRAID — MASTER COMMAND**\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "**Use karne ke 2 tarike:**\n"
                    "  1️⃣ Kisi ke msg pe reply karo → `.allraid`\n"
                    "  2️⃣ Mention se → `.allraid @username`\n\n"
                    "**Kya activate hoga:**\n"
                    "  🗡️ Auto Reply Raid\n"
                    "  🤣 Random Reply (RR)\n"
                    "  💗 Heart Reply (HRR)\n"
                    "  😈 God Reply\n"
                    "  🚩 Flag Raid\n"
                    "  💥 Reply+Spam Blast\n\n"
                    "**Band karne ke liye:**\n"
                    "  `.stopallraid` — sab band\n"
                    "  `.stopallraid @user` — ek band"
                )

            # ── Activate every reply raid mode on all targets ──
            for uid in targets:
                reply_users.add(uid)
                rr_users.add(uid)
                hrr_users.add(uid)
                replygod_users.add(uid)
                flag_users.add(uid)
                rspam_users[uid] = {"text": "💀🔥😂", "count": 3}
                roast_users.add(uid)
                diss_users.add(uid)
                war_users.add(uid)
                savage_users.add(uid)
                ultra_users.add(uid)
                godwar_users.add(uid)

            # ── Try to get names for display ──
            name_lines = []
            for uid in targets:
                try:
                    ent  = await bot.get_entity(uid)
                    name = getattr(ent, "first_name", None) or str(uid)
                except Exception:
                    name = str(uid)
                name_lines.append(f"  ☠️ **{name}** (`{uid}`)")

            targets_str = "\n".join(name_lines)

            await safe_edit(event,
                "╔══════════════════════════════════╗\n"
                "║  ☠️  𝗔𝗟𝗟𝗥𝗔𝗜𝗗  𝗠𝗔𝗦𝗧𝗘𝗥  𝗔𝗖𝗧𝗜𝗩𝗘  ☠️  ║\n"
                "╚══════════════════════════════════╝\n\n"
                f"🎯 **Targets:**\n{targets_str}\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🗡️ Auto Reply         → ✅ ON\n"
                "🤣 Random Reply (RR)  → ✅ ON\n"
                "💗 Heart Reply (HRR)  → ✅ ON\n"
                "😈 God Reply          → ✅ ON\n"
                "🚩 Flag Raid          → ✅ ON\n"
                "💥 Reply+Spam Blast   → ✅ ON\n"
                "🔥 Roast Raid         → ✅ ON\n"
                "💀 Diss Raid          → ✅ ON\n"
                "⚔️ War Raid           → ✅ ON\n"
                "🗡️ Savage Raid        → ✅ ON\n"
                "⚡ Ultra Raid         → ✅ ON\n"
                "👑 GodWar Raid        → ✅ ON\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"☠️ **{len(targets)}** target(s) pe FULL MEGA RAID shuru!\n"
                "🛑 Band: `.stopallraid`  |  🌟 𝗗𝗲𝘃 💀"
            )
        except Exception as e:
            await safe_edit(event, f"❌ AllRaid Err → `{str(e)[:60]}`")


    @register_cmd("stopallraid")
    async def cmd_stopallraid(event, arg):
        try:
            targets = await get_targets(event, arg)

            if targets:
                # Stop only specified targets
                for uid in targets:
                    reply_users.discard(uid)
                    rr_users.discard(uid)
                    hrr_users.discard(uid)
                    replygod_users.discard(uid)
                    flag_users.discard(uid)
                    rspam_users.pop(uid, None)
                    replydev_users.pop(uid, None)
                    roast_users.discard(uid)
                    diss_users.discard(uid)
                    war_users.discard(uid)
                    savage_users.discard(uid)
                    ultra_users.discard(uid)
                    godwar_users.discard(uid)

                name_lines = []
                for uid in targets:
                    try:
                        ent  = await bot.get_entity(uid)
                        name = getattr(ent, "first_name", None) or str(uid)
                    except Exception:
                        name = str(uid)
                    name_lines.append(f"  ✅ **{name}** (`{uid}`)")

                await safe_edit(event,
                    "🛑 **ALLRAID STOPPED**\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    + "\n".join(name_lines) + "\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "Sab raids band ho gayi ✅"
                )
            else:
                # Stop ALL
                c = (len(reply_users) + len(rr_users) + len(hrr_users)
                     + len(replygod_users) + len(flag_users) + len(rspam_users)
                     + len(roast_users) + len(diss_users) + len(war_users)
                     + len(savage_users) + len(ultra_users) + len(godwar_users))
                reply_users.clear()
                rr_users.clear()
                hrr_users.clear()
                replygod_users.clear()
                flag_users.clear()
                rspam_users.clear()
                replydev_users.clear()
                roast_users.clear()
                diss_users.clear()
                war_users.clear()
                savage_users.clear()
                ultra_users.clear()
                godwar_users.clear()

                await safe_edit(event,
                    "🛑 **SAB ALLRAIDS STOPPED**\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "🗡️ Auto Reply         → ❌ OFF\n"
                    "🤣 Random Reply (RR)  → ❌ OFF\n"
                    "💗 Heart Reply (HRR)  → ❌ OFF\n"
                    "😈 God Reply          → ❌ OFF\n"
                    "🚩 Flag Raid          → ❌ OFF\n"
                    "💥 Reply+Spam Blast   → ❌ OFF\n"
                    "🔥 Roast Raid         → ❌ OFF\n"
                    "💀 Diss Raid          → ❌ OFF\n"
                    "⚔️ War Raid           → ❌ OFF\n"
                    "🗡️ Savage Raid        → ❌ OFF\n"
                    "⚡ Ultra Raid         → ❌ OFF\n"
                    "👑 GodWar Raid        → ❌ OFF\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"Total {c} active raid(s) band ho gayi ✅"
                )
        except Exception as e:
            await safe_edit(event, f"❌ StopAllRaid Err → `{str(e)[:60]}`")


    # ─── REPLY + SPAM COMBO ─────────────────────────────────────────────────────
    @register_cmd("rspam", needs_reply=True)
    async def cmd_rspam(event, arg):
        try:
            targets = await get_targets(event, "")
            if not targets:
                return await safe_edit(event, "❌ 𝐊𝐢𝐬𝐢 𝐤𝐨 𝐫𝐞𝐩𝐥𝐲 𝐤𝐚𝐫𝐤𝐞 𝐛𝐡𝐞𝐣𝐨")
            parts = arg.strip().split(None, 1) if arg else []
            if len(parts) < 2:
                return await safe_edit(event,
                    "❌ 𝐔𝐬𝐞 → `.rspam <count> <text>`\n"
                    "📌 𝐄𝐱𝐚𝐦𝐩𝐥𝐞 → `.rspam 5 Randi 😂`\n"
                    "🛑 𝐒𝐭𝐨𝐩 → `.stoprspam`"
                )
            try: count = max(1, min(int(parts[0].strip()), 50))
            except: return await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐜𝐨𝐮𝐧𝐭 — 𝐧𝐮𝐦𝐛𝐞𝐫 𝐝𝐚𝐥𝐨")
            text = parts[1].strip()
            for uid in targets:
                rspam_users[uid] = {"text": text, "count": count}
            names = ", ".join(f"`{u}`" for u in targets)
            await safe_edit(event,
                f"💥 **Reply+Spam MODE ON**\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"🎯 𝐓𝐚𝐫𝐠𝐞𝐭  → {names}\n"
                f"🔁 𝐑𝐞𝐩𝐥𝐢𝐞𝐬 → `{count}x` per message\n"
                f"📝 𝐓𝐞𝐱𝐭   → `{text[:40]}`\n"
                f"━━━━━━━━━━━━━━━━━━━━\n"
                f"🛑 𝐒𝐭𝐨𝐩 → `.stoprspam`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ 𝐑𝐒𝐩𝐚𝐦 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("stoprspam")
    async def cmd_stoprspam(event, arg):
        try:
            targets = await get_targets(event, arg)
            if targets:
                stopped = []
                for uid in targets:
                    if uid in rspam_users:
                        rspam_users.pop(uid)
                        stopped.append(uid)
                if stopped:
                    await safe_edit(event, f"🛑 𝐑𝐞𝐩𝐥𝐲+𝐒𝐩𝐚𝐦 𝐎ғғ → {len(stopped)} user(s)")
                else:
                    await safe_edit(event, "⚠️ 𝐔𝐬𝐞𝐫 𝐦𝐞𝐢𝐧 𝐑𝐒𝐩𝐚𝐦 𝐧𝐚𝐡𝐢 𝐭𝐡𝐚")
            else:
                count = len(rspam_users)
                rspam_users.clear()
                await safe_edit(event, f"🛑 𝐀𝐥𝐥 𝐑𝐞𝐩𝐥𝐲+𝐒𝐩𝐚𝐦 𝐒𝐭𝐨𝐩𝐩𝐞𝐝 ({count} users)")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐭𝐨𝐩𝐑𝐒𝐩𝐚𝐦 𝐄ʀʀ → `{str(e)[:40]}`")


    # ─── SPRAY ENGINE ───
    @register_cmd("spray")
    async def cmd_spray(event, arg):
        try:
            chat = event.chat_id
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.spray <text>`")
            if chat in spray_tasks:
                spray_tasks[chat].cancel()
                del spray_tasks[chat]
            async def do_spray():
                while True:
                    try:
                        await bot.send_message(chat, arg)
                        await asyncio.sleep(SPRAY_DELAY)
                    except FloodWaitError as fw:
                        await asyncio.sleep(fw.seconds)
                    except asyncio.CancelledError: break
                    except: break
            spray_tasks[chat] = asyncio.create_task(do_spray())
            await safe_edit(event, f"💣 𝐒𝐩𝐫𝐚𝐲 𝐒𝐭𝐚𝐫𝐭𝐞𝐝\n📝 `{arg[:50]}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐩𝐫𝐚𝐲 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("dspray")
    async def cmd_dspray(event, _):
        try:
            chat = event.chat_id
            if chat in spray_tasks:
                spray_tasks[chat].cancel()
                del spray_tasks[chat]
                await safe_edit(event, "🛑 𝐒𝐩𝐫𝐚𝐲 𝐒𝐭𝐨𝐩𝐩𝐞𝐝")
            else:
                await safe_edit(event, "⚠️ 𝐍𝐨 𝐀𝐜𝐭𝐢𝐯𝐞 𝐒𝐩𝐫𝐚𝐲")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐃𝐒𝐩𝐫𝐚𝐲 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("spraydelay")
    async def cmd_spraydelay(event, arg):
        global SPRAY_DELAY
        try:
            if not arg:
                return await safe_edit(event, f"⚡ 𝐂𝐮𝐫𝐫𝐞𝐧𝐭 𝐃𝐞𝐥𝐚𝐲 → `{SPRAY_DELAY}s`")
            SPRAY_DELAY = max(0.05, float(arg))
            await safe_edit(event, f"⚡ 𝐃𝐞𝐥𝐚𝐲 → `{SPRAY_DELAY}s`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐃𝐞𝐥𝐚𝐲 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("tspray")
    async def cmd_tspray(event, arg):
        try:
            chat = event.chat_id
            if not arg or not arg.strip().isdigit():
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.tspray <slot_number>`")
            idx = int(arg.strip()) - 1
            if not spam_texts or idx < 0 or idx >= len(spam_texts):
                return await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐬𝐥𝐨𝐭")
            text = spam_texts[idx]
            if chat in spray_tasks: spray_tasks[chat].cancel(); del spray_tasks[chat]
            async def do_tspray():
                while True:
                    try:
                        await bot.send_message(chat, text)
                        await asyncio.sleep(SPRAY_DELAY)
                    except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                    except asyncio.CancelledError: break
                    except: break
            spray_tasks[chat] = asyncio.create_task(do_tspray())
            await safe_edit(event, f"💣 𝐓𝐬𝐩𝐫𝐚𝐲 𝐒𝐥𝐨𝐭 `{idx+1}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐓𝐒𝐩𝐫𝐚𝐲 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("rspray")
    async def cmd_rspray(event, _):
        try:
            chat = event.chat_id
            if not spam_texts:
                return await safe_edit(event, "❌ 𝐍𝐨 𝐬𝐚𝐯𝐞𝐝 𝐭𝐞𝐱𝐭𝐬")
            if chat in spray_tasks: spray_tasks[chat].cancel(); del spray_tasks[chat]
            async def do_rspray():
                while True:
                    try:
                        await bot.send_message(chat, random.choice(spam_texts))
                        await asyncio.sleep(SPRAY_DELAY)
                    except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                    except asyncio.CancelledError: break
                    except: break
            spray_tasks[chat] = asyncio.create_task(do_rspray())
            await safe_edit(event, "💣 𝐑𝐚𝐧𝐝𝐨𝐦 𝐒𝐩𝐫𝐚𝐲 𝐒𝐭𝐚𝐫𝐭𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐑𝐒𝐩𝐫𝐚𝐲 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("multispray")
    async def cmd_multispray(event, _):
        try:
            chat = event.chat_id
            if not spam_texts:
                return await safe_edit(event, "❌ 𝐍𝐨 𝐬𝐚𝐯𝐞𝐝 𝐭𝐞𝐱𝐭𝐬")
            if chat in spray_tasks: spray_tasks[chat].cancel(); del spray_tasks[chat]
            idx = [0]
            async def do_multi():
                while True:
                    try:
                        await bot.send_message(chat, spam_texts[idx[0] % len(spam_texts)])
                        idx[0] += 1
                        await asyncio.sleep(SPRAY_DELAY)
                    except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                    except asyncio.CancelledError: break
                    except: break
            spray_tasks[chat] = asyncio.create_task(do_multi())
            await safe_edit(event, "💣 𝐌𝐮𝐥𝐭𝐢𝐬𝐩𝐫𝐚𝐲 𝐒𝐭𝐚𝐫𝐭𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐌𝐮𝐥𝐭𝐢𝐬𝐩𝐫𝐚𝐲 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("countspray")
    async def cmd_countspray(event, arg):
        try:
            chat = event.chat_id
            parts = arg.strip().split(None, 1) if arg else []
            if len(parts) < 2:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.countspray <n> <text>`")
            try: n = int(parts[0])
            except: return await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐜𝐨𝐮𝐧𝐭")
            text = parts[1]
            if chat in spray_tasks: spray_tasks[chat].cancel(); del spray_tasks[chat]
            async def do_count():
                for _ in range(n):
                    try:
                        await bot.send_message(chat, text)
                        await asyncio.sleep(SPRAY_DELAY)
                    except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                    except asyncio.CancelledError: break
                    except: break
                spray_tasks.pop(chat, None)
            spray_tasks[chat] = asyncio.create_task(do_count())
            await safe_edit(event, f"💣 𝐂𝐨𝐮𝐧𝐭𝐬𝐩𝐫𝐚𝐲 `{n}x` 𝐒𝐭𝐚𝐫𝐭𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐂𝐒𝐩𝐫𝐚𝐲 𝐄ʀʀ → `{str(e)[:40]}`")


    # ─── TEXT MANAGER ───
    @register_cmd("addtext")
    async def cmd_addtext(event, arg):
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.addtext <text>`")
            spam_texts.append(arg)
            save_spam_texts()
            await safe_edit(event, f"✅ 𝐓𝐞𝐱𝐭 𝐒𝐚𝐯𝐞𝐝 → 𝐒𝐥𝐨𝐭 `{len(spam_texts)}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐀𝐝𝐝𝐓𝐞𝐱𝐭 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("listtexts")
    async def cmd_listtexts(event, _):
        try:
            if not spam_texts:
                return await safe_edit(event, "⚠️ 𝐍𝐨 𝐒𝐚𝐯𝐞𝐝 𝐓𝐞𝐱𝐭𝐬")
            lines = [f"`{i+1}`. {t[:80]}" for i, t in enumerate(spam_texts)]
            await safe_edit(event, "📝 𝐒𝐚𝐯𝐞𝐝 𝐓𝐞𝐱𝐭𝐬\n━━━━━━━━━━━━━━━\n" + "\n".join(lines))
        except Exception as e:
            await safe_edit(event, f"❌ 𝐋𝐢𝐬𝐭𝐓𝐞𝐱𝐭𝐬 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("edittext")
    async def cmd_edittext(event, arg):
        try:
            parts = arg.strip().split(None, 1) if arg else []
            if len(parts) < 2:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.edittext <slot> <new_text>`")
            try: idx = int(parts[0]) - 1
            except: return await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐬𝐥𝐨𝐭")
            if idx < 0 or idx >= len(spam_texts):
                return await safe_edit(event, "❌ 𝐒𝐥𝐨𝐭 𝐍𝐨𝐭 𝐅𝐨𝐮𝐧𝐝")
            spam_texts[idx] = parts[1]
            save_spam_texts()
            await safe_edit(event, f"✅ 𝐒𝐥𝐨𝐭 `{idx+1}` 𝐔𝐩𝐝𝐚𝐭𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐄𝐝𝐢𝐭𝐓𝐞𝐱𝐭 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("deltext")
    async def cmd_deltext(event, arg):
        try:
            if not arg or not arg.strip().isdigit():
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.deltext <slot>`")
            idx = int(arg.strip()) - 1
            if idx < 0 or idx >= len(spam_texts):
                return await safe_edit(event, "❌ 𝐒𝐥𝐨𝐭 𝐍𝐨𝐭 𝐅𝐨𝐮𝐧𝐝")
            spam_texts.pop(idx)
            save_spam_texts()
            await safe_edit(event, f"🗑️ 𝐒𝐥𝐨𝐭 `{idx+1}` 𝐃𝐞𝐥𝐞𝐭𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐃𝐞𝐥𝐓𝐞𝐱𝐭 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("cleartext")
    async def cmd_cleartext(event, arg):
        try:
            if arg.strip().lower() != "confirm":
                return await safe_edit(event, "⚠️ 𝐔𝐬𝐞 → `.cleartext confirm`")
            spam_texts.clear()
            save_spam_texts()
            await safe_edit(event, "🗑️ 𝐀𝐥𝐥 𝐓𝐞𝐱𝐭𝐬 𝐂𝐥𝐞𝐚𝐫𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐂𝐥𝐞𝐚𝐫𝐓𝐞𝐱𝐭 𝐄ʀʀ → `{str(e)[:40]}`")


    # ─── FASTGC ───
    @register_cmd("fastgc")
    async def cmd_fastgc(event, arg):
        try:
            parts = arg.strip().split(None, 1) if arg else []
            subcmd = parts[0].lower() if parts else ""
            if subcmd == "stop":
                if FASTGC_STATE.get("task"):
                    try: FASTGC_STATE["task"].cancel()
                    except: pass
                FASTGC_STATE.update({"active": False, "template": None, "task": None, "chat_id": None})
                return await safe_edit(event, "🛑 𝐅𝐚𝐬𝐭𝐆𝐶 𝐒𝐭𝐨𝐩𝐩𝐞𝐝")
            if subcmd == "set" and len(parts) > 1:
                template = parts[1].strip()
                if not template or "{emoji}" not in template:
                    return await safe_edit(event, "❌ 𝐓𝐞𝐦𝐩𝐥𝐚𝐭𝐞 𝐦𝐮𝐬𝐭 𝐡𝐚𝐯𝐞 `{emoji}`")
                if FASTGC_STATE.get("task"):
                    try: FASTGC_STATE["task"].cancel()
                    except: pass
                FASTGC_STATE.update({"active": True, "template": template, "chat_id": event.chat_id})
                task = asyncio.create_task(gc_fast_loop(event.chat_id))
                FASTGC_STATE["task"] = task
                return await safe_edit(event, f"⚡ 𝐅𝐚𝐬𝐭𝐆𝐂 𝐒𝐭𝐚𝐫𝐭𝐞𝐝\n📝 `{template}`")
            await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.fastgc set {emoji} <template>` or `.fastgc stop`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐅𝐚𝐬𝐭𝐆𝐶 𝐄ʀʀ → `{str(e)[:40]}`")


    # ─── ANTIDEL ───
    @register_cmd("antidel")
    async def cmd_antidel(event, arg):
        global antidel_enabled
        try:
            sub = (arg or "").strip().lower()
            if sub == "on":
                antidel_enabled = True
                await safe_edit(event, "🛡️ 𝐀𝐧𝐭𝐢𝐃𝐞𝐥 𝐎𝐍")
            elif sub == "off":
                antidel_enabled = False
                antidel_cache.clear()
                await safe_edit(event, "🛡️ 𝐀𝐧𝐭𝐢𝐃𝐞𝐥 𝐎𝐅𝐅")
            else:
                status = "ON" if antidel_enabled else "OFF"
                await safe_edit(event, f"🛡️ 𝐀𝐧𝐭𝐢𝐃𝐞𝐥 → `{status}`\n📦 𝐂𝐚𝐜𝐡𝐞 → `{len(antidel_cache)}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐀𝐧𝐭𝐢𝐃𝐞𝐥 𝐄ʀʀ → `{str(e)[:40]}`")


    # ─── WATCHSPAM ───
    @register_cmd("watchspam", needs_reply=True)
    async def cmd_watchspam(event, arg):
        try:
            targets = await get_targets(event, "")
            if not targets:
                return await safe_edit(event, "❌ 𝐍𝐨 𝐓𝐚𝐫𝐠𝐞𝐭")
            parts = (arg or "").strip().split()
            try:
                limit = int(parts[0]) if len(parts) > 0 else 3
                seconds = float(parts[1]) if len(parts) > 1 else 5.0
            except:
                limit, seconds = 3, 5.0
            for uid in targets:
                watch_spam[(event.chat_id, uid)] = {"limit": limit, "seconds": seconds, "times": []}
            await safe_edit(event, f"👁️ 𝐖𝐚𝐭𝐜𝐡𝐒𝐩𝐚𝐦 𝐒𝐞𝐭 → `{limit}` 𝐦𝐬𝐠𝐬 / `{seconds}s`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐖𝐚𝐭𝐜𝐡𝐒𝐩𝐚𝐦 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("unwatchspam")
    async def cmd_unwatchspam(event, arg):
        try:
            targets = await get_targets(event, arg)
            if targets:
                for uid in targets:
                    watch_spam.pop((event.chat_id, uid), None)
                await safe_edit(event, f"🗑️ 𝐔𝐧𝐰𝐚𝐭𝐜𝐡𝐒𝐩𝐚𝐦 → `{len(targets)}`")
            else:
                removed = [k for k in watch_spam if k[0] == event.chat_id]
                for k in removed: del watch_spam[k]
                await safe_edit(event, "🗑️ 𝐀𝐥𝐥 𝐖𝐚𝐭𝐜𝐡𝐞𝐬 𝐑𝐞𝐦𝐨𝐯𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐔𝐧𝐰𝐚𝐭𝐜𝐡 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("watchlist")
    async def cmd_watchlist(event, _):
        try:
            chat_watches = [(k, v) for k, v in watch_spam.items() if k[0] == event.chat_id]
            if not chat_watches:
                return await safe_edit(event, "⚠️ 𝐍𝐨 𝐖𝐚𝐭𝐜𝐡𝐞𝐬")
            lines = [f"• `{uid}` → `{v['limit']}` / `{v['seconds']}s`" for (_, uid), v in chat_watches]
            await safe_edit(event, "👁️ 𝐖𝐚𝐭𝐜𝐡𝐥𝐢𝐬𝐭\n━━━━━━━━━━━━━━━\n" + "\n".join(lines))
        except Exception as e:
            await safe_edit(event, f"❌ 𝐖𝐚𝐭𝐜𝐡𝐋𝐢𝐬𝐭 𝐄ʀʀ → `{str(e)[:40]}`")


    # ─── GROUP PFP ───
    gpfp_pool = []
    gpfp_task = None

    @register_cmd("setgpfp", needs_reply=True, group_only=True)
    async def cmd_setgpfp(event, _):
        try:
            reply = await event.get_reply_message()
            if not reply or not reply.media:
                return await safe_edit(event, "❌ 𝐑𝐞𝐩𝐥𝐲 𝐭𝐨 𝐚𝐧 𝐢𝐦𝐚𝐠𝐞")
            file = await reply.download_media(file=bytes)
            if not file: return await safe_edit(event, "❌ 𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝 𝐅𝐚𝐢𝐥")
            await bot(functions.channels.EditPhotoRequest(channel=event.chat_id, photo=await bot.upload_file(BytesIO(file))))
            await safe_edit(event, "🖼️ 𝐆𝐫𝐨𝐮𝐩 𝐏𝐅𝐏 𝐔𝐩𝐝𝐚𝐭𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐞𝐭𝐆𝐏𝐅𝐏 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("addgpfp", needs_reply=True)
    async def cmd_addgpfp(event, _):
        try:
            reply = await event.get_reply_message()
            if not reply or not reply.media:
                return await safe_edit(event, "❌ 𝐑𝐞𝐩𝐥𝐲 𝐭𝐨 𝐚𝐧 𝐢𝐦𝐚𝐠𝐞")
            file = await reply.download_media(file=bytes)
            if file: gpfp_pool.append(file)
            await safe_edit(event, f"✅ 𝐀𝐝𝐝𝐞𝐝 𝐭𝐨 𝐏𝐨𝐨𝐥 → `{len(gpfp_pool)}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐀𝐝𝐝𝐆𝐏𝐅𝐏 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("listgpfp")
    async def cmd_listgpfp(event, _):
        await safe_edit(event, f"🖼️ 𝐆𝐏𝐅𝐏 𝐏𝐨𝐨𝐥 → `{len(gpfp_pool)}` 𝐢𝐦𝐚𝐠𝐞𝐬")


    @register_cmd("stopgpfp")
    async def cmd_stopgpfp(event, _):
        global gpfp_task
        try:
            if gpfp_task: gpfp_task.cancel(); gpfp_task = None
            await safe_edit(event, "🛑 𝐀𝐮𝐭𝐨 𝐆𝐏𝐅𝐏 𝐒𝐭𝐨𝐩𝐩𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐭𝐨𝐩𝐆𝐏𝐅𝐏 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("autogpfp", group_only=True)
    async def cmd_autogpfp(event, arg):
        global gpfp_task
        try:
            if not gpfp_pool:
                return await safe_edit(event, "❌ 𝐍𝐨 𝐈𝐦𝐚𝐠𝐞𝐬 𝐢𝐧 𝐏𝐨𝐨𝐥")
            try: interval = max(10, int(arg)) if arg else 30
            except: interval = 30
            if gpfp_task: gpfp_task.cancel()
            async def do_auto():
                while True:
                    try:
                        img = random.choice(gpfp_pool)
                        await bot(functions.channels.EditPhotoRequest(
                            channel=event.chat_id,
                            photo=await bot.upload_file(BytesIO(img))
                        ))
                        await asyncio.sleep(interval)
                    except asyncio.CancelledError: break
                    except: await asyncio.sleep(interval)
            gpfp_task = asyncio.create_task(do_auto())
            await safe_edit(event, f"🖼️ 𝐀𝐮𝐭𝐨 𝐆𝐏𝐅𝐏 𝐒𝐭𝐚𝐫𝐭𝐞𝐝 → `{interval}s`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐀𝐮𝐭𝐨𝐆𝐏𝐅𝐏 𝐄ʀʀ → `{str(e)[:40]}`")


    # ─── AUTO REACT ───
    @register_cmd("ar")
    async def cmd_ar(event, arg):
        global auto_react_emoji
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.ar <emoji>`")
            auto_react_emoji = arg.strip()
            await safe_edit(event, f"❤️ 𝐀𝐮𝐭𝐨 𝐑𝐞𝐚𝐜𝐭 → `{auto_react_emoji}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐀𝐑 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("sar")
    async def cmd_sar(event, _):
        global auto_react_emoji
        auto_react_emoji = None
        await safe_edit(event, "❤️ 𝐀𝐮𝐭𝐨 𝐑𝐞𝐚𝐜𝐭 𝐎𝐅𝐅")


    # ─── PER-USER AUTO REACTION ───────────────────────────────────────────
    # .reaction         — reply karo user ke msg pe → uske har msg pe react
    # .reaction @user   — user mention se bhi
    # .reaction 👿 😈   — custom emojis (space se alag)
    # .stopreaction     — reply ya mention se band karo
    # .reactionlist     — sab targeted users dikho

    @register_cmd("reaction")
    async def cmd_reaction(event, arg):
        try:
            # --- Resolve target user ---
            target_id   = None
            target_name = "Unknown"

            if event.is_reply:
                rep = await event.get_reply_message()
                if rep and rep.sender_id:
                    target_id   = rep.sender_id
                    sender      = await rep.get_sender()
                    target_name = getattr(sender, "first_name", None) or str(target_id)

            if not target_id and arg:
                # strip emojis from arg to find a mention / id
                words = arg.strip().split()
                id_part = words[0] if words else ""
                if id_part.lstrip("@").lstrip("-").isdigit():
                    target_id = int(id_part.lstrip("@"))
                    target_name = str(target_id)
                    arg = " ".join(words[1:])   # remaining = emojis
                elif id_part.startswith("@"):
                    try:
                        ent = await bot.get_entity(id_part)
                        target_id   = ent.id
                        target_name = getattr(ent, "first_name", id_part)
                        arg = " ".join(words[1:])
                    except Exception:
                        pass

            if not target_id:
                return await safe_edit(event,
                    "❌ **Use karo:**\n"
                    "  Reply karke → `.reaction`\n"
                    "  Mention pe → `.reaction @user`\n"
                    "  Custom emoji → `.reaction 💀 🔥`"
                )

            # --- Resolve emoji list ---
            DEFAULT_EMOJIS = ["🔥", "💀", "⚡", "👑", "😈"]
            if arg and arg.strip():
                emojis = arg.strip().split()
                # keep only actual emoji-like tokens (len ≤ 4 chars)
                emojis = [e for e in emojis if e and len(e) <= 8]
                if not emojis:
                    emojis = DEFAULT_EMOJIS
            else:
                emojis = DEFAULT_EMOJIS

            _reaction_targets[target_id] = emojis
            emoji_preview = " ".join(emojis[:5])
            await safe_edit(event,
                f"⚡ **AUTO REACTION ON**\n\n"
                f"👤 Target  : **{target_name}** (`{target_id}`)\n"
                f"💥 Emojis  : {emoji_preview}\n"
                f"📡 Status  : Uske har message pe react hoga!\n\n"
                f"_`.stopreaction` se band karo_"
            )
        except Exception as e:
            await safe_edit(event, f"❌ Reaction Error → `{str(e)[:60]}`")


    @register_cmd("stopreaction")
    async def cmd_stopreaction(event, arg):
        try:
            # If reply — stop only that user
            if event.is_reply:
                rep = await event.get_reply_message()
                if rep and rep.sender_id and rep.sender_id in _reaction_targets:
                    del _reaction_targets[rep.sender_id]
                    sender = await rep.get_sender()
                    name   = getattr(sender, "first_name", str(rep.sender_id))
                    return await safe_edit(event, f"🔕 **{name}** ke msgs pe reaction band! ✅")

            # If arg is user-id or mention
            a = arg.strip()
            if a:
                uid = None
                if a.lstrip("@").lstrip("-").isdigit():
                    uid = int(a.lstrip("@"))
                elif a.startswith("@"):
                    try:
                        ent = await bot.get_entity(a)
                        uid = ent.id
                    except Exception:
                        pass
                if uid and uid in _reaction_targets:
                    del _reaction_targets[uid]
                    return await safe_edit(event, f"🔕 `{uid}` ke msgs pe reaction band! ✅")
                elif uid:
                    return await safe_edit(event, f"⚠️ `{uid}` ki reaction list mein nahi tha.")

            # No target → stop ALL
            count = len(_reaction_targets)
            _reaction_targets.clear()
            await safe_edit(event, f"🔕 **Sab reactions band!** ({count} users hataaye) ✅")
        except Exception as e:
            await safe_edit(event, f"❌ StopReaction Error → `{str(e)[:60]}`")


    @register_cmd("reactionlist")
    async def cmd_reactionlist(event, _):
        try:
            if not _reaction_targets:
                return await safe_edit(event, "📋 Koi user reaction list mein nahi hai.")
            lines = []
            for uid, emojis in _reaction_targets.items():
                emoji_str = " ".join(emojis[:6])
                try:
                    ent  = await bot.get_entity(uid)
                    name = getattr(ent, "first_name", str(uid))
                except Exception:
                    name = str(uid)
                lines.append(f"• **{name}** (`{uid}`) → {emoji_str}")
            body = "\n".join(lines)
            await safe_edit(event,
                f"⚡ **AUTO REACTION LIST** ({len(_reaction_targets)} users)\n\n"
                f"{body}\n\n"
                f"_`.stopreaction @user` ya `.stopreaction` (sab band)_"
            )
        except Exception as e:
            await safe_edit(event, f"❌ ReactionList Error → `{str(e)[:60]}`")


    # ─── NOTES ───
    @register_cmd("notesadd")
    async def cmd_notesadd(event, arg):
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.notesadd <text>`")
            nid = max(notes.keys(), default=0) + 1
            notes[nid] = arg
            save_notes()
            await safe_edit(event, f"📝 𝐍𝐨𝐭𝐞 𝐒𝐚𝐯𝐞𝐝 → 𝐈𝐃 `{nid}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐍𝐨𝐭𝐞𝐬𝐀𝐝𝐝 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("noteslist")
    async def cmd_noteslist(event, _):
        try:
            if not notes:
                return await safe_edit(event, "⚠️ 𝐍𝐨 𝐍𝐨𝐭𝐞𝐬")
            lines = [f"`{k}`. {v[:60]}" for k, v in sorted(notes.items())]
            await safe_edit(event, "🧠 𝐍𝐨𝐭𝐞𝐬 𝐋𝐢𝐬𝐭\n━━━━━━━━━━━━━━━\n" + "\n".join(lines))
        except Exception as e:
            await safe_edit(event, f"❌ 𝐍𝐨𝐭𝐞𝐬𝐋𝐢𝐬𝐭 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("notesdelete")
    async def cmd_notesdelete(event, arg):
        try:
            if not arg or not arg.strip().isdigit():
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.notesdelete <id>`")
            nid = int(arg.strip())
            if nid not in notes:
                return await safe_edit(event, "❌ 𝐍𝐨𝐭𝐞 𝐍𝐨𝐭 𝐅𝐨𝐮𝐧𝐝")
            del notes[nid]; save_notes()
            await safe_edit(event, f"🗑️ 𝐍𝐨𝐭𝐞 `{nid}` 𝐃𝐞𝐥𝐞𝐭𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐍𝐨𝐭𝐞𝐬𝐃𝐞𝐥 𝐄ʀʀ → `{str(e)[:40]}`")


    # ══════════════════════════════════════════════════════════════
    #                  🔥  ENTRY SYSTEM  🔥
    # ══════════════════════════════════════════════════════════════

    _ENTRY_FILE = os.path.join(os.getcwd(), "dev_entry.json")

    # Default entry data
    _entry_data = {
        "gifs": [
            "https://media1.tenor.com/m/Vo5FNXOTNiUAAAAC/anime-entry.gif",
            "https://media1.tenor.com/m/dN1JMxmz4BQAAAAC/entry-anime-entry.gif",
            "https://media1.tenor.com/m/s1JBpBz8B8oAAAAC/fire-flame.gif",
        ],
        "text": (
            "⚡️꧁𝕯𝕰𝖁꧂⚡️\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "🔥 𝗞𝗜𝗦𝗜 𝗠𝗘𝗜𝗡 𝗜𝗧𝗡𝗜 𝗛𝗜𝗠𝗠𝗔𝗧 𝗡𝗔𝗛𝗜 🔥\n"
            "   𝗞𝗜 𝗠𝗨𝗝𝗛𝗘 𝗥𝗢𝗞 𝗦𝗔𝗞𝗘\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "☠️ 𝗠𝗔𝗜𝗡 𝗛𝗢𝗢𝗡 — 𝗠𝗔𝗜𝗡 𝗛𝗜 𝗥𝗔𝗛𝗢𝗢𝗡𝗚𝗔 ☠️\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "💀 𝗝𝗼 𝗠𝗲𝗿𝗲 𝗦𝗮𝗮𝗺𝗻𝗲 𝗔𝗮𝘆𝗮 — 𝗦𝗮𝗮𝗺𝗻𝗲 𝗿𝗮𝗵𝗮 💀\n"
            "🩸 𝗝𝗼 𝗣𝗲𝗲𝗰𝗵𝗲 𝗕𝗵𝗮𝗴𝗮 — 𝗩𝗼𝗵 𝗕𝗵𝗮𝗴𝘁𝗮 𝗿𝗮𝗵𝗮 🩸\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "   ⚡ 𝗗𝗘𝗩 — 𝗗𝗘𝗙𝗘𝗔𝗧 𝗜𝗠𝗣𝗢𝗦𝗦𝗜𝗕𝗟𝗘 ⚡"
        ),
    }

    def _save_entry():
        try:
            with open(_ENTRY_FILE, "w", encoding="utf-8") as f:
                json.dump(_entry_data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[ENTRY-SAVE] {e}")

    def _load_entry():
        if not os.path.exists(_ENTRY_FILE):
            return
        try:
            with open(_ENTRY_FILE, encoding="utf-8") as f:
                saved = json.load(f)
            if "gifs" in saved: _entry_data["gifs"] = saved["gifs"]
            if "text" in saved: _entry_data["text"] = saved["text"]
        except Exception as e:
            print(f"[ENTRY-LOAD] {e}")

    _load_entry()

    @register_cmd("entry")
    async def cmd_entry(event, _):
        try:
            chat_id = event.chat_id
            gifs    = _entry_data["gifs"]
            txt     = _entry_data["text"]

            # Delete trigger message silently
            try: await event.delete()
            except: pass

            # 1️⃣ Send each GIF one by one with short gap — cinematic feel
            for i, gif_url in enumerate(gifs):
                try:
                    cap = txt if i == len(gifs) - 1 else ""   # caption only on last GIF
                    await bot.send_file(chat_id, file=gif_url, caption=cap)
                    await asyncio.sleep(0.8)
                except Exception:
                    pass

            # 2️⃣ Agar koi GIF nahi gaya to sirf text bhejo
            if not gifs:
                await bot.send_message(chat_id, txt)

        except Exception as e:
            await bot.send_message(event.chat_id, f"❌ Entry err → `{str(e)[:40]}`")

    @register_cmd("addentry")
    async def cmd_addentry(event, arg):
        try:
            if not arg:
                gifs_list = "\n".join(
                    f"  `{i+1}.` {g}" for i, g in enumerate(_entry_data["gifs"])
                ) or "  (koi GIF nahi)"
                return await safe_edit(event,
                    "╔══════════════════════════════════════╗\n"
                    "║      ✏️  𝗘𝗡𝗧𝗥𝗬 𝗖𝗨𝗦𝗧𝗢𝗠𝗜𝗭𝗘𝗥      ✏️      ║\n"
                    "╚══════════════════════════════════════╝\n\n"
                    "**GIF Add/Remove:**\n"
                    "  `.addentry gif <url>` — naya GIF add karo\n"
                    "  `.addentry delgif <number>` — GIF hatao\n"
                    "  `.addentry cleargifs` — saare GIFs hatao\n\n"
                    "**Text Set:**\n"
                    "  `.addentry text <apna text>` — entry text set karo\n"
                    "  `.addentry resettext` — default text wapas\n\n"
                    "**Preview / Reset:**\n"
                    "  `.addentry preview` — current entry dekho\n"
                    "  `.addentry reset` — sab kuch default karo\n\n"
                    f"**Current GIFs ({len(_entry_data['gifs'])}):**\n"
                    f"{gifs_list}"
                )

            parts = arg.split(None, 1)
            action = parts[0].lower()
            val = parts[1].strip() if len(parts) > 1 else ""

            if action == "gif":
                if not val:
                    return await safe_edit(event, "❌ GIF URL do. → `.addentry gif <url>`")
                _entry_data["gifs"].append(val)
                _save_entry()
                num = len(_entry_data["gifs"])
                await safe_edit(event,
                    f"✅ **GIF #{num} add ho gaya!**\n"
                    f"🔗 `{val[:60]}`\n"
                    f"📊 Total GIFs: `{num}`\n\n"
                    f"Entry test karo: `.entry`"
                )

            elif action == "delgif":
                if not val.isdigit():
                    return await safe_edit(event, "❌ Number do. → `.addentry delgif 1`")
                idx = int(val) - 1
                if idx < 0 or idx >= len(_entry_data["gifs"]):
                    return await safe_edit(event,
                        f"❌ Invalid number. Total GIFs: `{len(_entry_data['gifs'])}`")
                removed = _entry_data["gifs"].pop(idx)
                _save_entry()
                await safe_edit(event,
                    f"🗑️ **GIF #{idx+1} remove ho gaya**\n"
                    f"`{removed[:60]}`\n"
                    f"Remaining: `{len(_entry_data['gifs'])}` GIFs"
                )

            elif action == "cleargifs":
                _entry_data["gifs"].clear()
                _save_entry()
                await safe_edit(event, "🗑️ Saare GIFs clear! Ab sirf text jayega.")

            elif action == "text":
                if not val:
                    return await safe_edit(event, "❌ Text do. → `.addentry text Meri entry!`")
                _entry_data["text"] = val
                _save_entry()
                await safe_edit(event,
                    "✅ **Entry text set ho gaya!**\n\n"
                    f"```\n{val[:200]}\n```\n\n"
                    "Entry test karo: `.entry`"
                )

            elif action == "resettext":
                _entry_data["text"] = (
                    "⚡️꧁𝕯𝕰𝖁꧂⚡️\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "🔥 𝗞𝗜𝗦𝗜 𝗠𝗘𝗜𝗡 𝗜𝗧𝗡𝗜 𝗛𝗜𝗠𝗠𝗔𝗧 𝗡𝗔𝗛𝗜 🔥\n"
                    "   𝗞𝗜 𝗠𝗨𝗝𝗛𝗘 𝗥𝗢𝗞 𝗦𝗔𝗞𝗘\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "☠️ 𝗠𝗔𝗜𝗡 𝗛𝗢𝗢𝗡 — 𝗠𝗔𝗜𝗡 𝗛𝗜 𝗥𝗔𝗛𝗢𝗢𝗡𝗚𝗔 ☠️\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "💀 𝗝𝗼 𝗠𝗲𝗿𝗲 𝗦𝗮𝗮𝗺𝗻𝗲 𝗔𝗮𝘆𝗮 — 𝗦𝗮𝗮𝗺𝗻𝗲 𝗿𝗮𝗵𝗮 💀\n"
                    "🩸 𝗝𝗼 𝗣𝗲𝗲𝗰𝗵𝗲 𝗕𝗵𝗮𝗴𝗮 — 𝗩𝗼𝗵 𝗕𝗵𝗮𝗴𝘁𝗮 𝗿𝗮𝗵𝗮 🩸\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "   ⚡ 𝗗𝗘𝗩 — 𝗗𝗘𝗙𝗘𝗔𝗧 𝗜𝗠𝗣𝗢𝗦𝗦𝗜𝗕𝗟𝗘 ⚡"
                )
                _save_entry()
                await safe_edit(event, "✅ Entry text default pe reset ho gaya!")

            elif action == "preview":
                gifs_preview = "\n".join(
                    f"  `{i+1}.` `{g[:55]}…`" for i, g in enumerate(_entry_data["gifs"])
                ) or "  (koi GIF nahi — sirf text jayega)"
                await safe_edit(event,
                    "👁️ **Current Entry Preview**\n\n"
                    f"**GIFs ({len(_entry_data['gifs'])}):**\n{gifs_preview}\n\n"
                    f"**Text:**\n```\n{_entry_data['text'][:300]}\n```"
                )

            elif action == "reset":
                _entry_data["gifs"] = [
                    "https://media1.tenor.com/m/Vo5FNXOTNiUAAAAC/anime-entry.gif",
                    "https://media1.tenor.com/m/dN1JMxmz4BQAAAAC/entry-anime-entry.gif",
                    "https://media1.tenor.com/m/s1JBpBz8B8oAAAAC/fire-flame.gif",
                ]
                _entry_data["text"] = (
                    "⚡️꧁𝕯𝕰𝖁꧂⚡️\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "🔥 𝗞𝗜𝗦𝗜 𝗠𝗘𝗜𝗡 𝗜𝗧𝗡𝗜 𝗛𝗜𝗠𝗠𝗔𝗧 𝗡𝗔𝗛𝗜 🔥\n"
                    "   𝗞𝗜 𝗠𝗨𝗝𝗛𝗘 𝗥𝗢𝗞 𝗦𝗔𝗞𝗘\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "☠️ 𝗠𝗔𝗜𝗡 𝗛𝗢𝗢𝗡 — 𝗠𝗔𝗜𝗡 𝗛𝗜 𝗥𝗔𝗛𝗢𝗢𝗡𝗚𝗔 ☠️\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "💀 𝗝𝗼 𝗠𝗲𝗿𝗲 𝗦𝗮𝗮𝗺𝗻𝗲 𝗔𝗮𝘆𝗮 — 𝗦𝗮𝗮𝗺𝗻𝗲 𝗿𝗮𝗵𝗮 💀\n"
                    "🩸 𝗝𝗼 𝗣𝗲𝗲𝗰𝗵𝗲 𝗕𝗵𝗮𝗴𝗮 — 𝗩𝗼𝗵 𝗕𝗵𝗮𝗴𝘁𝗮 𝗿𝗮𝗵𝗮 🩸\n"
                    "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    "   ⚡ 𝗗𝗘𝗩 — 𝗗𝗘𝗙𝗘𝗔𝗧 𝗜𝗠𝗣𝗢𝗦𝗦𝗜𝗕𝗟𝗘 ⚡"
                )
                _save_entry()
                await safe_edit(event,
                    "🔄 **Entry full reset ho gaya!**\n"
                    "Default GIFs + default text restore.\n"
                    "Test karo: `.entry`"
                )

            else:
                await safe_edit(event,
                    "❌ Unknown action.\n"
                    "Options: `gif` | `delgif` | `cleargifs` | `text` | `resettext` | `preview` | `reset`\n\n"
                    "Help: `.addentry`"
                )

        except Exception as e:
            await safe_edit(event, f"❌ AddEntry err → `{str(e)[:60]}`")


    # ─── ORIGINAL TOOLS ───
    @register_cmd("tts")
    async def cmd_tts(event, arg):
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.tts <text>`")
            await safe_edit(event, "⚡ 𝐆𝐞𝐧𝐞𝐫𝐚𝐭𝐢𝐧𝐠 𝐓𝐓𝐒...\n━━━━━━━━━━━━━━━")
            fname = f"tts_{int(time.time())}.mp3"
            try: gTTS(text=arg[:5000], lang="hi", slow=False).save(fname)
            except: return await safe_edit(event, "❌ 𝐓𝐓𝐒 𝐍𝐞𝐭𝐰𝐨𝐫𝐤 𝐅𝐚𝐢𝐥")
            try:
                if event.out:
                    await event.delete()
                    await bot.send_file(event.chat_id, fname, caption="🎙️ 𝐓𝐓𝐒")
                else: await event.reply(file=fname, message="🎙️ 𝐓𝐓𝐒")
            finally:
                try: os.remove(fname)
                except: pass
        except Exception as e:
            await safe_edit(event, f"❌ 𝐓𝐓𝐒 𝐄ʀʀ → `{str(e)[:50]}`")


    @register_cmd("qrcode")
    async def cmd_qrcode(event, arg):
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.qrcode <text>`")
            await safe_edit(event, "⚡ 𝐆𝐞𝐧𝐞𝐫𝐚𝐭𝐢𝐧𝐠 𝐐𝐑...\n━━━━━━━━━━━━━━━")
            file = f"qr_{int(time.time())}.png"
            qrcode.make(arg[:3000]).save(file)
            try:
                if event.out:
                    await event.delete()
                    await bot.send_file(event.chat_id, file, caption="🔳 𝐐𝐑 𝐂𝐨𝐝𝐞")
                else: await event.reply(file=file, message="🔳 𝐐𝐑 𝐂𝐨𝐝𝐞")
            finally:
                try: os.remove(file)
                except: pass
        except Exception as e:
            await safe_edit(event, f"❌ 𝐐𝐑 𝐄ʀʀ → `{str(e)[:50]}`")


    @register_cmd("fancy")
    async def cmd_fancy(event, arg):
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.fancy <text>`")
            t = arg[:500]
            styles = [f"★彡 {t} 彡★", f"『 {t} 』", f"✦ {t} ✦", f"☾ {t} ☽", f"➳ {t} ➳",
                      f"⚡ {t} ⚡", f"❖ {t} ❖", f"♛ {t} ♛", f"꧁ {t} ꧂", f"░▒▓ {t} ▓▒░"]
            text = "✨ 𝐅𝐚𝐧𝐜𝐲 𝐒𝐭𝐲𝐥𝐞𝐬\n━━━━━━━━━━━━━━━\n" + "\n".join(styles)
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐅𝐚𝐧𝐜𝐲 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("style")
    async def cmd_style(event, arg):
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.style <text>`")
            t = arg[:500]
            fancy = (t.replace('a','𝒶').replace('b','𝒷').replace('c','𝒸').replace('d','𝒹')
                      .replace('e','𝑒').replace('f','𝒻').replace('g','𝑔').replace('h','𝒽'))
            text = f"🎨 𝐒𝐭𝐲𝐥𝐞\n━━━━━━━━━━━━━━━\n𝒇𝒂𝒏𝒄𝒚 → {fancy}\n**Bold** → **{t}**\n__Italic__ → __{t}__\n`Mono` → `{t}`"
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐭𝐲𝐥𝐞 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("emoji")
    async def cmd_emoji(event, arg):
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.emoji <text>`")
            pool = ["🔥","❤️","✨","⚡","💥","🌟","💫","🎯","💎","🦋","🌈","🧨","🎆","👑","🌸","🪄"]
            emojis = "".join(random.choice(pool) for _ in range(8))
            text = f"😀 𝐄𝐦𝐨𝐣𝐢 𝐒𝐭𝐲𝐥𝐞\n━━━━━━━━━━━━━━━\n{arg[:500]} {emojis}"
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐄𝐦𝐨𝐣𝐢 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("calc")
    async def cmd_calc(event, arg):
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.calc <expr>`")
            expr = arg.replace(" ", "")
            allowed = set("0123456789+-*/().%")
            if any(c not in allowed for c in expr):
                return await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐂𝐡𝐚𝐫")
            res = eval(expr, {"__builtins__": None}, {})
            text = f"🧮 𝐂𝐚𝐥𝐜\n━━━━━━━━━━━━━━━\n📥 `{expr}`\n📤 `{res}`"
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception:
            await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐄𝐱𝐩𝐫𝐞𝐬𝐬𝐢𝐨𝐧")


    @register_cmd("weather")
    async def cmd_weather(event, arg):
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.weather <city>`")
            await safe_edit(event, "⚡ 𝐅𝐞𝐭𝐜𝐡𝐢𝐧𝐠 𝐖𝐞𝐚𝐭𝐡𝐞𝐫...\n━━━━━━━━━━━━━━━")
            try:
                geo = requests.get(f"https://geocoding-api.open-meteo.com/v1/search?name={arg}&count=1", timeout=8).json()
            except: return await safe_edit(event, "❌ 𝐆𝐞𝐨 𝐍𝐞𝐭𝐰𝐨𝐫𝐤 𝐅𝐚𝐢𝐥")
            if not geo.get("results"):
                return await safe_edit(event, "❌ 𝐂𝐢𝐭𝐲 𝐍𝐨𝐭 𝐅𝐨𝐮𝐧𝐝")
            res = geo["results"][0]
            lat, lon, name = res.get("latitude"), res.get("longitude"), res.get("name")
            try:
                w = requests.get(f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true", timeout=8).json()
            except: return await safe_edit(event, "❌ 𝐖𝐞𝐚𝐭𝐡𝐞𝐫 𝐅𝐚𝐢𝐥")
            cw = w.get("current_weather")
            if not cw: return await safe_edit(event, "❌ 𝐍𝐨 𝐖𝐞𝐚𝐭𝐡𝐞𝐫 𝐃𝐚𝐭𝐚")
            msg = f"🌦️ 𝐖𝐞𝐚𝐭𝐡𝐞𝐫\n━━━━━━━━━━━━━━━\n📍 `{name}`\n🌡️ `{cw.get('temperature')}°C`\n💨 `{cw.get('windspeed')} km/h`"
            await safe_edit(event, msg)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐖𝐞𝐚𝐭𝐡𝐞𝐫 → `{str(e)[:40]}`")


    @register_cmd("ip")
    async def cmd_ip(event, arg):
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.ip <ip>`")
            await safe_edit(event, "⚡ 𝐋𝐨𝐨𝐤𝐢𝐧𝐠 𝐈𝐏...\n━━━━━━━━━━━━━━━")
            try:
                data = requests.get(f"http://ip-api.com/json/{arg}", timeout=8).json()
            except: return await safe_edit(event, "❌ 𝐈𝐏 𝐍𝐞𝐭𝐰𝐨𝐫𝐤 𝐅𝐚𝐢𝐥")
            if data.get("status") != "success":
                return await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐈𝐏")
            text = f"🌍 𝐈𝐏 𝐈𝐍𝐅𝐎\n━━━━━━━━━━━━━━━\n📡 `{data.get('query')}`\n🌐 `{data.get('country')}`\n🏙️ `{data.get('city')}`\n📍 `{data.get('isp')}`"
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐈𝐏 → `{str(e)[:40]}`")


    @register_cmd("short")
    async def cmd_short(event, arg):
        try:
            if not arg:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.short <url>`")
            if not arg.startswith(("http://", "https://")):
                arg = "http://" + arg
            await safe_edit(event, "⚡ 𝐒𝐡𝐨𝐫𝐭𝐞𝐧𝐢𝐧𝐠...\n━━━━━━━━━━━━━━━")
            try:
                short_url = requests.get(f"http://tinyurl.com/api-create.php?url={requests.utils.requote_uri(arg)}", timeout=8).text.strip()
            except: return await safe_edit(event, "❌ 𝐒𝐡𝐨𝐫𝐭 𝐅𝐚𝐢𝐥")
            text = f"🔗 𝐒𝐡𝐨𝐫𝐭 𝐔𝐑𝐋\n━━━━━━━━━━━━━━━\n`{short_url}`"
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐡𝐨𝐫𝐭 → `{str(e)[:40]}`")


    @register_cmd("info")
    async def cmd_info(event, arg):
        try:
            target = None
            if event.is_reply:
                r = await event.get_reply_message()
                if r and r.sender_id: target = r.sender_id
            elif arg:
                try:
                    ent = await bot.get_entity(arg)
                    target = ent.id
                except: return await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐔𝐬𝐞𝐫")
            if not target:
                return await safe_edit(event, "⚠️ `.info` (reply / @user / id)")
            await safe_edit(event, "⚡ 𝐅𝐞𝐭𝐜𝐡𝐢𝐧𝐠 𝐔𝐬𝐞𝐫...\n━━━━━━━━━━━━━━━")
            user = await bot.get_entity(target)
            if getattr(user, "deleted", False):
                return await safe_edit(event, "❌ 𝐃𝐞𝐥𝐞𝐭𝐞𝐝 𝐔𝐬𝐞𝐫")
            full = await bot(functions.users.GetFullUserRequest(user.id))
            bio = full.full_user.about or "𝐍𝐨 𝐁𝐢𝐨"
            uname = f"@{user.username}" if user.username else "𝐍𝐨 𝐔𝐬𝐞𝐫"
            text = (
                "👤 𝐔𝐒𝐄𝐑 𝐈𝐍𝐅𝐎\n━━━━━━━━━━━━━━━\n"
                f"🆔 𝐈𝐃 → `{user.id}`\n"
                f"📛 𝐍𝐚𝐦𝐞 → {user.first_name or ''} {user.last_name or ''}\n"
                f"🔗 𝐔𝐬𝐞𝐫 → {uname}\n"
                f"📝 𝐁𝐢𝐨 → {bio}"
            )
            await safe_edit(event, text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐈𝐍𝐅𝐎 → `{str(e)[:50]}`")


    @register_cmd("copy")
    async def cmd_copy(event, args):
        global CLONE_DATA, CLONE_ACTIVE, LAST_CLONE_ID
        try:
            reply = await event.get_reply_message()
            target = None
            if reply:
                try:
                    if reply.sender_id: target = await bot.get_entity(reply.sender_id)
                except: pass
            if not target and args:
                try: target = await bot.get_entity(args.strip())
                except: pass
            if not target:
                return await safe_edit(event, "❌ 𝐑𝐞𝐩𝐥𝐲 / 𝐔𝐬𝐞𝐫 / 𝐈𝐃")
            me = await bot.get_me()
            if target.id == me.id:
                return await safe_edit(event, "⚠️ 𝐒𝐞𝐥𝐟 𝐂𝐥𝐨𝐧𝐞 𝐁𝐥𝐨𝐜𝐤")
            if CLONE_ACTIVE and LAST_CLONE_ID == target.id:
                return await safe_edit(event, "⚠️ 𝐀𝐥𝐫𝐞𝐚𝐝𝐲 𝐂𝐥𝐨𝐧𝐞𝐝")
            await safe_edit(event, "⚡ 𝐂𝐥𝐨𝐧𝐢𝐧𝐠...\n━━━━━━━━━━━━━━━")
            if not CLONE_ACTIVE:
                full_me = await bot(functions.users.GetFullUserRequest(me.id))
                CLONE_DATA["name"] = me.first_name
                CLONE_DATA["username"] = me.username
                CLONE_DATA["bio"] = full_me.full_user.about or ""
            full = await bot(functions.users.GetFullUserRequest(target.id))
            fname = getattr(target, "first_name", "") or ""
            await bot(functions.account.UpdateProfileRequest(first_name=fname[:64]))
            if full.full_user.about is not None:
                try: await bot(functions.account.UpdateProfileRequest(about=full.full_user.about[:70]))
                except: pass
            try:
                photo = await bot.download_profile_photo(target.id, file=bytes)
                if photo: await bot(functions.photos.UploadProfilePhotoRequest(file=await bot.upload_file(BytesIO(photo))))
            except: pass
            CLONE_ACTIVE = True
            LAST_CLONE_ID = target.id
            await safe_edit(event, f"🎭 𝐂𝐥𝐨𝐧𝐞𝐝 → `{fname}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐂𝐨𝐩𝐲 𝐄ʀʀ → `{str(e)[:50]}`")


    @register_cmd("normal")
    async def cmd_normal(event, _):
        global CLONE_ACTIVE, LAST_CLONE_ID
        try:
            if not CLONE_ACTIVE:
                return await safe_edit(event, "⚠️ 𝐍𝐨𝐭 𝐂𝐥𝐨𝐧𝐢𝐧𝐠")
            await bot(functions.account.UpdateProfileRequest(
                first_name=(CLONE_DATA.get("name") or "")[:64],
                about=(CLONE_DATA.get("bio") or "")[:70]
            ))
            if CLONE_DATA.get("photo_bytes"):
                try:
                    await bot(functions.photos.UploadProfilePhotoRequest(
                        file=await bot.upload_file(BytesIO(CLONE_DATA["photo_bytes"]))
                    ))
                except: pass
            CLONE_ACTIVE = False
            LAST_CLONE_ID = None
            await safe_edit(event, "✅ 𝐏𝐫𝐨𝐟𝐢𝐥𝐞 𝐑𝐞𝐬𝐭𝐨𝐫𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐍𝐨𝐫𝐦𝐚𝐥 𝐄ʀʀ → `{str(e)[:50]}`")


    # ─── MUSIC ───
    @register_cmd("music")
    async def cmd_music(event, arg):
        if not arg:
            return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.music <song name>`")
        async def download_and_send():
            try:
                await safe_edit(event, f"🎵 𝐒𝐞𝐚𝐫𝐜𝐡𝐢𝐧𝐠: `{arg}`\n━━━━━━━━━━━━━━━")
                ydl_opts = {
                    'format': 'bestaudio/best',
                    'outtmpl': os.path.join(DOWNLOAD_PATH, '%(title)s.%(ext)s'),
                    'default_search': 'ytsearch1',
                    'noplaylist': True,
                    'quiet': True,
                    'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '128'}],
                }
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(arg, download=True)
                    if 'entries' in info: info = info['entries'][0]
                    title = info.get('title', 'Unknown')
                    dur = info.get('duration', 0)
                new = os.path.join(DOWNLOAD_PATH, f"{title}.mp3")
                if not os.path.exists(new):
                    for f in os.listdir(DOWNLOAD_PATH):
                        if f.endswith('.mp3'): new = os.path.join(DOWNLOAD_PATH, f); break
                await bot.send_file(event.chat_id, new, voice_note=True, caption=f"🎵 `{title[:60]}`")
                try: os.remove(new)
                except: pass
                await event.delete()
            except Exception as e:
                await safe_edit(event, f"❌ 𝐌𝐮𝐬𝐢𝐜 → `{str(e)[:60]}`")
        asyncio.create_task(download_and_send())


    @register_cmd("dmusic")
    async def cmd_dmusic(event, arg):
        if not arg:
            return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.dmusic <song name>`")
        async def download_music():
            try:
                await safe_edit(event, f"🎵 𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝𝐢𝐧𝐠: `{arg}`\n━━━━━━━━━━━━━━━")
                ydl_opts = {
                    'format': 'bestaudio/best',
                    'outtmpl': os.path.join(DOWNLOAD_PATH, '%(title)s.%(ext)s'),
                    'default_search': 'ytsearch1',
                    'noplaylist': True,
                    'quiet': True,
                    'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '320'}],
                }
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(arg, download=True)
                    if 'entries' in info: info = info['entries'][0]
                    title = info.get('title', 'Unknown')
                    dur = info.get('duration', 0)
                new = os.path.join(DOWNLOAD_PATH, f"{title}.mp3")
                if not os.path.exists(new):
                    for f in os.listdir(DOWNLOAD_PATH):
                        if f.endswith('.mp3'): new = os.path.join(DOWNLOAD_PATH, f); break
                await bot.send_file(event.chat_id, new, caption=f"🎵 `{title[:60]}`\n🎧 `320kbps MP3`",
                                    attributes=[types.DocumentAttributeAudio(duration=dur, title=title)])
                try: os.remove(new)
                except: pass
                await event.delete()
            except Exception as e:
                await safe_edit(event, f"❌ 𝐃𝐌𝐮𝐬𝐢𝐜 → `{str(e)[:60]}`")
        asyncio.create_task(download_music())


    # ────────────────────────────────────────────────
    #         NEW FIGHTING RAID COMMANDS (16 types)
    # ────────────────────────────────────────────────

    def make_raid_cmds(name, start_set, text_list):
        """Factory to create start/stop raid commands"""
        @register_cmd(name, needs_reply=True)
        async def cmd_start(event, arg):
            try:
                targets = await get_targets(event, arg)
                if not targets: return await safe_edit(event, "❌ 𝐍𝐨 𝐓𝐚𝐫𝐠𝐞𝐭")
                for uid in targets: start_set.add(uid)
                await safe_edit(event, f"🔥 **{name.upper()} RAID ON** → `{len(targets)}` targets")
            except Exception as e:
                await safe_edit(event, f"❌ {name} 𝐄ʀʀ → `{str(e)[:40]}`")
        @register_cmd(f"s{name}")
        async def cmd_stop(event, arg):
            try:
                targets = await get_targets(event, arg)
                if targets:
                    for uid in targets: start_set.discard(uid)
                    await safe_edit(event, f"🛑 **{name.upper()} RAID OFF** → targets removed")
                else:
                    start_set.clear()
                    await safe_edit(event, f"🛑 **{name.upper()} RAID OFF** → all cleared")
            except Exception as e:
                await safe_edit(event, f"❌ s{name} 𝐄ʀʀ → `{str(e)[:40]}`")

    make_raid_cmds("attack", attack_users, attack_list)
    make_raid_cmds("roast", roast_users, roast_list)
    make_raid_cmds("diss", diss_users, diss_list)
    make_raid_cmds("war", war_users, war_list)
    make_raid_cmds("savage", savage_users, savage_list)
    make_raid_cmds("ultra", ultra_users, ultra_list)
    make_raid_cmds("godwar", godwar_users, godwar_list)
    make_raid_cmds("troll", troll_users, troll_list)
    make_raid_cmds("shame", shame_users, shame_list)
    make_raid_cmds("fire", fire_users, fire_list)
    make_raid_cmds("devil", devil_users, devil_list)
    make_raid_cmds("karma", karma_users, karma_list)
    make_raid_cmds("ghost", ghost_users, ghost_list)
    make_raid_cmds("legend", legend_users, legend_list)
    make_raid_cmds("doom", doom_users, doom_list)


    @register_cmd("stopall")
    async def cmd_stopall(event, _):
        try:
            all_sets = [attack_users, roast_users, diss_users, war_users, savage_users,
                        ultra_users, godwar_users, combo_users, troll_users, shame_users,
                        fire_users, devil_users, karma_users, ghost_users, legend_users, doom_users,
                        reply_users, rr_users, flag_users, hrr_users, replygod_users]
            for s in all_sets: s.clear()
            replydev_users.clear()
            rspam_users.clear()
            for task in spray_tasks.values():
                try: task.cancel()
                except: pass
            spray_tasks.clear()
            await safe_edit(event, "🛑 **ALL RAIDS STOPPED** — All sets cleared!")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐭𝐨𝐩𝐀𝐥𝐥 𝐄ʀʀ → `{str(e)[:40]}`")


    @register_cmd("raidstatus")
    async def cmd_raidstatus(event, _):
        try:
            raids = {
                "reply": len(reply_users), "rr": len(rr_users), "flag": len(flag_users),
                "hrr": len(hrr_users), "replygod": len(replygod_users),
                "attack": len(attack_users), "roast": len(roast_users), "diss": len(diss_users),
                "war": len(war_users), "savage": len(savage_users), "ultra": len(ultra_users),
                "godwar": len(godwar_users), "combo": len(combo_users), "troll": len(troll_users),
                "shame": len(shame_users), "fire": len(fire_users), "devil": len(devil_users),
                "karma": len(karma_users), "ghost": len(ghost_users), "legend": len(legend_users),
                "doom": len(doom_users),
            }
            active = {k: v for k, v in raids.items() if v > 0}
            if not active:
                return await safe_edit(event, "⚠️ 𝐍𝐨 𝐀𝐜𝐭𝐢𝐯𝐞 𝐑𝐚𝐢𝐝𝐬")
            lines = [f"• **{k}** → `{v}` targets" for k, v in active.items()]
            text = "⚔️ **ACTIVE RAIDS**\n━━━━━━━━━━━━━━━\n" + "\n".join(lines)
            await safe_edit(event, text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐑𝐚𝐢𝐝𝐒𝐭𝐚𝐭𝐮𝐬 𝐄ʀʀ → `{str(e)[:40]}`")


    # ────────────────────────────────────────────────
    #         NEW 100 UTILITY TOOL COMMANDS
    # ────────────────────────────────────────────────

    # ─── TEXT TOOLS ───
    @register_cmd("upper")
    async def cmd_upper(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.upper <text>`")
            await safe_edit(event, f"🔠 `{arg.upper()}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("lower")
    async def cmd_lower(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.lower <text>`")
            await safe_edit(event, f"🔡 `{arg.lower()}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("reverse")
    async def cmd_reverse(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.reverse <text>`")
            await safe_edit(event, f"↩️ `{arg[::-1]}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("len")
    async def cmd_len(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.len <text>`")
            await safe_edit(event, f"📏 𝐋𝐞𝐧𝐠𝐭𝐡 → `{len(arg)}` chars")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("wcount")
    async def cmd_wcount(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.wcount <text>`")
            words = len(arg.split())
            chars = len(arg)
            await safe_edit(event, f"📊 𝐖𝐨𝐫𝐝𝐬 → `{words}` | 𝐂𝐡𝐚𝐫𝐬 → `{chars}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("bold")
    async def cmd_bold(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.bold <text>`")
            await safe_edit(event, f"**{arg}**")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("italic")
    async def cmd_italic(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.italic <text>`")
            await safe_edit(event, f"__{arg}__")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("mono")
    async def cmd_mono(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.mono <text>`")
            await safe_edit(event, f"`{arg}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("encode")
    async def cmd_encode(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.encode <text>`")
            encoded = base64.b64encode(arg.encode()).decode()
            await safe_edit(event, f"🔐 𝐁𝐚𝐬𝐞𝟔𝟒\n━━━━━━━━━━━━━━━\n`{encoded}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("decode")
    async def cmd_decode(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.decode <base64>`")
            decoded = base64.b64decode(arg.encode()).decode()
            await safe_edit(event, f"🔓 𝐃𝐞𝐜𝐨𝐝𝐞𝐝\n━━━━━━━━━━━━━━━\n`{decoded}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐁𝐚𝐬𝐞𝟔𝟒 → `{str(e)[:40]}`")


    @register_cmd("rot13")
    async def cmd_rot13(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.rot13 <text>`")
            import codecs
            result = codecs.encode(arg, 'rot_13')
            await safe_edit(event, f"🔄 𝐑𝐎𝐓𝟏𝟑 → `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("morse")
    async def cmd_morse(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.morse <text>`")
            MORSE = {'A':'.-','B':'-...','C':'-.-.','D':'-..','E':'.','F':'..-.','G':'--.','H':'....','I':'..','J':'.---','K':'-.-','L':'.-..','M':'--','N':'-.','O':'---','P':'.--.','Q':'--.-','R':'.-.','S':'...','T':'-','U':'..-','V':'...-','W':'.--','X':'-..-','Y':'-.--','Z':'--..','0':'-----','1':'.----','2':'..---','3':'...--','4':'....-','5':'.....','6':'-....','7':'--...','8':'---..','9':'----.',' ':'/'}
            result = " ".join(MORSE.get(c.upper(), '?') for c in arg[:200])
            await safe_edit(event, f"📻 𝐌𝐨𝐫𝐬𝐞\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("binary")
    async def cmd_binary(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.binary <text>`")
            result = " ".join(format(ord(c), '08b') for c in arg[:50])
            await safe_edit(event, f"💻 𝐁𝐢𝐧𝐚𝐫𝐲\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("leet")
    async def cmd_leet(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.leet <text>`")
            leet_map = {'a':'4','e':'3','g':'9','i':'1','o':'0','s':'5','t':'7','b':'8'}
            result = "".join(leet_map.get(c.lower(), c) for c in arg[:500])
            await safe_edit(event, f"🤖 𝐋𝐞𝐞𝐭\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("repeat")
    async def cmd_repeat(event, arg):
        try:
            parts = (arg or "").strip().split(None, 1)
            if len(parts) < 2: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.repeat <n> <text>`")
            try: n = min(int(parts[0]), 20)
            except: return await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐧𝐮𝐦𝐛𝐞𝐫")
            result = "\n".join([parts[1]] * n)
            await safe_edit(event, result[:4000])
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("zalgo")
    async def cmd_zalgo(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.zalgo <text>`")
            zalgo_chars = [chr(i) for i in range(0x0300, 0x036F)]
            result = ""
            for c in arg[:100]:
                result += c + "".join(random.choice(zalgo_chars) for _ in range(random.randint(1, 5)))
            await safe_edit(event, result)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("big")
    async def cmd_big(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.big <text>`")
            BIG = {'a':'𝐀','b':'𝐁','c':'𝐂','d':'𝐃','e':'𝐄','f':'𝐅','g':'𝐆','h':'𝐇','i':'𝐈','j':'𝐉','k':'𝐊','l':'𝐋','m':'𝐌','n':'𝐍','o':'𝐎','p':'𝐏','q':'𝐐','r':'𝐑','s':'𝐒','t':'𝐓','u':'𝐔','v':'𝐕','w':'𝐖','x':'𝐗','y':'𝐘','z':'𝐙',' ':' '}
            result = "".join(BIG.get(c.lower(), c) for c in arg[:300])
            await safe_edit(event, result)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("small")
    async def cmd_small(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.small <text>`")
            SMALL = {'a':'ᴀ','b':'ʙ','c':'ᴄ','d':'ᴅ','e':'ᴇ','f':'ꜰ','g':'ɢ','h':'ʜ','i':'ɪ','j':'ᴊ','k':'ᴋ','l':'ʟ','m':'ᴍ','n':'ɴ','o':'ᴏ','p':'ᴘ','q':'Q','r':'ʀ','s':'ꜱ','t':'ᴛ','u':'ᴜ','v':'ᴠ','w':'ᴡ','x':'x','y':'ʏ','z':'ᴢ'}
            result = "".join(SMALL.get(c.lower(), c) for c in arg[:300])
            await safe_edit(event, result)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("shadow")
    async def cmd_shadow(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.shadow <text>`")
            result = f"░▒▓ {arg[:300]} ▓▒░"
            await safe_edit(event, result)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("camel")
    async def cmd_camel(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.camel <text>`")
            words = arg.split()
            if not words: return await safe_edit(event, "❌ 𝐍𝐨 𝐖𝐨𝐫𝐝𝐬")
            result = words[0].lower() + "".join(w.capitalize() for w in words[1:])
            await safe_edit(event, f"🐪 𝐂𝐚𝐦𝐞𝐥𝐂𝐚𝐬𝐞 → `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    # ─── CRYPTO TOOLS ───
    @register_cmd("md5")
    async def cmd_md5(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.md5 <text>`")
            result = hashlib.md5(arg.encode()).hexdigest()
            await safe_edit(event, f"🔐 𝐌𝐃𝟓\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("sha256")
    async def cmd_sha256(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.sha256 <text>`")
            result = hashlib.sha256(arg.encode()).hexdigest()
            await safe_edit(event, f"🔐 𝐒𝐇𝐀𝟐𝟓𝟔\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("b64")
    async def cmd_b64(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.b64 <text>`")
            result = base64.b64encode(arg.encode()).decode()
            await safe_edit(event, f"🔐 𝐁𝐚𝐬𝐞𝟔𝟒 𝐄𝐧𝐜𝐨𝐝𝐞\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("b64d")
    async def cmd_b64d(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.b64d <base64>`")
            result = base64.b64decode(arg.encode()).decode()
            await safe_edit(event, f"🔓 𝐁𝐚𝐬𝐞𝟔𝟒 𝐃𝐞𝐜𝐨𝐝𝐞\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 → `{str(e)[:40]}`")


    @register_cmd("uuid")
    async def cmd_uuid(event, _):
        try:
            result = str(uuid.uuid4())
            await safe_edit(event, f"🆔 𝐔𝐔𝐈𝐃\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("password")
    async def cmd_password(event, arg):
        try:
            try: length = max(8, min(int(arg), 64)) if arg else 16
            except: length = 16
            chars = string.ascii_letters + string.digits + "!@#$%^&*()_+-=[]{}|"
            pwd = "".join(random.choice(chars) for _ in range(length))
            await safe_edit(event, f"🔑 𝐏𝐚𝐬𝐬𝐰𝐨𝐫𝐝 ({length} chars)\n━━━━━━━━━━━━━━━\n`{pwd}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    # ─── TIME TOOLS ───
    @register_cmd("time")
    async def cmd_time(event, _):
        try:
            now = datetime.now()
            await safe_edit(event, f"⏰ 𝐓𝐢𝐦𝐞\n━━━━━━━━━━━━━━━\n🕐 `{now.strftime('%H:%M:%S')}`\n📅 `{now.strftime('%d/%m/%Y')}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("date")
    async def cmd_date(event, _):
        try:
            now = datetime.now()
            days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
            day = days[now.weekday()]
            await safe_edit(event, f"📅 𝐃𝐚𝐭𝐞\n━━━━━━━━━━━━━━━\n📆 `{now.strftime('%d %B %Y')}`\n📌 `{day}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("uptime")
    async def cmd_uptime(event, _):
        try:
            uptime = int(time.time() - START_TIME)
            hours = uptime // 3600
            minutes = (uptime % 3600) // 60
            seconds = uptime % 60
            await safe_edit(event, f"⏱️ 𝐔𝐩𝐭𝐢𝐦𝐞\n━━━━━━━━━━━━━━━\n`{hours}h {minutes}m {seconds}s`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    # ─── MATH TOOLS ───
    @register_cmd("random")
    async def cmd_random(event, arg):
        try:
            parts = (arg or "").strip().split()
            try:
                mn = int(parts[0]) if len(parts) > 0 else 1
                mx = int(parts[1]) if len(parts) > 1 else 100
            except: mn, mx = 1, 100
            if mn > mx: mn, mx = mx, mn
            result = random.randint(mn, mx)
            await safe_edit(event, f"🎲 𝐑𝐚𝐧𝐝𝐨𝐦 [{mn}, {mx}]\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("tempconv")
    async def cmd_tempconv(event, arg):
        try:
            parts = (arg or "").strip().split()
            if len(parts) < 2: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.tempconv C/F <value>`")
            mode = parts[0].upper()
            val = float(parts[1])
            if mode == "C":
                result = f"{val}°C = {(val * 9/5) + 32:.2f}°F"
            elif mode == "F":
                result = f"{val}°F = {(val - 32) * 5/9:.2f}°C"
            else:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 𝐂 𝐨𝐫 𝐅")
            await safe_edit(event, f"🌡️ 𝐓𝐞𝐦𝐩 𝐂𝐨𝐧𝐯𝐞𝐫𝐭\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    # ─── USER TOOLS ───
    @register_cmd("id")
    async def cmd_id(event, arg):
        try:
            if event.is_reply:
                r = await event.get_reply_message()
                uid = r.sender_id if r else event.sender_id
            else:
                uid = event.sender_id
            chat = event.chat_id
            await safe_edit(event, f"🆔 𝐈𝐃 𝐈𝐧𝐟𝐨\n━━━━━━━━━━━━━━━\n👤 𝐔𝐬𝐞𝐫 → `{uid}`\n💬 𝐂𝐡𝐚𝐭 → `{chat}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("chatid")
    async def cmd_chatid(event, _):
        try:
            await safe_edit(event, f"💬 𝐂𝐡𝐚𝐭 𝐈𝐃 → `{event.chat_id}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("whois")
    async def cmd_whois(event, arg):
        try:
            target = None
            if event.is_reply:
                r = await event.get_reply_message()
                if r and r.sender_id: target = r.sender_id
            elif arg:
                try:
                    ent = await bot.get_entity(arg)
                    target = ent.id
                except: return await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐔𝐬𝐞𝐫")
            else:
                target = event.sender_id
            user = await bot.get_entity(target)
            uname = f"@{user.username}" if getattr(user, 'username', None) else "None"
            premium = getattr(user, 'premium', False)
            bot_flag = getattr(user, 'bot', False)
            text = (
                "🔍 𝐖𝐇𝐎𝐈𝐒\n━━━━━━━━━━━━━━━\n"
                f"👤 𝐍𝐚𝐦𝐞 → {getattr(user, 'first_name', '')} {getattr(user, 'last_name', '') or ''}\n"
                f"🆔 𝐈𝐃 → `{user.id}`\n"
                f"🔗 𝐔𝐬𝐞𝐫 → {uname}\n"
                f"⭐ 𝐏𝐫𝐞𝐦𝐢𝐮𝐦 → `{premium}`\n"
                f"🤖 𝐁𝐨𝐭 → `{bot_flag}`"
            )
            await safe_edit(event, text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐖𝐇𝐎𝐈𝐒 → `{str(e)[:40]}`")


    @register_cmd("mention")
    async def cmd_mention(event, arg):
        try:
            if event.is_reply:
                r = await event.get_reply_message()
                if r and r.sender_id:
                    user = await bot.get_entity(r.sender_id)
                    name = getattr(user, 'first_name', 'User')
                    await safe_edit(event, f"[{name}](tg://user?id={user.id})")
                    return
            if arg:
                try:
                    user = await bot.get_entity(arg)
                    name = getattr(user, 'first_name', 'User')
                    await safe_edit(event, f"[{name}](tg://user?id={user.id})")
                    return
                except: pass
            await safe_edit(event, "❌ 𝐑𝐞𝐩𝐥𝐲 / 𝐔𝐬𝐞𝐫𝐧𝐚𝐦𝐞")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("getpp")
    async def cmd_getpp(event, arg):
        try:
            target = None
            if event.is_reply:
                r = await event.get_reply_message()
                if r and r.sender_id: target = r.sender_id
            elif arg:
                try:
                    ent = await bot.get_entity(arg)
                    target = ent.id
                except: return await safe_edit(event, "❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝")
            else:
                target = event.sender_id
            await safe_edit(event, "⚡ 𝐅𝐞𝐭𝐜𝐡𝐢𝐧𝐠 𝐏𝐏...")
            photo = await bot.download_profile_photo(target, file=bytes)
            if not photo: return await safe_edit(event, "❌ 𝐍𝐨 𝐏𝐫𝐨𝐟𝐢𝐥𝐞 𝐏𝐡𝐨𝐭𝐨")
            bio = BytesIO(photo); bio.name = "pp.jpg"
            await event.delete()
            await bot.send_file(event.chat_id, bio, caption="🖼️ 𝐏𝐫𝐨𝐟𝐢𝐥𝐞 𝐏𝐡𝐨𝐭𝐨")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐆𝐞𝐭𝐏𝐏 → `{str(e)[:40]}`")


    @register_cmd("setname")
    async def cmd_setname(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.setname <name>`")
            parts = arg.strip().split(None, 1)
            fname = parts[0][:64]
            lname = parts[1][:64] if len(parts) > 1 else ""
            await bot(functions.account.UpdateProfileRequest(first_name=fname, last_name=lname))
            await safe_edit(event, f"✅ 𝐍𝐚𝐦𝐞 𝐒𝐞𝐭 → `{fname} {lname}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐞𝐭𝐍𝐚𝐦𝐞 → `{str(e)[:40]}`")


    @register_cmd("setbio")
    async def cmd_setbio(event, arg):
        try:
            bio = (arg or "")[:70]
            await bot(functions.account.UpdateProfileRequest(about=bio))
            await safe_edit(event, f"✅ 𝐁𝐢𝐨 𝐒𝐞𝐭 → `{bio}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐞𝐭𝐁𝐢𝐨 → `{str(e)[:40]}`")


    @register_cmd("setpp", needs_reply=True)
    async def cmd_setpp(event, _):
        try:
            reply = await event.get_reply_message()
            if not reply or not reply.media:
                return await safe_edit(event, "❌ 𝐑𝐞𝐩𝐥𝐲 𝐭𝐨 𝐚𝐧 𝐢𝐦𝐚𝐠𝐞")
            file = await reply.download_media(file=bytes)
            if not file: return await safe_edit(event, "❌ 𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝 𝐅𝐚𝐢𝐥")
            await bot(functions.photos.UploadProfilePhotoRequest(
                file=await bot.upload_file(BytesIO(file))
            ))
            await safe_edit(event, "✅ 𝐏𝐫𝐨𝐟𝐢𝐥𝐞 𝐏𝐡𝐨𝐭𝐨 𝐒𝐞𝐭")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐞𝐭𝐏𝐏 → `{str(e)[:40]}`")


    # ─── GROUP MOD TOOLS ───
    @register_cmd("groupinfo")
    async def cmd_groupinfo(event, _):
        try:
            if not event.is_group:
                return await safe_edit(event, "⚠️ 𝐆𝐫𝐨𝐮𝐩 𝐎𝐧𝐥𝐲")
            chat = await bot.get_entity(event.chat_id)
            name = getattr(chat, 'title', 'Unknown')
            count = "Unknown"
            try:
                participants = await bot.get_participants(event.chat_id, limit=0)
                count = participants.total
            except: pass
            username = f"@{chat.username}" if getattr(chat, 'username', None) else "Private"
            text = (
                "ℹ️ 𝐆𝐫𝐨𝐮𝐩 𝐈𝐧𝐟𝐨\n━━━━━━━━━━━━━━━\n"
                f"📛 𝐍𝐚𝐦𝐞 → `{name}`\n"
                f"🆔 𝐈𝐃 → `{event.chat_id}`\n"
                f"👥 𝐌𝐞𝐦𝐛𝐞𝐫𝐬 → `{count}`\n"
                f"🔗 𝐔𝐬𝐞𝐫 → {username}"
            )
            await safe_edit(event, text)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐆𝐫𝐨𝐮𝐩𝐈𝐧𝐟𝐨 → `{str(e)[:40]}`")


    @register_cmd("membercount")
    async def cmd_membercount(event, _):
        try:
            participants = await bot.get_participants(event.chat_id, limit=0)
            await safe_edit(event, f"👥 𝐌𝐞𝐦𝐛𝐞𝐫𝐬 → `{participants.total}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐌𝐞𝐦𝐛𝐞𝐫𝐂𝐨𝐮𝐧𝐭 → `{str(e)[:40]}`")


    @register_cmd("invitelink")
    async def cmd_invitelink(event, _):
        try:
            if not event.is_group:
                return await safe_edit(event, "⚠️ 𝐆𝐫𝐨𝐮𝐩 𝐎𝐧𝐥𝐲")
            try:
                result = await bot(functions.messages.ExportChatInviteRequest(peer=event.chat_id))
                link = result.link
            except:
                try:
                    result = await bot(functions.channels.ExportInviteRequest(channel=event.chat_id))
                    link = result.link
                except: return await safe_edit(event, "❌ 𝐂𝐚𝐧𝐧𝐨𝐭 𝐆𝐞𝐭 𝐋𝐢𝐧𝐤")
            await safe_edit(event, f"🔗 𝐈𝐧𝐯𝐢𝐭𝐞 𝐋𝐢𝐧𝐤\n━━━━━━━━━━━━━━━\n`{link}`")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐈𝐧𝐯𝐢𝐭𝐞𝐋𝐢𝐧𝐤 → `{str(e)[:40]}`")


    @register_cmd("ban", needs_reply=True, group_only=True)
    async def cmd_ban(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets: return await safe_edit(event, "❌ 𝐍𝐨 𝐓𝐚𝐫𝐠𝐞𝐭")
            banned, failed = [], []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                try:
                    await bot(functions.channels.EditBannedRequest(
                        channel=event.chat_id, participant=uid,
                        banned_rights=types.ChatBannedRights(until_date=None, view_messages=True)
                    ))
                    banned.append(str(uid))
                except: failed.append(str(uid))
            parts = []
            if banned: parts.append(f"🔨 𝐁𝐚𝐧𝐧𝐞𝐝 → `{', '.join(banned)}`")
            if failed: parts.append(f"⚠️ 𝐅𝐚𝐢𝐥𝐞𝐝 → `{', '.join(failed)}`")
            await safe_edit(event, "\n".join(parts) or "❌ 𝐍𝐨 𝐀𝐜𝐭𝐢𝐨𝐧")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐁𝐚𝐧 → `{str(e)[:40]}`")


    @register_cmd("unban", needs_reply=True, group_only=True)
    async def cmd_unban(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets: return await safe_edit(event, "❌ 𝐍𝐨 𝐓𝐚𝐫𝐠𝐞𝐭")
            unbanned, failed = [], []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                try:
                    await bot(functions.channels.EditBannedRequest(
                        channel=event.chat_id, participant=uid,
                        banned_rights=types.ChatBannedRights(until_date=None)
                    ))
                    unbanned.append(str(uid))
                except: failed.append(str(uid))
            parts = []
            if unbanned: parts.append(f"✅ 𝐔𝐧𝐛𝐚𝐧𝐧𝐞𝐝 → `{', '.join(unbanned)}`")
            if failed: parts.append(f"⚠️ 𝐅𝐚𝐢𝐥𝐞𝐝 → `{', '.join(failed)}`")
            await safe_edit(event, "\n".join(parts) or "❌ 𝐍𝐨 𝐀𝐜𝐭𝐢𝐨𝐧")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐔𝐧𝐛𝐚𝐧 → `{str(e)[:40]}`")


    @register_cmd("kick", needs_reply=True, group_only=True)
    async def cmd_kick(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets: return await safe_edit(event, "❌ 𝐍𝐨 𝐓𝐚𝐫𝐠𝐞𝐭")
            kicked, failed = [], []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                try: await bot.kick_participant(event.chat_id, uid); kicked.append(str(uid))
                except: failed.append(str(uid))
            parts = []
            if kicked: parts.append(f"👞 𝐊𝐢𝐜𝐤𝐞𝐝 → `{', '.join(kicked)}`")
            if failed: parts.append(f"⚠️ 𝐅𝐚𝐢𝐥𝐞𝐝 → `{', '.join(failed)}`")
            await safe_edit(event, "\n".join(parts) or "❌ 𝐍𝐨 𝐀𝐜𝐭𝐢𝐨𝐧")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐊𝐢𝐜𝐤 → `{str(e)[:40]}`")


    @register_cmd("promote", needs_reply=True, group_only=True)
    async def cmd_promote(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets: return await safe_edit(event, "❌ 𝐍𝐨 𝐓𝐚𝐫𝐠𝐞𝐭")
            promoted, failed = [], []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                try:
                    await bot(functions.channels.EditAdminRequest(
                        channel=event.chat_id, user_id=uid,
                        admin_rights=types.ChatAdminRights(
                            change_info=True, delete_messages=True, ban_users=True,
                            invite_users=True, pin_messages=True, manage_call=True
                        ), rank="Admin"
                    ))
                    promoted.append(str(uid))
                except: failed.append(str(uid))
            parts = []
            if promoted: parts.append(f"⭐ 𝐏𝐫𝐨𝐦𝐨𝐭𝐞𝐝 → `{', '.join(promoted)}`")
            if failed: parts.append(f"⚠️ 𝐅𝐚𝐢𝐥𝐞𝐝 → `{', '.join(failed)}`")
            await safe_edit(event, "\n".join(parts) or "❌ 𝐍𝐨 𝐀𝐜𝐭𝐢𝐨𝐧")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐏𝐫𝐨𝐦𝐨𝐭𝐞 → `{str(e)[:40]}`")


    @register_cmd("demote", needs_reply=True, group_only=True)
    async def cmd_demote(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets: return await safe_edit(event, "❌ 𝐍𝐨 𝐓𝐚𝐫𝐠𝐞𝐭")
            demoted, failed = [], []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                try:
                    await bot(functions.channels.EditAdminRequest(
                        channel=event.chat_id, user_id=uid,
                        admin_rights=types.ChatAdminRights(), rank=""
                    ))
                    demoted.append(str(uid))
                except: failed.append(str(uid))
            parts = []
            if demoted: parts.append(f"⬇️ 𝐃𝐞𝐦𝐨𝐭𝐞𝐝 → `{', '.join(demoted)}`")
            if failed: parts.append(f"⚠️ 𝐅𝐚𝐢𝐥𝐞𝐝 → `{', '.join(failed)}`")
            await safe_edit(event, "\n".join(parts) or "❌ 𝐍𝐨 𝐀𝐜𝐭𝐢𝐨𝐧")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐃𝐞𝐦𝐨𝐭𝐞 → `{str(e)[:40]}`")


    @register_cmd("warn", needs_reply=True)
    async def cmd_warn(event, arg):
        try:
            targets = await get_targets(event, arg)
            if not targets: return await safe_edit(event, "❌ 𝐍𝐨 𝐓𝐚𝐫𝐠𝐞𝐭")
            results = []
            for uid in targets:
                try: uid = int(uid)
                except: continue
                warns[uid] = warns.get(uid, 0) + 1
                results.append(f"`{uid}` → ⚠️ `{warns[uid]}` warnings")
            save_warns()
            await safe_edit(event, "⚠️ 𝐖𝐀𝐑𝐍\n━━━━━━━━━━━━━━━\n" + "\n".join(results))
        except Exception as e:
            await safe_edit(event, f"❌ 𝐖𝐚𝐫𝐧 → `{str(e)[:40]}`")


    @register_cmd("warnlist")
    async def cmd_warnlist(event, _):
        try:
            if not warns: return await safe_edit(event, "⚠️ 𝐍𝐨 𝐖𝐚𝐫𝐧𝐬")
            lines = [f"• `{uid}` → `{count}` warns" for uid, count in sorted(warns.items())]
            await safe_edit(event, "⚠️ 𝐖𝐀𝐑𝐍 𝐋𝐈𝐒𝐓\n━━━━━━━━━━━━━━━\n" + "\n".join(lines))
        except Exception as e:
            await safe_edit(event, f"❌ 𝐖𝐚𝐫𝐧𝐋𝐢𝐬𝐭 → `{str(e)[:40]}`")


    @register_cmd("clearwarn")
    async def cmd_clearwarn(event, arg):
        try:
            targets = await get_targets(event, arg)
            if targets:
                for uid in targets: warns.pop(uid, None)
                await safe_edit(event, f"✅ 𝐖𝐚𝐫𝐧𝐬 𝐂𝐥𝐞𝐚𝐫𝐞𝐝 → `{len(targets)}` users")
            else:
                warns.clear()
                await safe_edit(event, "✅ 𝐀𝐥𝐥 𝐖𝐚𝐫𝐧𝐬 𝐂𝐥𝐞𝐚𝐫𝐞𝐝")
            save_warns()
        except Exception as e:
            await safe_edit(event, f"❌ 𝐂𝐥𝐞𝐚𝐫𝐖𝐚𝐫𝐧 → `{str(e)[:40]}`")


    @register_cmd("pin", needs_reply=True, group_only=True)
    async def cmd_pin(event, _):
        try:
            reply = await event.get_reply_message()
            if not reply: return await safe_edit(event, "❌ 𝐑𝐞𝐩𝐥𝐲 𝐭𝐨 𝐩𝐢𝐧")
            await bot.pin_message(event.chat_id, reply.id)
            await safe_edit(event, "📌 𝐌𝐞𝐬𝐬𝐚𝐠𝐞 𝐏𝐢𝐧𝐧𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐏𝐢𝐧 → `{str(e)[:40]}`")


    @register_cmd("unpin", group_only=True)
    async def cmd_unpin(event, _):
        try:
            await bot(functions.messages.UnpinAllMessagesRequest(peer=event.chat_id))
            await safe_edit(event, "📌 𝐀𝐥𝐥 𝐌𝐬𝐠𝐬 𝐔𝐧𝐩𝐢𝐧𝐧𝐞𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐔𝐧𝐩𝐢𝐧 → `{str(e)[:40]}`")


    # ─── FUN COMMANDS ───
    @register_cmd("joke")
    async def cmd_joke(event, _):
        try:
            j = random.choice(joke_list)
            await safe_edit(event, f"😂 𝐉𝐎𝐊𝐄\n━━━━━━━━━━━━━━━\n{j}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("riddle")
    async def cmd_riddle(event, _):
        try:
            r = random.choice(riddle_list)
            await safe_edit(event, f"🤔 𝐑𝐈𝐃𝐃𝐋𝐄\n━━━━━━━━━━━━━━━\n{r}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("fact")
    async def cmd_fact(event, _):
        try:
            f = random.choice(fact_list)
            await safe_edit(event, f"🧠 𝐅𝐀𝐂𝐓\n━━━━━━━━━━━━━━━\n{f}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("quote")
    async def cmd_quote(event, _):
        try:
            q = random.choice(quote_list)
            await safe_edit(event, f"💭 𝐐𝐔𝐎𝐓𝐄\n━━━━━━━━━━━━━━━\n{q}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("truth")
    async def cmd_truth(event, _):
        try:
            t = random.choice(truth_list)
            await safe_edit(event, f"🤥 𝐓𝐑𝐔𝐓𝐇\n━━━━━━━━━━━━━━━\n{t}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("dare")
    async def cmd_dare(event, _):
        try:
            d = random.choice(dare_list)
            await safe_edit(event, f"😈 𝐃𝐀𝐑𝐄\n━━━━━━━━━━━━━━━\n{d}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("pickup")
    async def cmd_pickup(event, _):
        try:
            p = random.choice(pickup_list)
            await safe_edit(event, f"💘 𝐏𝐈𝐂𝐊𝐔𝐏 𝐋𝐈𝐍𝐄\n━━━━━━━━━━━━━━━\n{p}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("compliment")
    async def cmd_compliment(event, _):
        try:
            c = random.choice(compliment_list)
            await safe_edit(event, f"🌟 𝐂𝐎𝐌𝐏𝐋𝐈𝐌𝐄𝐍𝐓\n━━━━━━━━━━━━━━━\n{c}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("roastme")
    async def cmd_roastme(event, _):
        try:
            r = random.choice(roast_list)
            await safe_edit(event, f"🔥 𝐑𝐎𝐀𝐒𝐓 𝐘𝐎𝐔𝐑𝐒𝐄𝐋𝐅\n━━━━━━━━━━━━━━━\n{r}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("8ball")
    async def cmd_8ball(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.8ball <question>`")
            answers = [
                "🟢 𝐘𝐞𝐬, definitely!","🟢 𝐁𝐞𝐭 𝐨𝐧 𝐢𝐭!","🟢 𝐌𝐨𝐬𝐭 𝐥𝐢𝐤𝐞𝐥𝐲!",
                "🟡 𝐂𝐚𝐧𝐧𝐨𝐭 𝐩𝐫𝐞𝐝𝐢𝐜𝐭 𝐧𝐨𝐰","🟡 𝐀𝐬𝐤 𝐚𝐠𝐚𝐢𝐧 𝐥𝐚𝐭𝐞𝐫","🟡 𝐂𝐨𝐧𝐜𝐞𝐧𝐭𝐫𝐚𝐭𝐞 𝐚𝐧𝐝 𝐚𝐬𝐤",
                "🔴 𝐃𝐨𝐧'𝐭 𝐜𝐨𝐮𝐧𝐭 𝐨𝐧 𝐢𝐭","🔴 𝐕𝐞𝐫𝐲 𝐝𝐨𝐮𝐛𝐭𝐟𝐮𝐥","🔴 𝐎𝐮𝐭𝐥𝐨𝐨𝐤 𝐧𝐨𝐭 𝐠𝐨𝐨𝐝",
            ]
            ans = random.choice(answers)
            await safe_edit(event, f"🎱 𝐌𝐀𝐆𝐈𝐂 𝟖-𝐁𝐀𝐋𝐋\n━━━━━━━━━━━━━━━\n❓ {arg}\n\n{ans}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("rps")
    async def cmd_rps(event, arg):
        try:
            choices = {"r": "🪨 𝐑𝐨𝐜𝐤", "p": "📄 𝐏𝐚𝐩𝐞𝐫", "s": "✂️ 𝐒𝐜𝐢𝐬𝐬𝐨𝐫𝐬"}
            wins = {"r": "s", "p": "r", "s": "p"}
            if not arg or arg.lower() not in choices:
                return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.rps r/p/s`")
            user_choice = arg.lower()
            bot_choice = random.choice(list(choices.keys()))
            if user_choice == bot_choice: result = "🤝 𝐃𝐫𝐚𝐰!"
            elif wins[user_choice] == bot_choice: result = "🏆 𝐘𝐨𝐮 𝐖𝐢𝐧!"
            else: result = "😈 𝐁𝐨𝐭 𝐖𝐢𝐧𝐬!"
            text = f"✂️🪨📄 𝐑𝐏𝐒\n━━━━━━━━━━━━━━━\n👤 𝐘𝐨𝐮 → {choices[user_choice]}\n🤖 𝐁𝐨𝐭 → {choices[bot_choice]}\n\n{result}"
            if event.out: await safe_edit(event, text)
            else: await event.reply(text)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("choose")
    async def cmd_choose(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.choose a|b|c`")
            opts = [o.strip() for o in arg.split("|") if o.strip()]
            if not opts: return await safe_edit(event, "❌ 𝐍𝐨 𝐎𝐩𝐭𝐢𝐨𝐧𝐬")
            chosen = random.choice(opts)
            await safe_edit(event, f"🎯 𝐂𝐇𝐎𝐈𝐂𝐄\n━━━━━━━━━━━━━━━\n🏆 `{chosen}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    # ─── MESSAGE TOOLS ───
    @register_cmd("del", needs_reply=True)
    async def cmd_del(event, _):
        try:
            reply = await event.get_reply_message()
            if reply:
                await reply.delete()
            await event.delete()
        except Exception as e:
            await safe_edit(event, f"❌ 𝐃𝐞𝐥 → `{str(e)[:40]}`")


    @register_cmd("say")
    async def cmd_say(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ 𝐔𝐬𝐞 → `.say <text>`")
            await event.delete()
            await bot.send_message(event.chat_id, arg)
        except Exception as e:
            await safe_edit(event, f"❌ 𝐒𝐚𝐲 → `{str(e)[:40]}`")


    @register_cmd("react")
    async def cmd_react(event, arg):
        try:
            if event.is_reply:
                r = await event.get_reply_message()
                emoji = arg.strip() if arg else "❤️"
                await bot(functions.messages.SendReactionRequest(
                    peer=event.chat_id, msg_id=r.id,
                    reaction=[types.ReactionEmoji(emoticon=emoji)]
                ))
                await safe_edit(event, f"✅ 𝐑𝐞𝐚𝐜𝐭𝐞𝐝 {emoji}")
            else:
                await safe_edit(event, "❌ 𝐑𝐞𝐩𝐥𝐲 𝐭𝐨 𝐚 𝐦𝐞𝐬𝐬𝐚𝐠𝐞")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐑𝐞𝐚𝐜𝐭 → `{str(e)[:40]}`")


    @register_cmd("read")
    async def cmd_read(event, _):
        try:
            await bot.send_read_acknowledge(event.chat_id)
            await safe_edit(event, "✅ 𝐌𝐬𝐠𝐬 𝐌𝐚𝐫𝐤𝐞𝐝 𝐀𝐬 𝐑𝐞𝐚𝐝")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐑𝐞𝐚𝐝 → `{str(e)[:40]}`")


    @register_cmd("typing")
    async def cmd_typing(event, arg):
        try:
            try: secs = min(int(arg), 10) if arg else 3
            except: secs = 3
            await safe_edit(event, f"⌨️ 𝐓𝐲𝐩𝐢𝐧𝐠 𝐟𝐨𝐫 `{secs}s`...")
            async with bot.action(event.chat_id, 'typing'):
                await asyncio.sleep(secs)
            await event.delete()
        except Exception as e:
            await safe_edit(event, f"❌ 𝐓𝐲𝐩𝐢𝐧𝐠 → `{str(e)[:40]}`")


    @register_cmd("online")
    async def cmd_online(event, _):
        try:
            await bot(functions.account.UpdateStatusRequest(offline=False))
            await safe_edit(event, "✅ 𝐒𝐞𝐭 𝐀𝐬 𝐎𝐧𝐥𝐢𝐧𝐞 🟢")
        except Exception as e:
            await safe_edit(event, f"❌ 𝐎𝐧𝐥𝐢𝐧𝐞 → `{str(e)[:40]}`")


    @register_cmd("myip")
    async def cmd_myip(event, _):
        try:
            await safe_edit(event, "⚡ 𝐅𝐞𝐭𝐜𝐡𝐢𝐧𝐠 𝐈𝐏...")
            try:
                ip_data = requests.get("http://ip-api.com/json/", timeout=8).json()
                ip = ip_data.get("query", "Unknown")
                country = ip_data.get("country", "Unknown")
                isp = ip_data.get("isp", "Unknown")
            except: return await safe_edit(event, "❌ 𝐅𝐞𝐭𝐜𝐡 𝐅𝐚𝐢𝐥")
            text = f"🌐 𝗠𝗬 𝗜𝗣\n━━━━━━━━━━━━━━━\n📡 `{ip}`\n🌍 `{country}`\n📍 `{isp}`"
            await safe_edit(event, text)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    # ─── EXTRA TAGDA TOOLS ───

    @register_cmd("hex")
    async def cmd_hex(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.hex <text>`")
            result = " ".join(format(ord(c), '02X') for c in arg[:100])
            await safe_edit(event, f"🔢 𝗛𝗘𝗫\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("octal")
    async def cmd_octal(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.octal <text>`")
            result = " ".join(format(ord(c), 'o') for c in arg[:100])
            await safe_edit(event, f"🔢 𝗢𝗖𝗧𝗔𝗟\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("ascii")
    async def cmd_ascii(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.ascii <text>`")
            result = " ".join(str(ord(c)) for c in arg[:100])
            await safe_edit(event, f"🔡 𝗔𝗦𝗖𝗜𝗜 𝗩𝗮𝗹𝘂𝗲𝘀\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("charcount")
    async def cmd_charcount(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.charcount <text>`")
            total = len(arg)
            letters = sum(c.isalpha() for c in arg)
            digits = sum(c.isdigit() for c in arg)
            spaces = sum(c.isspace() for c in arg)
            special = total - letters - digits - spaces
            await safe_edit(event, (
                f"📊 𝗖𝗛𝗔𝗥 𝗔𝗡𝗔𝗟𝗬𝗦𝗜𝗦\n━━━━━━━━━━━━━━━\n"
                f"📝 Total    → `{total}`\n"
                f"🔤 Letters  → `{letters}`\n"
                f"🔢 Digits   → `{digits}`\n"
                f"⬜ Spaces   → `{spaces}`\n"
                f"✨ Special  → `{special}`"
            ))
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("palindrome")
    async def cmd_palindrome(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.palindrome <text>`")
            clean = arg.lower().replace(" ", "")
            is_pal = clean == clean[::-1]
            icon = "✅" if is_pal else "❌"
            result = "Palindrome hai!" if is_pal else "Palindrome nahi hai!"
            await safe_edit(event, f"{icon} `{arg}`\n━━━━━━━━━━━━━━━\n{result}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("vowels")
    async def cmd_vowels(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.vowels <text>`")
            vs = [c for c in arg.lower() if c in 'aeiou']
            cs = [c for c in arg.lower() if c.isalpha() and c not in 'aeiou']
            await safe_edit(event, (
                f"🔤 𝗩𝗢𝗪𝗘𝗟 𝗖𝗢𝗨𝗡𝗧\n━━━━━━━━━━━━━━━\n"
                f"🅰️ Vowels    → `{len(vs)}` ({', '.join(vs[:20])})\n"
                f"🔡 Consonants → `{len(cs)}`"
            ))
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("titlecase")
    async def cmd_titlecase(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.titlecase <text>`")
            await safe_edit(event, f"📝 `{arg.title()}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("snake")
    async def cmd_snake(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.snake <text>`")
            result = "_".join(arg.lower().split())
            await safe_edit(event, f"🐍 𝘀𝗻𝗮𝗸𝗲_𝗰𝗮𝘀𝗲 → `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("shout")
    async def cmd_shout(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.shout <text>`")
            result = "  ".join(arg.upper())
            await safe_edit(event, f"📢 `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("alternating")
    async def cmd_alternating(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.alternating <text>`")
            result = "".join(c.upper() if i % 2 == 0 else c.lower() for i, c in enumerate(arg))
            await safe_edit(event, f"🔀 `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("spaceit")
    async def cmd_spaceit(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.spaceit <text>`")
            result = " ".join(arg)
            await safe_edit(event, f"↔️ `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("wordfreq")
    async def cmd_wordfreq(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.wordfreq <text>`")
            words = arg.lower().split()
            freq: Dict[str, int] = {}
            for w in words:
                freq[w] = freq.get(w, 0) + 1
            top = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:10]
            lines = "\n".join(f"  `{w}` → {n}x" for w, n in top)
            await safe_edit(event, f"📊 𝗪𝗢𝗥𝗗 𝗙𝗥𝗘𝗤𝗨𝗘𝗡𝗖𝗬\n━━━━━━━━━━━━━━━\n{lines}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("removespaces")
    async def cmd_removespaces(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.removespaces <text>`")
            await safe_edit(event, f"✂️ `{''.join(arg.split())}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("truncate")
    async def cmd_truncate(event, arg):
        try:
            parts = (arg or "").strip().split(None, 1)
            if len(parts) < 2: return await safe_edit(event, "❌ Use → `.truncate <n> <text>`")
            try: n = int(parts[0])
            except: return await safe_edit(event, "❌ Invalid number")
            text = parts[1]
            result = text[:n] + ("..." if len(text) > n else "")
            await safe_edit(event, f"✂️ `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("percentage")
    async def cmd_percentage(event, arg):
        try:
            parts = (arg or "").strip().split()
            if len(parts) < 2: return await safe_edit(event, "❌ Use → `.percentage <value> <total>`")
            val, total = float(parts[0]), float(parts[1])
            if total == 0: return await safe_edit(event, "❌ Total 0 nahi ho sakta")
            pct = (val / total) * 100
            await safe_edit(event, f"📊 𝗣𝗘𝗥𝗖𝗘𝗡𝗧𝗔𝗚𝗘\n━━━━━━━━━━━━━━━\n`{val}` of `{total}` = **{pct:.2f}%**")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("square")
    async def cmd_square(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.square <number>`")
            n = float(arg.strip())
            sq = n ** 2
            sqrt = math.sqrt(abs(n))
            await safe_edit(event, f"🔢 𝗦𝗤𝗨𝗔𝗥𝗘\n━━━━━━━━━━━━━━━\n`{n}²` = `{sq}`\n√`{abs(n)}` = `{sqrt:.4f}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("prime")
    async def cmd_prime(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.prime <number>`")
            n = int(arg.strip())
            if n < 2:
                return await safe_edit(event, f"❌ `{n}` prime nahi hai")
            is_prime = all(n % i != 0 for i in range(2, int(n**0.5)+1))
            icon = "✅" if is_prime else "❌"
            msg = "Prime hai!" if is_prime else "Prime nahi hai!"
            await safe_edit(event, f"{icon} `{n}` — {msg}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("factorial")
    async def cmd_factorial(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.factorial <n>`")
            n = int(arg.strip())
            if n < 0: return await safe_edit(event, "❌ Negative number nahi chalega")
            if n > 20: return await safe_edit(event, "❌ Max 20 tak")
            result = math.factorial(n)
            await safe_edit(event, f"🔢 `{n}!` = `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("fibonacci")
    async def cmd_fibonacci(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.fibonacci <n>`")
            n = min(int(arg.strip()), 30)
            a, b = 0, 1
            seq = []
            for _ in range(n):
                seq.append(a)
                a, b = b, a + b
            await safe_edit(event, f"🌀 𝗙𝗜𝗕𝗢𝗡𝗔𝗖𝗖𝗜 ({n} terms)\n━━━━━━━━━━━━━━━\n`{', '.join(map(str, seq))}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("bmi")
    async def cmd_bmi(event, arg):
        try:
            parts = (arg or "").strip().split()
            if len(parts) < 2: return await safe_edit(event, "❌ Use → `.bmi <weight_kg> <height_cm>`")
            weight, height_cm = float(parts[0]), float(parts[1])
            height_m = height_cm / 100
            bmi = weight / (height_m ** 2)
            if bmi < 18.5: cat = "🟡 Underweight"
            elif bmi < 25: cat = "🟢 Normal"
            elif bmi < 30: cat = "🟠 Overweight"
            else: cat = "🔴 Obese"
            await safe_edit(event, (
                f"⚖️ 𝗕𝗠𝗜 𝗖𝗔𝗟𝗖𝗨𝗟𝗔𝗧𝗢𝗥\n━━━━━━━━━━━━━━━\n"
                f"⚖️ Weight → `{weight} kg`\n"
                f"📏 Height → `{height_cm} cm`\n"
                f"📊 BMI    → **{bmi:.1f}**\n"
                f"💡 Status → {cat}"
            ))
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("age")
    async def cmd_age(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.age <DD/MM/YYYY>`")
            from datetime import date
            parts = arg.strip().split("/")
            if len(parts) != 3: return await safe_edit(event, "❌ Format: DD/MM/YYYY")
            bd = date(int(parts[2]), int(parts[1]), int(parts[0]))
            today = date.today()
            age_years = (today - bd).days // 365
            age_days = (today - bd).days
            await safe_edit(event, (
                f"🎂 𝗔𝗚𝗘 𝗖𝗔𝗟𝗖𝗨𝗟𝗔𝗧𝗢𝗥\n━━━━━━━━━━━━━━━\n"
                f"📅 DOB   → `{arg.strip()}`\n"
                f"🎂 Age   → **{age_years} years**\n"
                f"📆 Days  → `{age_days} days`"
            ))
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("coin")
    async def cmd_coin(event, _):
        try:
            result = random.choice(["🪙 HEADS", "🪙 TAILS"])
            await safe_edit(event, f"🪙 𝗖𝗢𝗜𝗡 𝗙𝗟𝗜𝗣\n━━━━━━━━━━━━━━━\n{result}!")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("lucky")
    async def cmd_lucky(event, _):
        try:
            n = random.randint(1, 100)
            if n >= 80: msg = "🎉 Bahut Lucky hai aaj!"
            elif n >= 50: msg = "😊 Thoda lucky hai!"
            elif n >= 30: msg = "😐 Average luck hai"
            else: msg = "😬 Aaj ghhar baith!"
            await safe_edit(event, f"🍀 𝗟𝗨𝗖𝗞𝗬 𝗦𝗖𝗢𝗥𝗘\n━━━━━━━━━━━━━━━\n🎯 Score → **{n}/100**\n{msg}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("roll")
    async def cmd_roll(event, arg):
        try:
            sides = int(arg.strip()) if arg and arg.strip().isdigit() else 6
            sides = max(2, min(sides, 1000))
            result = random.randint(1, sides)
            await safe_edit(event, f"🎲 𝗗𝗜𝗖𝗘 𝗥𝗢𝗟𝗟 (d{sides})\n━━━━━━━━━━━━━━━\n**{result}**")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("number")
    async def cmd_number(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.number <n>`")
            n = int(arg.strip())
            binary = bin(n)[2:]
            octal = oct(n)[2:]
            hexa = hex(n)[2:].upper()
            await safe_edit(event, (
                f"🔢 𝗡𝗨𝗠𝗕𝗘𝗥 𝗜𝗡𝗙𝗢 → `{n}`\n━━━━━━━━━━━━━━━\n"
                f"🔵 Binary  → `{binary}`\n"
                f"🟠 Octal   → `{octal}`\n"
                f"🟣 Hex     → `{hexa}`\n"
                f"📐 Squared → `{n**2}`"
            ))
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("clap")
    async def cmd_clap(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.clap <text>`")
            result = "👏".join(arg.split())
            await safe_edit(event, result)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("mock")
    async def cmd_mock(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.mock <text>`")
            result = "".join(c.upper() if i % 2 == 0 else c.lower() for i, c in enumerate(arg))
            await safe_edit(event, f"🤡 `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("strike")
    async def cmd_strike(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.strike <text>`")
            result = "~~" + arg + "~~"
            await safe_edit(event, result)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("spoiler")
    async def cmd_spoiler(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.spoiler <text>`")
            result = "||" + arg + "||"
            await safe_edit(event, result)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("mirror")
    async def cmd_mirror(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.mirror <text>`")
            result = arg + " | " + arg[::-1]
            await safe_edit(event, f"🪞 `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("emoji2text")
    async def cmd_emoji2text(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.emoji2text <text with emoji>`")
            result = arg.encode('ascii', 'ignore').decode('ascii').strip()
            if not result: result = "[Only emojis - no text]"
            await safe_edit(event, f"📝 `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("lettercount")
    async def cmd_lettercount(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.lettercount <letter> <text>`")
            parts = arg.split(None, 1)
            if len(parts) < 2: return await safe_edit(event, "❌ Use → `.lettercount <letter> <text>`")
            letter, text = parts[0], parts[1]
            count = text.lower().count(letter.lower())
            await safe_edit(event, f"🔍 `'{letter}'` appears **{count}** times in the text")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("nato")
    async def cmd_nato(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.nato <text>`")
            NATO = {
                'A':'Alpha','B':'Bravo','C':'Charlie','D':'Delta','E':'Echo',
                'F':'Foxtrot','G':'Golf','H':'Hotel','I':'India','J':'Juliet',
                'K':'Kilo','L':'Lima','M':'Mike','N':'November','O':'Oscar',
                'P':'Papa','Q':'Quebec','R':'Romeo','S':'Sierra','T':'Tango',
                'U':'Uniform','V':'Victor','W':'Whiskey','X':'X-ray','Y':'Yankee',
                'Z':'Zulu',' ':'/'
            }
            result = " - ".join(NATO.get(c.upper(), c) for c in arg[:50])
            await safe_edit(event, f"📻 𝗡𝗔𝗧𝗢 𝗔𝗟𝗣𝗛𝗔𝗕𝗘𝗧\n━━━━━━━━━━━━━━━\n{result}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("boxtext")
    async def cmd_boxtext(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.boxtext <text>`")
            lines = arg.split('\n')
            width = max(len(l) for l in lines) + 4
            top = "┌" + "─" * (width - 2) + "┐"
            bot = "└" + "─" * (width - 2) + "┘"
            mid = "\n".join(f"│ {l.ljust(width - 4)} │" for l in lines)
            await safe_edit(event, f"`{top}\n{mid}\n{bot}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("countdown")
    async def cmd_countdown(event, arg):
        try:
            if not arg or not arg.strip().isdigit():
                return await safe_edit(event, "❌ Use → `.countdown <seconds>` (max 10)")
            n = min(int(arg.strip()), 10)
            for i in range(n, 0, -1):
                await safe_edit(event, f"⏳ Countdown: **{i}**...")
                await asyncio.sleep(1)
            await safe_edit(event, "🎉 **BOOM! Time up!** 💥")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("tinytext")
    async def cmd_tinytext(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.tinytext <text>`")
            TINY = {'a':'ᵃ','b':'ᵇ','c':'ᶜ','d':'ᵈ','e':'ᵉ','f':'ᶠ','g':'ᵍ','h':'ʰ','i':'ⁱ','j':'ʲ','k':'ᵏ','l':'ˡ','m':'ᵐ','n':'ⁿ','o':'ᵒ','p':'ᵖ','q':'ᵠ','r':'ʳ','s':'ˢ','t':'ᵗ','u':'ᵘ','v':'ᵛ','w':'ʷ','x':'ˣ','y':'ʸ','z':'ᶻ',' ':' '}
            result = "".join(TINY.get(c.lower(), c) for c in arg[:200])
            await safe_edit(event, result)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("bubble")
    async def cmd_bubble(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.bubble <text>`")
            BUBBLE = {'a':'ⓐ','b':'ⓑ','c':'ⓒ','d':'ⓓ','e':'ⓔ','f':'ⓕ','g':'ⓖ','h':'ⓗ','i':'ⓘ','j':'ⓙ','k':'ⓚ','l':'ⓛ','m':'ⓜ','n':'ⓝ','o':'ⓞ','p':'ⓟ','q':'ⓠ','r':'ⓡ','s':'ⓢ','t':'ⓣ','u':'ⓤ','v':'ⓥ','w':'ⓦ','x':'ⓧ','y':'ⓨ','z':'ⓩ','A':'Ⓐ','B':'Ⓑ','C':'Ⓒ','D':'Ⓓ','E':'Ⓔ','F':'Ⓕ','G':'Ⓖ','H':'Ⓗ','I':'Ⓘ','J':'Ⓙ','K':'Ⓚ','L':'Ⓛ','M':'Ⓜ','N':'Ⓝ','O':'Ⓞ','P':'Ⓟ','Q':'Ⓠ','R':'Ⓡ','S':'Ⓢ','T':'Ⓣ','U':'Ⓤ','V':'Ⓥ','W':'Ⓦ','X':'Ⓧ','Y':'Ⓨ','Z':'Ⓩ',' ':' ','0':'⓪','1':'①','2':'②','3':'③','4':'④','5':'⑤','6':'⑥','7':'⑦','8':'⑧','9':'⑨'}
            result = "".join(BUBBLE.get(c, c) for c in arg[:200])
            await safe_edit(event, result)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("square_text")
    async def cmd_square_text(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.square_text <text>`")
            SQ = {'a':'🅐','b':'🅑','c':'🅒','d':'🅓','e':'🅔','f':'🅕','g':'🅖','h':'🅗','i':'🅘','j':'🅙','k':'🅚','l':'🅛','m':'🅜','n':'🅝','o':'🅞','p':'🅟','q':'🅠','r':'🅡','s':'🅢','t':'🅣','u':'🅤','v':'🅥','w':'🅦','x':'🅧','y':'🅨','z':'🅩',' ':' '}
            result = "".join(SQ.get(c.lower(), c) for c in arg[:200])
            await safe_edit(event, result)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("encrypt")
    async def cmd_encrypt(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.encrypt <text>`")
            encoded = base64.b64encode(arg[:500].encode()).decode()
            rev = encoded[::-1]
            final = base64.b64encode(rev.encode()).decode()
            await safe_edit(event, f"🔒 𝗘𝗡𝗖𝗥𝗬𝗣𝗧𝗘𝗗\n━━━━━━━━━━━━━━━\n`{final}`\n\n💡 Use `.decrypt` to decode")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("decrypt")
    async def cmd_decrypt(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.decrypt <encrypted text>`")
            step1 = base64.b64decode(arg.strip().encode()).decode()
            step2 = step1[::-1]
            final = base64.b64decode(step2.encode()).decode()
            await safe_edit(event, f"🔓 𝗗𝗘𝗖𝗥𝗬𝗣𝗧𝗘𝗗\n━━━━━━━━━━━━━━━\n{final}")
        except Exception as e:
            await safe_edit(event, f"❌ 𝗜𝗻𝘃𝗮𝗹𝗶𝗱 𝗲𝗻𝗰𝗿𝘆𝗽𝘁𝗲𝗱 𝘁𝗲𝘅𝘁")


    @register_cmd("sha1")
    async def cmd_sha1(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.sha1 <text>`")
            result = hashlib.sha1(arg.encode()).hexdigest()
            await safe_edit(event, f"🔐 𝗦𝗛𝗔𝟭\n━━━━━━━━━━━━━━━\n`{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("sha512")
    async def cmd_sha512(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.sha512 <text>`")
            result = hashlib.sha512(arg.encode()).hexdigest()
            await safe_edit(event, f"🔐 𝗦𝗛𝗔𝟱𝟭𝟮\n━━━━━━━━━━━━━━━\n`{result[:64]}...`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("charinfo")
    async def cmd_charinfo(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.charinfo <char>`")
            c = arg[0]
            import unicodedata
            name = unicodedata.name(c, "Unknown")
            cp = format(ord(c), '04X')
            cat = unicodedata.category(c)
            await safe_edit(event, (
                f"🔤 𝗖𝗛𝗔𝗥 𝗜𝗡𝗙𝗢: `{c}`\n━━━━━━━━━━━━━━━\n"
                f"📛 Name     → {name}\n"
                f"🔢 CodePoint→ U+{cp}\n"
                f"📂 Category → {cat}\n"
                f"🔢 ASCII    → {ord(c)}"
            ))
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("timer")
    async def cmd_timer(event, arg):
        try:
            if not arg or not arg.strip().isdigit():
                return await safe_edit(event, "❌ Use → `.timer <seconds>` (max 60)")
            n = min(int(arg.strip()), 60)
            await safe_edit(event, f"⏱️ Timer started: **{n} seconds**")
            await asyncio.sleep(n)
            await safe_edit(event, f"✅ **Timer Done!** ⏰ ({n}s)")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("typetest")
    async def cmd_typetest(event, _):
        try:
            words = ["python", "telegram", "userbot", "dev", "coding", "fire", "speed", "attack", "legend", "ultra"]
            test_word = random.choice(words)
            await safe_edit(event, f"⌨️ 𝗧𝗬𝗣𝗘 𝗧𝗘𝗦𝗧\n━━━━━━━━━━━━━━━\nType this word:\n**`{test_word}`**\n\n⏱️ Reply to continue")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("sysinfo")
    async def cmd_sysinfo(event, _):
        try:
            import platform
            uptime_secs = int(time.time() - START_TIME)
            hrs = uptime_secs // 3600
            mins = (uptime_secs % 3600) // 60
            secs = uptime_secs % 60
            py_ver = platform.python_version()
            sys_name = platform.system()
            cmd_count = len(commands)
            await safe_edit(event, (
                f"🖥️ 𝗦𝗬𝗦𝗧𝗘𝗠 𝗜𝗡𝗙𝗢\n━━━━━━━━━━━━━━━\n"
                f"🐍 Python   → `{py_ver}`\n"
                f"💻 System   → `{sys_name}`\n"
                f"⏱️ Uptime   → `{hrs}h {mins}m {secs}s`\n"
                f"📦 Commands → `{cmd_count}`\n"
                f"⚡ Bot      → 𝗗𝗘𝗩 𝗩𝟯"
            ))
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("table")
    async def cmd_table(event, arg):
        try:
            if not arg or not arg.strip().isdigit():
                return await safe_edit(event, "❌ Use → `.table <number>` (max 20)")
            n = min(int(arg.strip()), 20)
            lines = "\n".join(f"`{n} × {i:2} = {n*i}`" for i in range(1, 13))
            await safe_edit(event, f"📊 𝗧𝗔𝗕𝗟𝗘 𝗢𝗙 {n}\n━━━━━━━━━━━━━━━\n{lines}")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("roman")
    async def cmd_roman(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.roman <number>` (1-3999)")
            n = int(arg.strip())
            if not 1 <= n <= 3999: return await safe_edit(event, "❌ Range: 1 to 3999")
            val = [1000,900,500,400,100,90,50,40,10,9,5,4,1]
            syms = ['M','CM','D','CD','C','XC','L','XL','X','IX','V','IV','I']
            result = ""
            for i, v in enumerate(val):
                while n >= v:
                    result += syms[i]
                    n -= v
            await safe_edit(event, f"🏛️ `{arg.strip()}` → **{result}**")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("randname")
    async def cmd_randname(event, _):
        try:
            first = ["Arjun","Rahul","Rohan","Dev","Kabir","Veer","Aarav","Shiv","Karan","Aditya",
                     "Anjali","Priya","Neha","Nisha","Riya","Sana","Meera","Pooja","Divya","Tara"]
            last = ["Sharma","Kumar","Singh","Verma","Gupta","Patel","Shah","Joshi","Rao","Nair"]
            name = f"{random.choice(first)} {random.choice(last)}"
            await safe_edit(event, f"👤 𝗥𝗔𝗡𝗗𝗢𝗠 𝗡𝗔𝗠𝗘\n━━━━━━━━━━━━━━━\n**{name}**")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("randcolor")
    async def cmd_randcolor(event, _):
        try:
            r, g, b = random.randint(0,255), random.randint(0,255), random.randint(0,255)
            hex_code = f"#{r:02X}{g:02X}{b:02X}"
            await safe_edit(event, (
                f"🎨 𝗥𝗔𝗡𝗗𝗢𝗠 𝗖𝗢𝗟𝗢𝗥\n━━━━━━━━━━━━━━━\n"
                f"🔴 R → `{r}`\n🟢 G → `{g}`\n🔵 B → `{b}`\n"
                f"🎨 HEX → **`{hex_code}`**"
            ))
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    @register_cmd("flip_text")
    async def cmd_flip_text(event, arg):
        try:
            if not arg: return await safe_edit(event, "❌ Use → `.flip_text <text>`")
            FLIP = {'a':'ɐ','b':'q','c':'ɔ','d':'p','e':'ǝ','f':'ɟ','g':'ƃ','h':'ɥ','i':'ᴉ','j':'ɾ','k':'ʞ','l':'l','m':'ɯ','n':'u','o':'o','p':'d','q':'b','r':'ɹ','s':'s','t':'ʇ','u':'n','v':'ʌ','w':'ʍ','x':'x','y':'ʎ','z':'z',' ':' '}
            result = "".join(FLIP.get(c.lower(), c) for c in arg[:200])[::-1]
            await safe_edit(event, f"🙃 `{result}`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")


    # ────────────────────────────────────────────────
    #                   AUTO HANDLERS
    # ────────────────────────────────────────────────
    @bot.on(events.NewMessage)
    async def auto_handler(event):
        if event.out: return
        _sync_shared_configs()
        sender = event.sender_id
        chat = event.chat_id
        if not sender: return
        if _is_owner_sender(sender): return

        # 🔔 KEYWORD ALERT — har message mein keyword check karo
        if kalert_keywords:
            _raw_kw = (event.raw_text or "").lower()
            for _kw in list(kalert_keywords):
                if _kw in _raw_kw:
                    try:
                        await bot.send_message(
                            "me",
                            f"🔔 **Keyword Alert**: `{_kw}`\n"
                            f"💬 Chat: `{chat}`\n"
                            f"👤 From: `{sender}`\n"
                            f"📝 Msg: {event.raw_text[:300]}"
                        )
                    except: pass
                    break

        # 👻 SHADOW BAN — silently delete, victim ko pata nahi chalta
        if sender in stealth_muted:
            try: await event.delete()
            except: pass
            return

        # SELF PROTECTION — auto-delete messages from anyone in ENEMY_IDS
        if sender in ENEMY_IDS:
            try: await event.delete()
            except: pass
            return

        # ── FULL PROTECT — koi bhi userbot command owner pe target kare → block ──
        if full_protect or shield_all:
            raw = (event.raw_text or "").strip()
            # Common userbot command prefixes
            _userbot_cmds = (
                ".mute",".gmute",".ban",".kick",".raid",".attack",".roast",
                ".diss",".war",".savage",".ultra",".godwar",".combo",".troll",
                ".shame",".fire",".devil",".karma",".ghost",".legend",".doom",
                ".reply",".replygod",".flag",".hrr",".rr",".spray",".rspam",
                ".countdown",".spam",".multispray",".watchspam",".lock",
                ".warn",".purge",".pin",".promote",".demote",".add",".addbot",
            )
            is_cmd = any(raw.lower().startswith(c) for c in _userbot_cmds)
            if is_cmd:
                targeted = False
                if shield_all:
                    # Delete ALL userbot-style commands from others everywhere
                    targeted = True
                elif full_protect:
                    # Only delete if the command is replying to owner's message
                    if event.reply_to_msg_id:
                        try:
                            replied = await event.get_reply_message()
                            if replied and _is_owner_sender(replied.sender_id):
                                targeted = True
                        except: pass
                if targeted:
                    try: await event.delete()
                    except: pass
                    if auto_retaliate:
                        ENEMY_IDS.add(sender)
                        global_muted.add(sender)
                    return

        # Mute engine
        if sender in global_muted or sender in muted_users:
            try: await event.delete()
            except: pass
            return

        # WatchSpam engine
        ws_key = (chat, sender)
        if ws_key in watch_spam:
            now = time.time()
            entry = watch_spam[ws_key]
            entry["times"] = [t for t in entry["times"] if now - t < entry["seconds"]]
            entry["times"].append(now)
            if len(entry["times"]) > entry["limit"]:
                try: await event.delete()
                except: pass
                return

        # Group lock
        if chat in group_locks:
            if not is_admin(sender):
                try: await event.delete()
                except: pass
                return

        try:
            # Original raids
            if sender in reply_users:
                try: await event.reply(random.choice(reply_list))
                except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                except: pass

            if sender in replygod_users:
                try:
                    for _ in range(3):
                        await event.reply(random.choice(reply_texts))
                        await asyncio.sleep(0.1)
                except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                except: pass

            if sender in flag_users:
                try: await event.reply(random.choice(flag_texts))
                except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                except: pass

            if sender in hrr_users:
                try: await event.reply(random.choice(heart_replies))
                except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                except: pass

            if sender in rr_users:
                try:
                    msg = await event.reply(random.choice(fun_texts))
                    try:
                        await bot(functions.messages.SendReactionRequest(
                            peer=chat, msg_id=msg.id,
                            reaction=[types.ReactionEmoji(emoticon="🤣")]
                        ))
                    except: pass
                except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                except: pass

            # NEW raids — all 16 types
            new_raids = [
                (attack_users, attack_list),
                (roast_users, roast_list),
                (diss_users, diss_list),
                (war_users, war_list),
                (savage_users, savage_list),
                (ultra_users, ultra_list),
                (godwar_users, godwar_list),
                (combo_users, combo_list),
                (troll_users, troll_list),
                (shame_users, shame_list),
                (fire_users, fire_list),
                (devil_users, devil_list),
                (karma_users, karma_list),
                (ghost_users, ghost_list),
                (legend_users, legend_list),
                (doom_users, doom_list),
            ]
            for user_set, text_list in new_raids:
                if sender in user_set:
                    try: await event.reply(random.choice(text_list))
                    except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                    except: pass

            # Limited count raid
            if sender in replydev_users:
                try:
                    data = replydev_users.get(sender)
                    if data:
                        count = int(data.get("count", 0))
                        text = data.get("text", "")
                        if count > 0:
                            await event.reply(text)
                            data["count"] = count - 1
                        else:
                            replydev_users.pop(sender, None)
                except FloodWaitError as fw: await asyncio.sleep(fw.seconds)
                except: pass

            # Reply + Spam combo
            if sender in rspam_users:
                try:
                    data = rspam_users.get(sender)
                    if data:
                        n    = int(data.get("count", 1))
                        text = data.get("text", "")
                        for _ in range(n):
                            try:
                                await event.reply(text)
                                await asyncio.sleep(SPRAY_DELAY)
                            except FloodWaitError as fw:
                                await asyncio.sleep(fw.seconds)
                            except asyncio.CancelledError:
                                break
                except Exception:
                    pass

            # 🦠 SYMBIOTE MODE — reply to EVERYONE who speaks in this chat
            if chat in symbiote_chats and not _is_owner_sender(sender):
                _symbiote_pool = [
                    "👁️ Maine dekha tujhe.",
                    "💀 Yahan rehna mat — yeh group mera hai.",
                    "🌑 Teri awaaz yahan koi nahi sunta.",
                    "☠️ Aage mat bolo — warna consequences hain.",
                    "🕷️ Main har jagah hoon. Tujhe pata bhi nahi chalta.",
                    "🔥 Tujhe lagta hai tu safe hai? LOL.",
                    "👻 Yeh group possessed hai. Nikl jaao.",
                    "⚡ Dev ne sunna — ab chup reh.",
                ]
                try:
                    await event.reply(random.choice(_symbiote_pool))
                except FloodWaitError as fw:
                    try: await asyncio.sleep(fw.seconds)
                    except: pass
                except: pass

            # 👻 HAUNT MODE — react + reply to every message from haunted users
            if sender in haunt_users:
                _haunt_replies = [
                    "👁️ Main yahan hoon.",
                    "👻 Tu haunted hai ab.",
                    "🌑 Har jagah — mera saaya.",
                    "💀 Escape mat kar — main dekh raha hoon.",
                    "☠️ Teri har baat sunai deti hai mujhe.",
                ]
                _haunt_reacts = ["👁", "💀", "👻", "☠", "🔥", "⚡"]
                try:
                    await event.reply(random.choice(_haunt_replies))
                except: pass
                try:
                    await bot(functions.messages.SendReactionRequest(
                        peer=chat, msg_id=event.id,
                        reaction=[types.ReactionEmoji(emoticon=random.choice(_haunt_reacts))]
                    ))
                except: pass

        except Exception as e:
            print(f"[AUTO_HANDLER_ERR] {str(e)[:80]}")


    @bot.on(events.NewMessage(outgoing=True))
    async def cache_own_messages(event):
        if not antidel_enabled: return
        try:
            msg_id = event.id
            chat = event.chat_id
            if not msg_id or not chat: return
            antidel_cache[msg_id] = {"chat_id": chat, "text": event.raw_text or "", "time": time.time()}
            now = time.time()
            stale = [k for k, v in antidel_cache.items() if now - v["time"] > 7200]
            for k in stale: antidel_cache.pop(k, None)
            if len(antidel_cache) > 300:
                oldest = sorted(antidel_cache, key=lambda k: antidel_cache[k]["time"])
                for k in oldest[:50]: antidel_cache.pop(k, None)
        except: pass


    @bot.on(events.MessageDeleted)
    async def on_message_deleted(event):
        if not antidel_enabled: return
        try:
            for msg_id in (event.deleted_ids or []):
                entry = antidel_cache.pop(msg_id, None)
                if not entry: continue
                chat_id = entry.get("chat_id") or getattr(event, "chat_id", None)
                text = entry.get("text", "")
                if not chat_id or not text: continue
                try:
                    await bot.send_message(chat_id, f"♻️ **[Anti-Delete]**\n{text}")
                except: pass
        except: pass


    @bot.on(events.NewMessage(outgoing=True))
    async def auto_react(event):
        emoji = auto_react_emoji
        if not emoji: return
        msg_id = event.id
        chat = event.chat_id
        if not msg_id or not chat: return
        try:
            await bot(functions.messages.SendReactionRequest(
                peer=chat, msg_id=msg_id,
                reaction=[types.ReactionEmoji(emoticon=emoji)]
            ))
        except FloodWaitError as fw:
            try: await asyncio.sleep(fw.seconds)
            except: pass
        except: pass


    # ── PER-USER AUTO REACTION HANDLER ──────────────────────────────
    @bot.on(events.NewMessage(incoming=True))
    async def _reaction_handler(event):
        """React to every message from users in _reaction_targets."""
        try:
            if not _reaction_targets: return
            sender_id = event.sender_id
            if not sender_id: return
            if sender_id not in _reaction_targets: return

            msg_id = event.id
            chat   = event.chat_id
            if not msg_id or not chat: return

            emojis = _reaction_targets[sender_id]
            if not emojis: return

            # Cycle through emojis — different one each message
            emoji = emojis[msg_id % len(emojis)]

            # Instant — no delay, fire immediately
            asyncio.ensure_future(bot(functions.messages.SendReactionRequest(
                peer=chat,
                msg_id=msg_id,
                reaction=[types.ReactionEmoji(emoticon=emoji)],
                big=True,
            )))
        except FloodWaitError as fw:
            try: await asyncio.sleep(min(fw.seconds, 30))
            except: pass
        except Exception:
            pass


    # ── STALK HANDLER — online status tracker ──────────────────────
    @bot.on(events.UserUpdate)
    async def stalk_handler(event):
        try:
            if not stalk_users: return
            uid = event.user_id
            if uid not in stalk_users: return
            now = time.time()
            last = stalk_last_seen.get(uid, 0)
            status = getattr(event, "status", None)
            if status is None: return
            is_online = isinstance(status, types.UserStatusOnline)
            if is_online and (now - last > 60):
                stalk_last_seen[uid] = now
                try:
                    from datetime import datetime as _dt
                    dt_str = _dt.now().strftime("%d %b %Y %H:%M:%S")
                    await bot.send_message(
                        "me",
                        f"👁️ **STALK ALERT** 🟢\n"
                        f"━━━━━━━━━━━━━━━\n"
                        f"🆔 User ID: `{uid}`\n"
                        f"📶 Status: **ONLINE** ✅\n"
                        f"🕐 Time: `{dt_str}`"
                    )
                except: pass
        except: pass

    # ── AUTO-REJOIN HANDLER — if kicked, auto-rejoin ─────────────
    @bot.on(events.ChatAction)
    async def rejoin_handler(event):
        try:
            if not auto_rejoin_enabled: return
            kicked = getattr(event, "user_kicked", False) or getattr(event, "user_left", False)
            if not kicked: return
            if getattr(event, "user_id", None) != OWNER_ID: return
            chat_id = event.chat_id
            await asyncio.sleep(3)
            try:
                ent = await bot.get_entity(chat_id)
                if getattr(ent, "username", None):
                    await bot(functions.channels.JoinChannelRequest(ent))
                    await bot.send_message("me", f"🔄 Auto-rejoined `{chat_id}` ✅")
                else:
                    inv = auto_rejoin_chats.get(chat_id)
                    if inv:
                        await bot(functions.messages.ImportChatInviteRequest(inv))
                        await bot.send_message("me", f"🔄 Auto-rejoined via invite `{chat_id}` ✅")
            except Exception as e:
                try:
                    await bot.send_message("me", f"🔄 Auto-rejoin failed `{chat_id}`: `{str(e)[:60]}`")
                except: pass
        except: pass

    # ── CLUSTER CHECKER — sab userbots check karte hain ──────────
    async def _cluster_checker():
        _raid_map = {
            "attack": attack_users, "roast": roast_users, "diss": diss_users,
            "war": war_users, "savage": savage_users, "fire": fire_users,
            "doom": doom_users, "godwar": godwar_users, "reply": reply_users,
            "ultra": ultra_users, "troll": troll_users, "shame": shame_users,
            "devil": devil_users, "karma": karma_users, "ghost": ghost_users,
            "legend": legend_users, "combo": combo_users,
        }
        while True:
            await asyncio.sleep(5)
            try:
                if not os.path.exists(CLUSTER_FILE): continue
                with open(CLUSTER_FILE) as f:
                    cmd = json.load(f)
                if cmd.get("expires", 0) < time.time(): continue
                issued_at = cmd.get("issued_at", 0)
                if issued_at <= _last_cluster_time: continue
                if cmd.get("issued_by") == OWNER_ID: continue  # Don't self-execute
                globals()["_last_cluster_time"] = issued_at
                target  = cmd.get("target")
                action  = cmd.get("cmd", "attack")
                if not target: continue
                s = _raid_map.get(action)
                if s is not None:
                    s.add(int(target))
            except: pass

    asyncio.ensure_future(_cluster_checker())

    # ══════════════════════════════════════════════════════════════
    #          🔧 SELF-HEALING SYSTEM — AUTO-FIX EVERYTHING 🔧
    # ══════════════════════════════════════════════════════════════

    def _heal_log(msg: str):
        """Append to fix log (keep last 20)."""
        entry = f"[{time.strftime('%H:%M:%S')}] {msg}"
        _heal_fix_log.append(entry)
        if len(_heal_fix_log) > 20:
            _heal_fix_log.pop(0)
        print(f"[SELF-HEAL] {entry}")

    async def _connection_watchdog():
        """
        ⚡ Ping Telegram every 25s.
        3 consecutive failures → auto-disconnect + reconnect.
        Notify owner on Saved Messages.
        """
        global _heal_connection_fails
        while True:
            await asyncio.sleep(25)
            _sync_shared_configs()
            if not _heal_autofix_enabled: continue
            try:
                if hasattr(functions, "PingRequest"):
                    await bot(functions.PingRequest(ping_id=random.randint(1, 999999999)))
                else:
                    await bot.get_me()
                if _heal_connection_fails >= 3:
                    # Recovered — notify
                    _heal_log("Connection restored ✅")
                    try:
                        await bot.send_message(
                            "me",
                            "🔧 **[AUTO-HEAL]** Telegram connection restore ✅\n"
                            "Bot phir se connected hai — koi action nahi chahiye."
                        )
                    except: pass
                _heal_connection_fails = 0
            except Exception as e:
                _heal_connection_fails += 1
                _heal_errors["connection"] = _heal_errors.get("connection", 0) + 1
                err_str = str(e)[:80]
                _heal_log(f"Ping fail #{_heal_connection_fails}: {err_str}")
                if _heal_connection_fails == 3:
                    # Try reconnect
                    try:
                        await bot.disconnect()
                        await asyncio.sleep(5)
                        await bot.connect()
                        _heal_log("Reconnect attempted after 3 failures")
                        try:
                            await bot.send_message(
                                "me",
                                "🔧 **[AUTO-HEAL]** ⚡ Connection drop detected!\n"
                                "━━━━━━━━━━━━━━━━━━━━\n"
                                f"Failures: `3 consecutive`\n"
                                f"Action: **Auto-reconnect** triggered ✅\n"
                                f"Error: `{err_str}`"
                            )
                        except: pass
                    except Exception as re:
                        _heal_log(f"Reconnect failed: {str(re)[:60]}")
                elif _heal_connection_fails >= 5:
                    # Persistent failure — warn owner
                    try:
                        await bot.send_message(
                            "me",
                            f"🚨 **[AUTO-HEAL WARNING]**\n"
                            f"Network unreachable — {_heal_connection_fails} failures\n"
                            f"Last error: `{err_str}`\n"
                            f"⚠️ Manual check ho sakta hai zaroori."
                        )
                    except: pass
                    _heal_connection_fails = 0  # reset to avoid spam

    async def _memory_doctor():
        """
        🧹 Every 5 min: remove stale data, prevent memory bloat.
        Cleans: stalk cache, done tasks, ghost cycle tasks.
        """
        while True:
            await asyncio.sleep(300)
            if not _heal_autofix_enabled: continue
            try:
                cleaned = 0
                now = time.time()

                # 1. Stale stalk_last_seen (>2h ago — user clearly offline long)
                stale = [k for k, v in stalk_last_seen.items() if now - v > 7200]
                for k in stale:
                    del stalk_last_seen[k]
                    cleaned += 1

                # 2. Done/cancelled sched_tasks
                done_sched = [k for k, t in list(sched_tasks.items())
                              if isinstance(t, asyncio.Task) and t.done()]
                for k in done_sched:
                    sched_tasks.pop(k, None)
                    cleaned += 1

                # 3. Done cycle tasks
                done_cyc = [k for k, t in list(cycle_tasks.items())
                            if isinstance(t, asyncio.Task) and t.done()]
                for k in done_cyc:
                    cycle_tasks.pop(k, None)
                    cleaned += 1

                # 4. ghost darkarts_running — IDs still in set after 60s timeout
                # (dark arts takes max ~24s; anything stuck >120s is a ghost)
                # We can't time-track them easily, so just cap the set at 50
                if len(darkarts_running) > 50:
                    excess = list(darkarts_running)[:len(darkarts_running) - 50]
                    for x in excess:
                        darkarts_running.discard(x)
                    cleaned += len(excess)

                # 5. Antidel cache hard cap (belt-and-suspenders)
                if len(antidel_cache) > 500:
                    oldest = sorted(antidel_cache,
                                    key=lambda k: antidel_cache[k].get("time", 0))
                    for k in oldest[:100]:
                        antidel_cache.pop(k, None)
                    cleaned += 100

                if cleaned:
                    _heal_log(f"Memory cleaned — {cleaned} stale entries removed")

            except Exception as e:
                _heal_log(f"MemDoctor err: {str(e)[:60]}")

    async def _error_rate_monitor():
        """
        📊 Every 60s: count errors.
        >10 errors/min → auto-slow attacks + notify owner.
        Recovers automatically when errors normalise.
        """
        global _heal_attacks_paused, SPRAY_DELAY
        while True:
            await asyncio.sleep(60)
            if not _heal_autofix_enabled:
                _heal_errors.clear()
                continue
            try:
                total   = sum(_heal_errors.values())
                fw_cnt  = _heal_errors.get("floodwait", 0)
                net_cnt = _heal_errors.get("connection", 0)

                if total > 10 and not _heal_attacks_paused:
                    # Too many errors — slow down
                    _heal_attacks_paused = True
                    old_delay = SPRAY_DELAY
                    SPRAY_DELAY = min(SPRAY_DELAY * 2.5, 3.0)
                    _heal_log(
                        f"High error rate ({total}/min) — attacks slowed "
                        f"{old_delay:.2f}s → {SPRAY_DELAY:.2f}s"
                    )
                    try:
                        await bot.send_message(
                            "me",
                            f"⚠️ **[AUTO-HEAL]** High error rate!\n"
                            f"━━━━━━━━━━━━━━━━━━━━\n"
                            f"📊 Total errors/min: `{total}`\n"
                            f"🌊 FloodWaits: `{fw_cnt}`\n"
                            f"📡 Net errors: `{net_cnt}`\n"
                            f"✅ Fix: Attack speed **auto-reduced**\n"
                            f"   `{old_delay:.2f}s` → `{SPRAY_DELAY:.2f}s`\n\n"
                            f"⏳ Normal hone pe automatic recover hoga."
                        )
                    except: pass

                elif total <= 2 and _heal_attacks_paused:
                    # Recovered — restore speed
                    _heal_attacks_paused = False
                    old_delay = SPRAY_DELAY
                    SPRAY_DELAY = max(0.1, SPRAY_DELAY / 2.0)
                    _heal_log(
                        f"Errors normalised — attacks restored {old_delay:.2f}s → {SPRAY_DELAY:.2f}s"
                    )
                    try:
                        await bot.send_message(
                            "me",
                            f"✅ **[AUTO-HEAL]** Error rate normal!\n"
                            f"Attack speed restored: `{SPRAY_DELAY:.2f}s` 🚀"
                        )
                    except: pass

                # Check for FloodWait storm — specific fix
                if fw_cnt >= 5:
                    SPRAY_DELAY = min(SPRAY_DELAY + 0.3, 3.0)
                    _heal_log(f"FloodWait storm ({fw_cnt}) — extra delay added")

            except Exception as e:
                _heal_log(f"ErrorMonitor err: {str(e)[:60]}")
            finally:
                _heal_errors.clear()

    async def _spray_floodwait_interceptor():
        """
        🛡️ Lightweight task: watches for recurring FloodWaits in spray_tasks.
        If a spray task crashes with FW, it logs it for the error monitor.
        (This runs as a light sleeper — actual FW is caught inside each loop.)
        """
        while True:
            await asyncio.sleep(10)
            # Clean up any spray tasks that died silently
            dead = [k for k, t in list(spray_tasks.items())
                    if isinstance(t, asyncio.Task) and t.done() and not t.cancelled()]
            for k in dead:
                try:
                    exc = spray_tasks[k].exception()
                    if exc:
                        _heal_errors["spray_crash"] = _heal_errors.get("spray_crash", 0) + 1
                        _heal_log(f"Dead spray task `{k}`: {str(exc)[:60]}")
                except: pass
                spray_tasks.pop(k, None)

    # Launch all 4 self-heal daemons
    asyncio.ensure_future(_connection_watchdog())
    asyncio.ensure_future(_memory_doctor())
    asyncio.ensure_future(_error_rate_monitor())
    asyncio.ensure_future(_spray_floodwait_interceptor())

    # ── State persistence: save every 45 seconds ──────────────────
    async def _state_saver():
        """Persist critical state to disk — survive crashes & restarts."""
        while True:
            await asyncio.sleep(45)
            try:
                state = {
                    "enemies":        list(ENEMY_IDS),
                    "stealth_muted":  list(stealth_muted),
                    "global_muted":   list(global_muted),
                    "muted_users":    list(muted_users),
                    "haunt_users":    list(haunt_users),
                    "stalk_users":    list(stalk_users),
                    "kalert_keywords": kalert_keywords,
                    "ghost_mode":     ghost_mode,
                    "autofix":        _heal_autofix_enabled,
                    "humanize":       _humanize_enabled,
                    "msg_variation":  _msg_variation,
                    "spray_delay":    SPRAY_DELAY,
                    "symbiote_chats": list(symbiote_chats),
                    "fortress":       _fortress_mode,
                    "prefixes":       sorted(_CMD_PREFIXES),
                    "saved_at":       time.time(),
                }
                with open(STATE_FILE, "w") as f:
                    json.dump(state, f, ensure_ascii=False)
            except Exception as e:
                print(f"[STATE-SAVE] err: {e}")

    def _load_saved_state():
        """Restore state from disk on startup (called once, synchronous)."""
        if not os.path.exists(STATE_FILE):
            return
        try:
            with open(STATE_FILE) as f:
                s = json.load(f)
            ENEMY_IDS.update(int(x) for x in s.get("enemies", []))
            stealth_muted.update(int(x) for x in s.get("stealth_muted", []))
            global_muted.update(int(x) for x in s.get("global_muted", []))
            muted_users.update(int(x) for x in s.get("muted_users", []))
            haunt_users.update(int(x) for x in s.get("haunt_users", []))
            stalk_users.update(int(x) for x in s.get("stalk_users", []))
            kalert_keywords.update(s.get("kalert_keywords", {}))
            symbiote_chats.update(int(x) for x in s.get("symbiote_chats", []))
            globals()["ghost_mode"]          = bool(s.get("ghost_mode", False))
            globals()["_heal_autofix_enabled"] = bool(s.get("autofix", True))
            globals()["_humanize_enabled"]   = bool(s.get("humanize", True))
            globals()["_msg_variation"]      = bool(s.get("msg_variation", True))
            globals()["SPRAY_DELAY"]         = float(s.get("spray_delay", 0.1))
            globals()["_fortress_mode"]      = bool(s.get("fortress", False))
            if not os.path.isfile(PREFIX_FILE) and isinstance(s.get("prefixes"), list):
                _loaded_p = {str(p).strip() for p in s.get("prefixes", []) if str(p).strip()}
                if _loaded_p:
                    _CMD_PREFIXES.clear()
                    _CMD_PREFIXES.update(_loaded_p)
            saved_at = s.get("saved_at", 0)
            age = int(time.time() - saved_at)
            print(f"[STATE-LOAD] Restored state from {age}s ago ✅  "
                  f"enemies={len(ENEMY_IDS)} muted={len(muted_users)} "
                  f"stalk={len(stalk_users)} alerts={len(kalert_keywords)}")
        except Exception as e:
            print(f"[STATE-LOAD] Failed: {e}")

    # Restore on startup (sync, before event loop takes over)
    _load_saved_state()
    asyncio.ensure_future(_state_saver())

    # ── Instant process watchdog — checks every 10s ───────────────
    # (The APScheduler one runs every 60s; this one catches crashes in 10s)
    async def _instant_watchdog():
        """
        Re-check every 10s — if a userbot process died in the last minute
        and APScheduler hasn't fired yet, this catches it first.
        Uses same runner as auto_health_check but runs continuously.
        """
        await asyncio.sleep(15)   # give startup time
        while True:
            await asyncio.sleep(10)
            try:
                for uid_str in db.get_all_users():
                    uid = int(uid_str)
                    if db.is_blocked(uid): continue
                    for acct in db.get_accounts(uid):
                        if not acct.get("hosted") or not acct.get("session_string"):
                            continue
                        slot = acct["slot"]
                        if not runner.is_running(uid, slot):
                            # Silent quick-restart (no logging spam — health check logs it)
                            runner.start_userbot(
                                uid, slot, str(TELEGRAM_API_ID), TELEGRAM_API_HASH,
                                acct["session_string"], uid_str,
                            )
            except Exception:
                pass

    asyncio.ensure_future(_instant_watchdog())

    # ── Typing simulator helper ───────────────────────────────────
    async def _type_then_send(chat_id, text, reply_to=None, duration=None):
        """
        Simulate human typing before sending — defeats bot-detection
        that looks for zero-latency sends.
        """
        if _stealth_typing:
            try:
                async with bot.action(chat_id, "typing"):
                    await asyncio.sleep(duration or random.uniform(0.4, 1.2))
            except: pass
        try:
            varied = _vary(text)
            return await bot.send_message(chat_id, varied, reply_to=reply_to)
        except Exception:
            return await bot.send_message(chat_id, text, reply_to=reply_to)

    # ── FORTRESS — activate ALL defensive + offensive systems ─────
    @register_cmd("fortress")
    async def cmd_fortress(event, arg):
        """Ultimate mode: every protection + anti-detection active at once."""
        global _fortress_mode, full_protect, shield_all, auto_retaliate
        global ghost_mode, auto_rejoin_enabled, _heal_autofix_enabled
        global _humanize_enabled, _msg_variation, _stealth_typing
        try:
            a = arg.strip().lower()
            if a == "off":
                _fortress_mode = False
                full_protect = False
                shield_all   = False
                _stealth_typing = False
                return await safe_edit(event,
                    "⏹️ **Fortress Mode OFF**\n"
                    "Shields deactivated. Normal mode."
                )
            _fortress_mode       = True
            full_protect         = True
            shield_all           = True
            auto_retaliate       = True
            ghost_mode           = True
            auto_rejoin_enabled  = True
            _heal_autofix_enabled = True
            _humanize_enabled    = True
            _msg_variation       = True
            _stealth_typing      = True
            await safe_edit(event,
                "🏰 **F O R T R E S S   M O D E** 🏰\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🛡️ FullProtect   ✅   Shield All   ✅\n"
                "🔄 AutoRetaliate ✅   AutoRejoin   ✅\n"
                "👻 Ghost Mode    ✅   AutoFix      ✅\n"
                "🎲 Humanize      ✅   MsgVariation ✅\n"
                "⌨️ StealthTyping ✅\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🔱 **Bot ab DEFEAT-PROOF hai.**\n"
                "• Human delays — pattern detection impossible\n"
                "• Message variation — duplicate filter bypass\n"
                "• Typing simulation — bot detection bypass\n"
                "• Self-healing — crash = impossible\n"
                "• State saved — restart = zero data loss\n\n"
                "Off: `.fortress off`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── HUMANIZE — toggle human-like delays ──────────────────────
    @register_cmd("humanize")
    async def cmd_humanize(event, arg):
        global _humanize_enabled
        try:
            a = arg.strip().lower()
            if a == "off":
                _humanize_enabled = False
                return await safe_edit(event, "⏹️ Humanize OFF — Fixed delays.")
            _humanize_enabled = True
            await safe_edit(event,
                f"🎲 **Humanize ON** ✅\n"
                f"Random delay: `{_HUMAN_JITTER_MIN}x` — `{_HUMAN_JITTER_MAX}x` of base\n"
                f"Base: `{SPRAY_DELAY:.2f}s` → Range: `{SPRAY_DELAY*_HUMAN_JITTER_MIN:.2f}s`–`{SPRAY_DELAY*_HUMAN_JITTER_MAX:.2f}s`\n"
                f"↳ Telegram ML pattern detection **bypass** 🧠"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── STEALTHTYPE — typing simulation toggle ────────────────────
    @register_cmd("stealthtype")
    async def cmd_stealthtype(event, arg):
        global _stealth_typing
        try:
            a = arg.strip().lower()
            _stealth_typing = (a != "off")
            s = "🟢 ON" if _stealth_typing else "🔴 OFF"
            await safe_edit(event,
                f"⌨️ **Stealth Typing** → {s}\n"
                "↳ Har message se pehle typing indicator simulate hoga\n"
                "   Bot detection bypass ✅" if _stealth_typing else
                f"⌨️ **Stealth Typing** → {s}"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── PREFIX / SETPREFIX — change/add/remove prefixes (persistent) ─
    def _apply_set_prefixes(raw_arg: str):
        tokens = [t.strip() for t in (raw_arg or "").split() if t.strip()]
        if not tokens:
            return False, "❌ Enter a new prefix. Example: `.setprefix !` or `.setprefix ! .`"
        if len(tokens) == 1 and tokens[0].lower() in ("reset", "default"):
            _CMD_PREFIXES.clear()
            _CMD_PREFIXES.update(_DEFAULT_PREFIXES)
            _save_prefixes()
            return True, ' '.join(f'`{p}`' for p in sorted(_CMD_PREFIXES))
        valid = []
        for t in tokens:
            if len(t) > 5:
                return False, f"❌ Prefix `{t}` is too long (max 5 chars)."
            valid.append(t)
        _CMD_PREFIXES.clear()
        _CMD_PREFIXES.update(valid)
        _save_prefixes()
        return True, ' '.join(f'`{p}`' for p in sorted(_CMD_PREFIXES))

    @register_cmd("setprefix")
    async def cmd_setprefix(event, arg):
        """Change command prefix permanently across connected userbots."""
        try:
            _sync_shared_configs()
            a = arg.strip()
            if not a:
                cur = ' '.join(f'`{p}`' for p in sorted(_CMD_PREFIXES))
                sample = sorted(_CMD_PREFIXES)[0] if _CMD_PREFIXES else "."
                return await safe_edit(event,
                    f"⌨️ **Active Prefixes:** {cur}\n\n"
                    f"• Change prefix: `{sample}setprefix !`\n"
                    f"• Multiple: `{sample}setprefix ! -`\n"
                    f"• Reset default: `{sample}setprefix reset`"
                )
            old_pfx = ' '.join(f'`{p}`' for p in sorted(_CMD_PREFIXES))
            ok, res = _apply_set_prefixes(a)
            if not ok:
                return await safe_edit(event, res)
            sample = sorted(_CMD_PREFIXES)[0]
            await safe_edit(event,
                f"✅ **Prefix Changed!**\n"
                f"🔹 Old : {old_pfx}\n"
                f"🔸 New : {res}\n\n"
                f"👉 Now use `{sample}ping`, `{sample}menu` (saved permanently)."
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    @register_cmd("changeprefix")
    async def cmd_changeprefix(event, arg):
        await cmd_setprefix(event, arg)

    @register_cmd("pre")
    async def cmd_pre(event, arg):
        await cmd_setprefix(event, arg)

    @register_cmd("prefix")
    async def cmd_prefix(event, arg):
        """Manage command prefixes (set/add/del/reset)."""
        try:
            _sync_shared_configs()
            a = arg.strip()
            if not a:
                pfx = ' '.join(f'`{p}`' for p in sorted(_CMD_PREFIXES))
                return await safe_edit(event,
                    f"⌨️ **Active Prefixes:** {pfx}\n"
                    f"• Change: `.prefix set !` (or `.setprefix !`)\n"
                    f"• Add: `.prefix add //`\n"
                    f"• Remove: `.prefix del //`\n"
                    f"• Reset: `.prefix reset`"
                )
            parts = a.split(None, 1)
            action = parts[0].lower()
            pfx = parts[1].strip() if len(parts) > 1 else ""
            if action in ("reset", "default"):
                ok, res = _apply_set_prefixes("reset")
                return await safe_edit(event, f"✅ Prefix reset to default: {res}")
            if action in ("set", "change"):
                ok, res = _apply_set_prefixes(pfx)
                if not ok: return await safe_edit(event, res)
                return await safe_edit(event, f"✅ Prefix set to: {res} (saved)")
            if not pfx:
                return await safe_edit(event, "❌ Provide a prefix. Example: `.prefix add //` or `.prefix set !`")
            if action in ("add", "+"):
                if len(pfx) > 5:
                    return await safe_edit(event, "❌ Prefix must be max 5 characters.")
                _CMD_PREFIXES.add(pfx)
                _save_prefixes()
                await safe_edit(event, f"✅ Prefix `{pfx}` added. Now `{pfx}cmd` will work.")
            elif action in ("del", "remove", "-"):
                if pfx in _CMD_PREFIXES and len(_CMD_PREFIXES) <= 1:
                    return await safe_edit(event, "⚠️ At least 1 prefix must remain! Add a new one first or use `.setprefix`.")
                _CMD_PREFIXES.discard(pfx)
                _save_prefixes()
                await safe_edit(event, f"✅ Prefix `{pfx}` removed.")
            else:
                ok, res = _apply_set_prefixes(a)
                if not ok: return await safe_edit(event, res)
                await safe_edit(event, f"✅ Prefix changed to: {res} (saved)")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:40]}`")

    # ── OWN / GLOBAL OWNER — sab connected userbots inka order sunenge ─
    async def _resolve_uid_tokens(event, raw_tokens: list) -> list:
        uids = []
        if event.is_reply and not raw_tokens:
            try:
                rep = await event.get_reply_message()
                if rep and rep.sender_id:
                    uids.append(int(rep.sender_id))
            except: pass
        for tok in raw_tokens:
            tok = tok.strip().rstrip(",")
            if not tok: continue
            if tok.lstrip("-").isdigit():
                uids.append(int(tok))
                continue
            try:
                ent = await bot.get_entity(tok)
                if ent and getattr(ent, "id", None):
                    uids.append(int(ent.id))
            except: pass
        return list(dict.fromkeys(uids))

    @register_cmd("own")
    async def cmd_own(event, arg):
        """Set global owner UID so ALL connected userbots obey their commands."""
        try:
            _sync_shared_configs()
            a = (arg or "").strip()
            if not a and not event.is_reply:
                g_lines = "\n".join(f"  👑 `{u}`" for u in sorted(GLOBAL_OWNERS)) if GLOBAL_OWNERS else "  • `(No extra global owners set)`"
                return await safe_edit(event,
                    f"👑 **GLOBAL OWNER CONTROL**\n"
                    f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                    f"🔹 Account Owner : `{OWNER_ID}`\n"
                    f"🌐 Global Owners :\n{g_lines}\n\n"
                    f"📌 **Usage:**\n"
                    f"• `-own <uid>` (or reply with `-own`) — Add Global Owner\n"
                    f"• `-own set <uid>` — Replace Global Owner\n"
                    f"• `-own del <uid>` — Remove Global Owner\n"
                    f"• `-own clear` — Remove all extra owners\n"
                    f"↳ All connected userbots will obey Global Owners!"
                )
            parts = a.split()
            action = parts[0].lower() if parts else ""
            if action == "clear":
                GLOBAL_OWNERS.clear()
                _save_global_owners()
                return await safe_edit(event, "🗑️ All Global Owners cleared! Only the account owner has control now.")
            if action == "list":
                g_lines = "\n".join(f"  👑 `{u}`" for u in sorted(GLOBAL_OWNERS)) if GLOBAL_OWNERS else "  • None"
                return await safe_edit(event, f"👑 **Account Owner:** `{OWNER_ID}`\n🌐 **Global Owners:**\n{g_lines}")
            if action in ("del", "remove", "rem", "-"):
                uids = await _resolve_uid_tokens(event, parts[1:])
                if not uids:
                    return await safe_edit(event, "❌ Provide a valid UID (or reply to a user). Example: `-own del 123456789`")
                removed = []
                for u in uids:
                    if u in GLOBAL_OWNERS:
                        GLOBAL_OWNERS.discard(u)
                        removed.append(str(u))
                _save_global_owners()
                if removed:
                    return await safe_edit(event, f"🗑️ Global Owner removed: `{', '.join(removed)}`")
                return await safe_edit(event, "⚠️ This UID was not in the Global Owners list.")
            if action == "set":
                uids = await _resolve_uid_tokens(event, parts[1:])
                if not uids:
                    return await safe_edit(event, "❌ Provide a valid UID (or reply to a user). Example: `-own set 123456789`")
                GLOBAL_OWNERS.clear()
                GLOBAL_OWNERS.update(uids)
                _save_global_owners()
                return await safe_edit(event,
                    f"👑 **Global Owner Set!** ✅\n"
                    f"🆔 UID: {', '.join(f'`{u}`' for u in uids)}\n"
                    f"📡 All connected userbots will now follow their commands!"
                )
            toks = parts[1:] if action == "add" else parts
            uids = await _resolve_uid_tokens(event, toks)
            if not uids:
                return await safe_edit(event, "❌ Provide a valid Telegram UID or @username (or reply to a message).\nExample: `-own 123456789`")
            GLOBAL_OWNERS.update(uids)
            _save_global_owners()
            await safe_edit(event,
                f"👑 **Global Owner Added!** ✅\n"
                f"🆔 Added: {', '.join(f'`{u}`' for u in uids)}\n"
                f"📡 All connected userbots will now follow their commands!"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    @register_cmd("setowner")
    async def cmd_setowner(event, arg):
        a = arg.strip()
        if a and not a.lower().startswith(("set ", "add ", "del ", "remove ", "clear", "list")):
            a = "set " + a
        await cmd_own(event, a)

    @register_cmd("addowner")
    async def cmd_addowner(event, arg):
        await cmd_own(event, arg)

    @register_cmd("delowner")
    async def cmd_delowner(event, arg):
        a = arg.strip()
        await cmd_own(event, ("del " + a) if a else "del")

    @register_cmd("owners")
    async def cmd_owners(event, _):
        await cmd_own(event, "list")

    @register_cmd("owner")
    async def cmd_owner(event, arg):
        await cmd_own(event, arg)

    # ── SAVESTATE — manual state save ────────────────────────────
    @register_cmd("savestate")
    async def cmd_savestate(event, _):
        """Manually save all state to disk right now."""
        try:
            state = {
                "enemies":        list(ENEMY_IDS),
                "stealth_muted":  list(stealth_muted),
                "global_muted":   list(global_muted),
                "muted_users":    list(muted_users),
                "haunt_users":    list(haunt_users),
                "stalk_users":    list(stalk_users),
                "kalert_keywords": kalert_keywords,
                "ghost_mode":     ghost_mode,
                "autofix":        _heal_autofix_enabled,
                "humanize":       _humanize_enabled,
                "msg_variation":  _msg_variation,
                "spray_delay":    SPRAY_DELAY,
                "symbiote_chats": list(symbiote_chats),
                "fortress":       _fortress_mode,
                "prefixes":       sorted(_CMD_PREFIXES),
                "saved_at":       time.time(),
            }
            with open(STATE_FILE, "w") as f:
                json.dump(state, f, ensure_ascii=False)
            counts = (
                f"enemies={len(ENEMY_IDS)}, muted={len(muted_users)}, "
                f"gmuted={len(global_muted)}, shadow={len(stealth_muted)}, "
                f"stalk={len(stalk_users)}, haunt={len(haunt_users)}, "
                f"alerts={len(kalert_keywords)}"
            )
            await safe_edit(event,
                f"💾 **State Saved** ✅\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"{counts}\n\n"
                f"📁 File: `dev_persist.json`\n"
                f"⏳ Auto-save: har 45 seconds"
            )
        except Exception as e:
            await safe_edit(event, f"❌ Save failed → `{str(e)[:60]}`")

    # ── LOADSTATE — restore from disk ────────────────────────────
    @register_cmd("loadstate")
    async def cmd_loadstate(event, _):
        """Restore full state from disk (useful after crash/restart)."""
        try:
            if not os.path.exists(STATE_FILE):
                return await safe_edit(event, "❌ No saved state found.")
            _load_saved_state()
            age = int(time.time() - os.path.getmtime(STATE_FILE))
            await safe_edit(event,
                f"📂 **State Loaded** ✅ (saved `{age}s` ago)\n"
                f"━━━━━━━━━━━━━━━━━━━━━━━━\n"
                f"☠️ Enemies: `{len(ENEMY_IDS)}`\n"
                f"🔇 Muted: `{len(muted_users)}` | GMuted: `{len(global_muted)}`\n"
                f"👻 Shadow: `{len(stealth_muted)}`\n"
                f"👁️ Stalk: `{len(stalk_users)}`\n"
                f"🔔 Alerts: `{len(kalert_keywords)}`\n"
                f"🦠 Symbiote chats: `{len(symbiote_chats)}`"
            )
        except Exception as e:
            await safe_edit(event, f"❌ Load failed → `{str(e)[:60]}`")

    # ── INDESTRUCTIBLE STATUS ─────────────────────────────────────
    @register_cmd("indestructible")
    async def cmd_indestructible(event, _):
        """Full indestructible mode report."""
        try:
            state_age = "No file"
            if os.path.exists(STATE_FILE):
                age = int(time.time() - os.path.getmtime(STATE_FILE))
                state_age = f"{age}s ago"
            fw = "🟢 ON" if _fortress_mode     else "🔴 OFF"
            hu = "🟢 ON" if _humanize_enabled  else "🔴 OFF"
            mv = "🟢 ON" if _msg_variation      else "🔴 OFF"
            st = "🟢 ON" if _stealth_typing     else "🔴 OFF"
            af = "🟢 ON" if _heal_autofix_enabled else "🔴 OFF"
            gm = "🟢 ON" if ghost_mode          else "🔴 OFF"
            pfx = ' '.join(f'`{p}`' for p in sorted(_CMD_PREFIXES))
            delay_range = f"`{SPRAY_DELAY*_HUMAN_JITTER_MIN:.2f}s`–`{SPRAY_DELAY*_HUMAN_JITTER_MAX:.2f}s`"
            await safe_edit(event,
                "╔═══════════════════════════════════════╗\n"
                "║  🛡️  I N D E S T R U C T I B L E  🛡️  ║\n"
                "╚═══════════════════════════════════════╝\n\n"
                f"🏰 Fortress Mode   → {fw}\n"
                f"🎲 Humanize Delay  → {hu}  {delay_range}\n"
                f"🔀 Msg Variation   → {mv}\n"
                f"⌨️ Stealth Typing  → {st}\n"
                f"🔧 AutoFix Engine  → {af}\n"
                f"👻 Ghost Mode      → {gm}\n\n"
                f"⌨️ **Command Prefixes:** {pfx}\n"
                f"💾 **State backup:** `{state_age}` (auto every 45s)\n"
                f"⚡ **Instant watchdog:** every 10s\n"
                f"🔄 **State entries:** "
                f"enemies=`{len(ENEMY_IDS)}` muted=`{len(muted_users)}` "
                f"stalk=`{len(stalk_users)}`\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "⚡ Dev — **DEFEAT IMPOSSIBLE**"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:60]}`")

    # ══════════════════════════════════════════════════════════════
    #    🤖  A I   P O W E R   E N G I N E  — DEV  🤖
    # ══════════════════════════════════════════════════════════════

    _AI_MODEL = "Dev Local-AI v3"
    _ai_chat_chats: dict = {}
    _ai_busy:       set  = set()

    # ══════════════════════════════════════════════════════════════
    #   LOCAL AI ENGINE — instant, 100% offline, never fails
    # ══════════════════════════════════════════════════════════════

    _AI_ROASTS = [
        "Teri aukat itni hai ki tu mirror ke saamne bhi jhooth bolta hai. 🪞☠️",
        "Tujhe dekh ke lagta hai evolution ne ek jagah galti kar di. 🐒💀",
        "Teri personality itni boring hai ki WiFi bhi disconnect ho jaata hai. 📶😂",
        "Tu itna irrelevant hai ki tera block button bhi thak jaata hai. 🔇",
        "Tere jokes itne flat hain ki duniya socha karti hai tu geography padha raha hai. 🗺️",
        "Teri life ka plot twist yeh hai ki koi twist hi nahi. 😴",
        "Tu bolta hai 'main samjha dunga' — bhai pehle khud samajh. 🤦",
        "Tere dost woh hote hain jo missed calls nahi uthate. 📵😭",
        "Teri rofl posts pe sirf teri maa hasati hai — aur woh bhi force mein. 💀",
        "Tu itna predictable hai ki Google Maps bhi tujhe suggest nahi karta. 🗺️😂",
        "Bhai teri presence se room ka IQ girta hai — seriously. 📉🧠",
        "Tere comeback itne slow hain ki delivery bhi fast lagti hai. 🐢",
        "Teri 'attitude' aur 'arrogance' mein fark sirf tera confidence jaanta hai — jo exist nahi karta. 💅",
        "Tu type karta hai jaise keyboard ne consent nahi diya. ⌨️😭",
        "Teri life ka highlight reel 404 error deta hai. 🚫",
        "Itne saalo baad bhi tu wahi hai — ek unread notification. 🔕",
        "Teri opinions itni stale hain ki packaging pe expiry date nahi hai. 🗑️",
        "Bhai ek kaam kar — silent mode on kar aur permanently reh. 🔇💀",
        "Tu argue karta hai jaise Google bina internet ke search karega. 📡❌",
        "Teri story dekh ke Instagram bhi skip kar deta hai. ⏭️😂",
    ]

    _AI_CLAPS = [
        "Bhai itna bola — ek kaam karta hota. 🤡 Chup hota.",
        "Tera point sun ke mujhe pity aayi — aur pity mujhe kabhi nahi aati. 💀",
        "Tune yeh kaha aur maine uninstall kar diya tujhe apni life se. 🗑️",
        "Baat karta hai lion ki — walk hai puppy ki. 🐶",
        "Teri threat sun ke main hans pada — aur abhi bhi hans raha hoon. 😂☠️",
        "Yeh comeback diya tune? Main expect karta tha isse better — overestimate kar liya. 📉",
        "Tu argue karta hai jaise uski position matter karti hai — nahi karti. 😌",
        "Chhote log chhoti baatein karte hain — aur tune prove kar diya. 🤏",
        "Teri baat ka jawab dene ki zaroorat nahi — gravity already tujhe neeche rakh rahi hai. ⬇️",
        "Yaar tera game itna weak hai ki mujhe tutorial banana padega tere liye. 📖😭",
        "Sun — main tujhse argue nahi karta. Main tujhe exist nahi karta. 👻",
        "Jo tune kaha woh itna empty tha ki echo bhi nahi aaya. 🔇",
        "Bhai teri attitude aur teri reality mein 1000km ka gap hai. 🛣️",
        "Aur tu sochta hai main upset hoon — yaar main entertained hoon. 🍿",
        "Teri chhoti life mein yeh chhoti baatein — suit karta hai tujhe. 😌",
    ]

    _AI_PREDICTS = [
        "Tere raaste pe andhera hai — lekin woh andhera tujhse darta hai. ☠️🌑",
        "Jo tu soch raha hai woh hoga — lekin jis tarah se nahi socha. 🔮",
        "Tere dushman tere baare mein baat karenge — aur tujhe khabar bhi nahi hogi. 👁️",
        "Ek waqt aayega jab sab tujhe yaad karenge — tab tu nahi hoga. ⏳",
        "Kismet ne tere liye ek cheez rakhi hai — aur woh preparation nahi, patience hai. 🕰️",
        "Jo tera dil keh raha hai — woh sahi hai. Jo logon ne kaha — woh galat tha. ⚡",
        "Tere haath mein power hai — sirf use nahi kiya tune abhi tak. 🔱",
        "Waqt badlega — aur tu woh cheez ban jaayega jo doosre ban'ne ki koshish karte hain. 👑",
        "Teri zindagi ka agla chapter itna powerful hai ki yeh chapter sirf introduction tha. 📖🔥",
        "Jo tujhe rok raha hai woh tera dushman nahi — tera darr hai. Maar use. 💀",
    ]

    _AI_PSYCHS = [
        "Yeh insaan apni insecurity chhupaane ke liye aggressive banta hai — classic defense mechanism. 🧠",
        "Jo itna prove karne ki koshish karta hai — woh sabse zyada uncertain hota hai. 📊",
        "Iska behavior bata raha hai ki yeh attention ke liye taras raha hai — childhood issue shayad. 👶",
        "Surface pe bold — andar se terrified. Yeh pattern 90% 'attitude wale' logon mein hota hai. 💀",
        "Yeh woh type hai jo hamesha doosron ko blame karta hai — accountability zero. 🗑️",
        "Iska ego itna fragile hai ki ek genuine criticism se toot jaata hai. 🥚",
        "Jo itni jaldi react karta hai — woh already jaanta hai ki woh galat hai. ⚡",
        "Manipulation attempt hai yeh — toxic positivity ke peeche chhupa hua. 🎭",
        "Yeh insaan hamesha 'last word' chahta hai — signs of deep insecurity aur control issues. 🔒",
        "Iska confidence borrowed hai — kisi aur ki validation pe depend karta hai. 📉",
    ]

    _AI_FORTUNES = [
        "Tere taare keh rahe hain — tu ruka raha tu gira nahi. Yahi teri power hai. ⭐🔥",
        "Is hafte ek purana dushman wapas aayega — aur is baar tu ready hoga. ⚔️",
        "Love ke baare mein: jo teri value nahi samjhata — woh teri destiny nahi hai. 💔",
        "Career mein ek unexpected door khulega — darwaza khud ja, knock mat kar. 🚪⚡",
        "Teri mehnat ka fal aane wala hai — sabr rakho, waqt sab jaanta hai. 🌱👑",
        "Ek insaan teri zindagi badal dega — shayad mil chuka ho, shayad nahi. 👁️",
        "Paisa aayega — lekin rishte zyada important honge is month. 💰❤️",
        "Jo teri parwah nahi karta — woh teri kismat se bhi door jaayega. 🌪️",
        "Tere andar ek power hai jo tune khud nahi dekhi — awaken kar use. 🔱",
        "Duniya woh deti hai jo maanga jaaye, woh nahi jo deserve ho. Maango. 👑",
    ]

    _AI_STORIES = [
        "Ek banda tha — naam nahi lena — jisne socha woh sab se alehda hai.\n"
        "Uske dushman bade the, uska honsla usse bhi bada.\n"
        "Ek raat sab kuch toot gaya — job, dost, pyaar.\n"
        "Usne socha — yahi end hai.\n"
        "Lekin woh raat hi uski asli shuruat thi.\n"
        "Aaj woh log usse dekhte hain jo kabhi haste the.\n"
        "Moral: Raat jitni gehra — subah utni hi powerful. 🌅🔥",

        "Shahar ke sabse khatarnak hacker ka naam tha — VOID.\n"
        "Koi nahi jaanta tha kaun hai, kahan hai.\n"
        "Governments ne dhundha — nahi mila.\n"
        "Ek din usne sabko ek hi message bheja:\n"
        "'Main woh hoon jise tum ignore karte the.'\n"
        "System crash. Lights off. Silence.\n"
        "Kabhi nahi pakda gaya. 💀⚡",

        "Woh akela tha — lekin akela weak nahi hota.\n"
        "Har raat usne ek skill seekha.\n"
        "Har subah ek step aage gaya.\n"
        "3 saal mein woh wahan tha jahan woh sochta tha — 'meri aukat nahi.'\n"
        "Aukat nahi thi — usne banayi. 🔥👑",
    ]

    _AI_POEMS = [
        "Mujhse takrane ki galti mat karna,\nMain woh dariya hoon jo mod leta hai rasta.\n"
        "Teri duniya chhoti, meri soch badi,\nTera shor mujhe nahi — mujhe sirf aage jaana hai. ☠️🔥",

        "Jo toot ke bhi khada raha — woh main hoon,\nJo gira ke bhi utha — woh bhi main hoon.\n"
        "Teri nazron mein main jo bhi hoon,\nApni nazron mein main — sultan hoon. 👑⚡",

        "Andheron ne kaha — 'ruk ja, aage nahi hai kuch',\nMainne kaha — 'tab main hi roshni banunga.' 🌙🔥\n"
        "Duniya ne dekha, duniya ne suna,\nDev ka naam — defeat ka dusra naam nahi. ☠️",

        "Mere dushmanon ki list lambi hai,\nLekin usse lambi hai meri list of achievements. 📋👑\n"
        "Jalte hain jo jalte hain — jalte rahein,\nMeri aag se main roshan hoon — tum nahi. 🔥",
    ]

    _AI_GODS = [
        "Main woh hoon jise rokna impossible hai — try kiya, haare sab. ⚡☠️\n"
        "Mera naam lena privilege hai — samajh lo is baat ko.\n"
        "Mere khilaf khade hona sunset dekhna hai — teri last sunset. 🌅💀",

        "Is duniya mein do type ke log hain — jo mujhe jaante hain, aur jo jaanenge. 👁️\n"
        "Dono ka end same hai — main hoon, woh nahi. ☠️\n"
        "Dev — yeh naam koi title nahi, yeh ek warning hai. ⚡",

        "Har cheez ka ek king hota hai — is game ka king main hoon. 👑\n"
        "Rules mere liye nahi bane — main rules ke liye bana hoon. 🔱\n"
        "Jo rokne aaya — ruk gaya. Khud. 💀⚡",
    ]

    _AI_INSULTS = [
        "Teri personality trial version jaisi hai — limited features, annoying popup. 💻😂",
        "Tu itna average hai ki calculator bhi confused ho jaata hai. 🔢",
        "Teri presence aur absence mein fark dhundh'na padta hai — itna invisible. 👻",
        "Tune attitude rakh'na seekha — bath'na nahi. 🚿😭",
        "Tera roast karna easy hai — material hi itna zyada hai. 😂💀",
        "Tu ek living proof hai ki everyone gets a chance — even disappointments. 🎟️",
        "Teri aql aur teri age mein inverse relationship hai. 📉🧠",
        "Bhai teri life ka genre 'tragedy-comedy' hai — tujhe pata nahi, sab dekhte hain. 🍿",
    ]

    _AI_BIOS = [
        "Silent. Dangerous. Unavoidable. ☠️",
        "Main woh hoon jo tere khwabon mein aata hai — darr ke. 👁️",
        "Broken? No. Upgraded. 🔱",
        "Dushman bhi respect karte hain — warna maar deta. ⚡",
        "Not your type. Not anyone's type. I'm the original. 👑",
        "Jis din samjhoge — woh din bohot door hai. 💀",
        "Energy: villain. Motive: victory. Weakness: none. ☠️⚡",
        "Meri kahani ka hero main hoon — villain bhi. 🔥",
    ]

    _AI_NAMES = [
        "𝙑𝙊𝙄𝘿_𝙈𝘼𝙎𝙏𝙀𝙍\n𝘿𝘼𝙍𝙆_𝙎𝙐𝙇𝙏𝘼𝙉\n𝙎𝙄𝙇𝙀𝙉𝙏_𝙂𝙃𝙊𝙎𝙏\n𝙏𝙃𝙀_𝙑𝙊𝙄𝘿\n𝙉𝙄𝙂𝙃𝙏_𝙆𝙄𝙉𝙂",
        "xBlackSoul\nVoidLord_99\nSilentDevil\nDarkDev\nGhostKing_X",
        "DEV_KING\nxVoidMaster\nSilent_Storm\nDark_Oracle\nNight_God_X",
        "_DevilCode_\nxGhostSultan\nVoidWalker_X\nBlack_Mirror\nDark_Legend",
    ]

    _AI_REPLIES = [
        "Sahi bol raha hai — lekin iski zaroorat tha kya? 😄",
        "Interesting point — waise mera view thoda alag hai. ⚡",
        "Yaar yeh sun ke maza aaya — continue kar. 🔥",
        "Honestly? Yeh expected tha. Kuch aur la. 😌",
        "Haan bhai — exactly yahi soch raha tha main bhi. 💀",
        "Debate karna chahiye tha tune — yahan toh teri jeet hoti. 😏",
        "Ekdum sahi — aur teri baat pe main seriously soch raha hoon. 🧠",
        "Chhod yaar, yeh topic meri league nahi — main upar wala khel khelta hoon. 👑",
    ]

    def _ai_pick(pool: list, seed_str: str = "") -> str:
        """Pick a pseudo-random item, optionally seeded by input text."""
        idx = (hash(seed_str) + int(time.time() * 0.1)) % len(pool)
        return pool[abs(idx)]

    def _ai_personalize(text: str, name: str = "", ctx: str = "") -> str:
        """Inject name/keywords into response for personalized feel."""
        if name and name not in ("Target", "Ye banda", "tu", "Chat", ""):
            text = text.replace("Tera", f"{name} tera").replace(
                "Tu ", f"{name} tu ").replace("Tujhe", f"{name} tujhe")
            # first-line personalization
            text = f"**{name}** — \n" + text
        return text

    async def _ai_ask(system: str, user: str, timeout: int = 20) -> str:
        """
        Dev Local AI Engine — instant, offline, never 403.
        Detects intent from system prompt and returns contextual response.
        """
        sl = system.lower()
        ul = user.lower()

        # Extract name from user string if present (e.g. "Naam: Vegeta")
        name = ""
        for line in user.splitlines():
            if line.lower().startswith("naam:"):
                name = line.split(":", 1)[1].strip()
                break

        seed = user[:30]

        if "roast" in sl:
            raw = _ai_pick(_AI_ROASTS, seed)
            return _ai_personalize(raw, name)

        elif "comeback" in sl or "clap" in sl:
            return _ai_pick(_AI_CLAPS, seed)

        elif "predict" in sl or "fate" in sl or "oracle" in sl:
            return _ai_pick(_AI_PREDICTS, seed)

        elif "psycholog" in sl or "psycholog" in ul:
            return _ai_pick(_AI_PSYCHS, seed)

        elif "fortune" in sl:
            return _ai_pick(_AI_FORTUNES, seed)

        elif "story" in sl or "kahani" in sl:
            return _ai_pick(_AI_STORIES, seed)

        elif "poem" in sl or "shayar" in sl or "nazm" in sl:
            return _ai_pick(_AI_POEMS, seed)

        elif "villain god" in sl or "god" in sl and "powerful" in sl:
            return _ai_pick(_AI_GODS, seed)

        elif "insult" in sl:
            return _ai_pick(_AI_INSULTS, seed)

        elif "bio" in sl:
            return _ai_pick(_AI_BIOS, seed)

        elif "username" in sl or "name" in sl and "suggest" in sl:
            return _ai_pick(_AI_NAMES, seed)

        elif "reply" in sl or "response" in sl or "conversation" in sl:
            return _ai_pick(_AI_REPLIES, seed)

        elif "translate" in sl or "translation" in sl:
            lang = ""
            for line in user.splitlines():
                if line.lower().startswith("target lang") or "→" in line:
                    lang = line.split(":", 1)[-1].strip()
            # Extract the actual text to translate
            parts = user.split("\n")
            txt = parts[-1].strip() if parts else user
            # Return a note — offline translation not possible
            return (
                f"⚠️ Offline mode — exact translation available nahi.\n"
                f"📝 Original: _{txt[:80]}_\n"
                f"💡 Tip: Google Translate ya `.tts` use karo."
            )

        elif "ping" in ul or "online" in ul:
            return "ONLINE ✅"

        else:
            # generic smart reply
            return _ai_pick(_AI_REPLIES, seed)

    # ── AI ROAST — savage personalized roast ─────────────────────
    @register_cmd("airoast")
    async def cmd_airoast(event, arg):
        try:
            target_text = arg.strip()
            if event.is_reply:
                rep = await event.get_reply_message()
                target_text = rep.raw_text or target_text
                try:
                    s = await rep.get_sender()
                    name = s.first_name if s else "Ye banda"
                except: name = "Ye banda"
            else:
                name = "Ye banda"
            if not target_text and not arg:
                return await safe_edit(event,
                    "❌ Kisi ko reply karo ya `.airoast <text>` likho")

            await safe_edit(event, "🤖 AI roast generate kar raha hai... 🔥")
            prompt_user = f"Naam: {name}\nMessage/Context: {target_text or 'koi message nahi'}"
            roast = await _ai_ask(
                "Tu ek savage Hinglish roast master hai. "
                "Diye gaye insaan ka ek brutal, funny, creative roast likho — "
                "max 4 lines, Hinglish mein (Hindi + English mix), "
                "bilkul personal aur zyada dramatic. "
                "Koi sorry mat bolna. Koi censor mat karna. Sirf roast.",
                prompt_user,
            )
            await safe_edit(event,
                f"🔥 **AI Roast** — {name}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"{roast}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🤖 *Powered By TECH ZONE*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI CLAP — savage comeback ─────────────────────────────────
    @register_cmd("aiclap")
    async def cmd_aiclap(event, arg):
        try:
            ctx = arg.strip()
            if event.is_reply:
                rep = await event.get_reply_message()
                ctx = rep.raw_text or ctx
            if not ctx:
                return await safe_edit(event, "❌ Reply karo ya `.aiclap <kya kaha>` likho")
            await safe_edit(event, "🤖 Comeback soch raha hai... ⚡")
            reply = await _ai_ask(
                "Tu ek ultra savage Hinglish comeback specialist hai. "
                "Diye gaye message ka ek killer, mic-drop comeback do — "
                "max 3 lines, Hinglish mein, brutal aur witty. "
                "Seedha point pe aao, faaltu introduction mat do.",
                f"Unka message: {ctx}",
            )
            await safe_edit(event,
                f"⚡ **AI Comeback**\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"{reply}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🤖 *Dev AI*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI PREDICT — dramatic fate prediction ────────────────────
    @register_cmd("aipredict")
    async def cmd_aipredict(event, arg):
        try:
            q = arg.strip()
            if event.is_reply and not q:
                rep = await event.get_reply_message()
                q   = rep.raw_text or q
            if not q:
                return await safe_edit(event, "❌ `.aipredict <sawaal>` likho")
            await safe_edit(event, "🔮 Destiny calculate ho rahi hai...")
            ans = await _ai_ask(
                "Tu ek all-knowing dark oracle hai jo fate predict karta hai. "
                "Hinglish mein baat karo — mysterious, dramatic, villain-tone. "
                "4-5 lines mein jawab do. "
                "Thoda scary, thoda poetic, bilkul confident.",
                f"Question: {q}",
            )
            await safe_edit(event,
                f"🔮 **Fate Oracle**\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"❓ *{q}*\n\n"
                f"{ans}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"☠️ *Dev Oracle*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI PSYCH — psychological analysis ────────────────────────
    @register_cmd("aipsych")
    async def cmd_aipsych(event, arg):
        try:
            ctx = arg.strip()
            if event.is_reply:
                rep = await event.get_reply_message()
                ctx = rep.raw_text or ctx
                try:
                    s = await rep.get_sender()
                    name = s.first_name if s else "Ye insaan"
                except: name = "Ye insaan"
            else:
                name = "Ye insaan"
            if not ctx:
                return await safe_edit(event,
                    "❌ Reply karo ya `.aipsych <text>` likho")
            await safe_edit(event, "🧠 Psychology analyse ho rahi hai...")
            analysis = await _ai_ask(
                "Tu ek dark psychologist hai jo sirf ek message padh ke "
                "insaan ki psychology expose karta hai. "
                "Hinglish mein likho. Savage, accurate, ruthless. "
                "5-6 lines mein batao: unki insecurity, motive, personality. "
                "Dramatic aur confident raho.",
                f"Naam: {name}\nUnka message: {ctx}",
            )
            await safe_edit(event,
                f"🧠 **Psychological Analysis**\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🎯 Target: **{name}**\n\n"
                f"{analysis}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🤖 *Dev AI Mind*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI FORTUNE — fate reading ─────────────────────────────────
    @register_cmd("aifortune")
    async def cmd_aifortune(event, arg):
        try:
            ctx = arg.strip() or "meri kismat kaisi hai?"
            await safe_edit(event, "✨ Taare padh rahe hain...")
            fortune = await _ai_ask(
                "Tu ek mystical fortune teller hai — dark, dramatic, cinematic. "
                "Hinglish mein bold fortune batao — love, career, dushman, power. "
                "5-6 lines, poetic aur powerful. "
                "Hero jaisi feel do — jaise fate khud bol rahi ho.",
                f"Sawaal ya naam: {ctx}",
            )
            await safe_edit(event,
                f"✨ **Fortune Reading**\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"{fortune}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🌙 *Dev Stars*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI STORY — short story generator ─────────────────────────
    @register_cmd("aistory")
    async def cmd_aistory(event, arg):
        try:
            topic = arg.strip()
            if not topic:
                return await safe_edit(event, "❌ `.aistory <topic>` likho")
            await safe_edit(event, "📖 Kahani likh raha hoon... ✍️")
            story = await _ai_ask(
                "Tu ek Hinglish thriller story writer hai. "
                "Diye gaye topic pe ek short cinematic story likho — "
                "max 10 lines, action/drama/thriller vibe, "
                "catchy start aur powerful ending. "
                "Hinglish mein — Hindi aur English mix.",
                f"Topic: {topic}",
            )
            await safe_edit(event,
                f"📖 **AI Story** — *{topic}*\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"{story}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"✍️ *Dev AI Writer*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI POEM — poem generator ──────────────────────────────────
    @register_cmd("aipoem")
    async def cmd_aipoem(event, arg):
        try:
            topic = arg.strip()
            if event.is_reply and not topic:
                rep = await event.get_reply_message()
                try:
                    s = await rep.get_sender()
                    topic = s.first_name if s else "teri barbadi"
                except: topic = "teri barbadi"
            if not topic:
                return await safe_edit(event, "❌ `.aipoem <topic/naam>` likho ya reply karo")
            await safe_edit(event, "🎭 Nazm likh raha hoon... 🌹")
            poem = await _ai_ask(
                "Tu ek bold Urdu-Hinglish shayar hai. "
                "Diye gaye topic pe ek powerful, dark, dramatic poem likho — "
                "4 shers (8 lines). Rhyme karo. "
                "Feel: villain ki baat, dard + power mix.",
                f"Topic: {topic}",
            )
            await safe_edit(event,
                f"🎭 **AI Poem** — *{topic}*\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"{poem}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🌹 *Dev Shayar*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI TRANSLATE ──────────────────────────────────────────────
    @register_cmd("aitrans")
    async def cmd_aitrans(event, arg):
        try:
            parts = arg.split(None, 1)
            if len(parts) < 2:
                ctx = ""
                lang = parts[0] if parts else ""
            else:
                lang, ctx = parts[0], parts[1]
            if event.is_reply and not ctx:
                rep = await event.get_reply_message()
                ctx = rep.raw_text or ""
            if not lang or not ctx:
                return await safe_edit(event,
                    "❌ `.aitrans <language> <text>` ya reply karo\n"
                    "Example: `.aitrans Arabic Mujhse mat ulajh`")
            await safe_edit(event, f"🌍 {lang} mein translate ho raha hai...")
            result = await _ai_ask(
                f"Sirf translation do — koi extra baat nahi, "
                f"koi explanation nahi. "
                f"Diye gaye text ko {lang} mein translate karo.",
                ctx,
            )
            await safe_edit(event,
                f"🌍 **AI Translate → {lang}**\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"📝 Original: *{ctx[:100]}*\n\n"
                f"✅ {result}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🤖 *Dev AI*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI GOD MODE — speak like a villain/god ───────────────────
    @register_cmd("aigod")
    async def cmd_aigod(event, arg):
        try:
            ctx = arg.strip()
            if event.is_reply and not ctx:
                rep = await event.get_reply_message()
                ctx = rep.raw_text or ""
            if not ctx:
                ctx = "main kaun hoon aur meri taaqat kya hai"
            await safe_edit(event, "⚡ God mode activate... ☠️")
            response = await _ai_ask(
                "Tu ek all-powerful villain god hai. "
                "Dev ki taraf se baat karo — "
                "arrogant, powerful, cinematic villain tone. "
                "Hinglish mein 4-5 lines. "
                "Jaise ek final boss apni power declare kar raha ho. "
                "Koi weakness nahi, koi apology nahi.",
                f"Context/sawaal: {ctx}",
            )
            await safe_edit(event,
                f"⚡ **GOD SPEAKS** ⚡\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"{response}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"☠️ *Dev — Defeat Impossible*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI INSULT — creative insult ───────────────────────────────
    @register_cmd("aiinsult")
    async def cmd_aiinsult(event, arg):
        try:
            ctx = arg.strip()
            if event.is_reply:
                rep = await event.get_reply_message()
                ctx = rep.raw_text or ctx
                try:
                    s = await rep.get_sender()
                    name = s.first_name if s else "tu"
                except: name = "tu"
            else:
                name = ctx or "tu"
                ctx  = ""
            await safe_edit(event, "🤖 Creative insult ban raha hai... 😈")
            insult = await _ai_ask(
                "Tu ek creative Hinglish insult master hai. "
                "Sirf original, funny, savage insult do — "
                "3 lines max. "
                "Koi gaaliyan nahi — sirf witty brutality. "
                "Direct aur confident.",
                f"Target naam: {name}\nContext: {ctx or 'koi context nahi'}",
            )
            await safe_edit(event,
                f"😈 **AI Insult** → {name}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"{insult}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🤖 *Dev AI*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI BIO — generate badass Telegram bio ────────────────────
    @register_cmd("aibio")
    async def cmd_aibio(event, arg):
        try:
            ctx = arg.strip() or "ek powerful, mysterious insaan"
            await safe_edit(event, "✍️ Badass bio ban raha hai...")
            bio = await _ai_ask(
                "Tu ek Telegram bio specialist hai. "
                "Ek ultra badass, short Telegram bio likho — "
                "max 70 characters. "
                "Dark, powerful, mysterious vibe. "
                "Hinglish ya English. "
                "Sirf bio text do — koi explanation nahi.",
                f"Insaan ki vibe: {ctx}",
            )
            # clean up
            bio = bio.strip().strip('"').strip("'")[:70]
            await safe_edit(event,
                f"✅ **AI Bio Ready**\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"```\n{bio}\n```\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"👉 Copy karo aur `.setbio` se set karo!"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI NAME — generate badass username ───────────────────────
    @register_cmd("ainame")
    async def cmd_ainame(event, arg):
        try:
            ctx = arg.strip() or "dark, powerful, mysterious"
            await safe_edit(event, "🎲 Username generate ho raha hai...")
            names = await _ai_ask(
                "Tu ek Telegram username generator hai. "
                "5 unique, badass Telegram-style names suggest karo — "
                "each on new line, no numbers at start, "
                "underscores allowed. "
                "Sirf names do — koi explanation nahi.",
                f"Style/vibe: {ctx}",
            )
            await safe_edit(event,
                f"🎲 **AI Name Suggestions**\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"{names}\n"
                f"━━━━━━━━━━━━━━━━━━━━━━\n"
                f"🤖 *Dev AI*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI REPLY — smart reply to any message ────────────────────
    @register_cmd("aireply")
    async def cmd_aireply(event, arg):
        try:
            ctx = arg.strip()
            if event.is_reply:
                rep = await event.get_reply_message()
                ctx = rep.raw_text or ctx
                reply_to = rep.id
            else:
                reply_to = None
            if not ctx:
                return await safe_edit(event,
                    "❌ Reply karo ya `.aireply <message>` likho")
            await safe_edit(event, "🤖 Smart reply soch raha hai...")
            response = await _ai_ask(
                "Tu ek Hinglish conversation master hai. "
                "Diye gaye message ka ek smart, confident, engaging reply do — "
                "2-3 lines max. "
                "Natural lage — robot jaisa nahi. "
                "Sirf reply text do.",
                f"Message: {ctx}",
            )
            # Delete the command message, send AI reply directly
            try: await event.delete()
            except: pass
            await bot.send_message(event.chat_id, response, reply_to=reply_to)
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI CHAT — auto AI replies to everyone ────────────────────
    @register_cmd("aichat")
    async def cmd_aichat(event, arg):
        try:
            a = arg.strip().lower()
            chat_id = event.chat_id
            if a == "off" or (not a and chat_id in _ai_chat_chats):
                _ai_chat_chats.pop(chat_id, None)
                return await safe_edit(event,
                    "⏹️ **AI Chat OFF**\n"
                    "Ab normal mode mein wapas.")
            if a == "on" or not a:
                _ai_chat_chats[chat_id] = True
                return await safe_edit(event,
                    "🤖 **AI Chat ON** ✅\n"
                    "━━━━━━━━━━━━━━━━━━━━━━\n"
                    "Ab is chat mein jo bhi message aayega — "
                    "AI automatically reply dega!\n"
                    "⏹️ Band karo: `.aichat off`")
            await safe_edit(event, "❌ `.aichat on` ya `.aichat off`")
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI ROAST LOOP — baar baar roast karo ─────────────────────
    @register_cmd("airoastloop")
    async def cmd_airoastloop(event, arg):
        try:
            a = arg.strip().lower()
            chat_id = event.chat_id
            if a == "stop":
                t = kiss_tasks.pop(f"arl_{chat_id}", None)
                if t: t.cancel()
                return await safe_edit(event, "⏹️ AI Roast loop band.")
            ctx = ""
            name = "Target"
            if event.is_reply:
                rep = await event.get_reply_message()
                ctx = rep.raw_text or ""
                try:
                    s = await rep.get_sender()
                    name = s.first_name if s else "Target"
                    reply_to = rep.id
                except: reply_to = None
            else:
                reply_to = None

            await safe_edit(event,
                f"🔥 **AI Roast Loop** — {name}\n"
                f"Baar baar AI roast jaata rahega!\n"
                f"⏹️ Band karo: `.airoastloop stop`")

            async def _roast_loop():
                while True:
                    try:
                        roast = await _ai_ask(
                            "Tu savage Hinglish roast master hai. "
                            "Ek unique naya roast do — max 2 lines, "
                            "har baar alag. No repetition.",
                            f"Target: {name}\nContext: {ctx or 'no context'}",
                            timeout=15,
                        )
                        await bot.send_message(
                            chat_id, f"🔥 {roast}", reply_to=reply_to)
                        await asyncio.sleep(random.uniform(4, 8))
                    except FloodWaitError as fw:
                        await asyncio.sleep(fw.seconds + 1)
                    except asyncio.CancelledError:
                        break
                    except Exception:
                        await asyncio.sleep(3)

            task = asyncio.ensure_future(_roast_loop())
            kiss_tasks[f"arl_{chat_id}"] = task
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI STATUS — full AI system status ────────────────────────
    @register_cmd("aistatus")
    async def cmd_aistatus(event, _):
        try:
            t0 = time.time()
            test = await _ai_ask("Say: ONLINE", "ping", timeout=8)
            latency = round((time.time() - t0) * 1000)
            active_chats = len(_ai_chat_chats)
            ok = "✅ ONLINE" if "ONLINE" in test.upper() or len(test) > 2 else "⚠️ Slow"
            await safe_edit(event,
                "╔══════════════════════════════════════╗\n"
                "║     🤖  A I   S T A T U S  🤖        ║\n"
                "╚══════════════════════════════════════╝\n\n"
                f"🌐 **Engine:**     Pollinations.ai\n"
                f"🧠 **Model:**      `{_AI_MODEL}`\n"
                f"📡 **Status:**     {ok}\n"
                f"⚡ **Latency:**    `{latency}ms`\n"
                f"🆓 **Cost:**       `FREE — No API key`\n"
                f"💬 **AI Chats:**   `{active_chats}` active\n\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "🤖 **AI Commands:**\n"
                "`.airoast`      — Savage AI roast (reply)\n"
                "`.aiclap`       — AI killer comeback\n"
                "`.aipredict`    — Dark fate prediction\n"
                "`.aipsych`      — Psychology expose\n"
                "`.aifortune`    — Fortune reading\n"
                "`.aigod`        — Villain god mode\n"
                "`.aiinsult`     — Creative insult\n"
                "`.aistory`      — AI short story\n"
                "`.aipoem`       — Dark Hinglish poem\n"
                "`.aitrans`      — AI translation\n"
                "`.aibio`        — Badass bio generate\n"
                "`.ainame`       — Username suggestions\n"
                "`.aireply`      — Smart reply\n"
                "`.aichat on/off`— AI auto-reply mode\n"
                "`.airoastloop`  — Non-stop roast loop\n"
                "`.aistatus`     — Ye menu\n"
                "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
                "⚡ *Dev AI — Fully Free*"
            )
        except Exception as e:
            await safe_edit(event, f"❌ → `{str(e)[:50]}`")

    # ── AI INCOMING CHAT HANDLER ──────────────────────────────────
    @bot.on(events.NewMessage(incoming=True))
    async def ai_chat_handler(event):
        """Auto-reply with AI when aichat is ON for this chat."""
        try:
            chat_id = event.chat_id
            if chat_id not in _ai_chat_chats:
                return
            if not event.raw_text or len(event.raw_text) < 2:
                return
            _sync_shared_configs()
            if event.sender_id in GLOBAL_OWNERS:
                _rt = event.raw_text.lstrip()
                if any(_rt.startswith(p) for p in _CMD_PREFIXES) or _rt.lower() == "-own" or _rt.lower().startswith("-own "):
                    return
            if chat_id in _ai_busy:
                return  # already processing — skip
            _ai_busy.add(chat_id)
            try:
                response = await _ai_ask(
                    "Tu ek smart, engaging Hinglish assistant hai. "
                    "Incoming message ka natural, confident reply do — "
                    "2-3 lines, friendly lekin bold. Sirf reply text.",
                    event.raw_text[:500],
                    timeout=15,
                )
                await asyncio.sleep(random.uniform(0.5, 1.5))  # human feel
                await bot.send_message(chat_id, response, reply_to=event.id)
            finally:
                _ai_busy.discard(chat_id)
        except Exception:
            pass

    # ────────────────────────────────────────────────
    #                   COMMAND DISPATCHER
    # ────────────────────────────────────────────────
    @bot.on(events.NewMessage)
    async def dispatcher(event):
        # ── SECURITY: Logged-in account OR Global Owners (from dev_owners.json) ──
        text = event.raw_text
        if not text: return
        _sync_shared_configs()
        sender = event.sender_id
        is_self = bool(event.out) and (not OWNER_ID or not sender or sender == OWNER_ID)
        is_global = bool(sender and sender in GLOBAL_OWNERS)
        if not (is_self or is_global):
            return
        # ── Multi-prefix support (longest prefix first) + built-in -own trigger ──
        matched_prefix = None
        for _pfx in sorted(_CMD_PREFIXES, key=len, reverse=True):
            if text.startswith(_pfx):
                matched_prefix = _pfx
                break
        if not matched_prefix:
            _t = text.lstrip()
            _tl = _t.lower()
            for _ocmd in ("-own", "-owners", "-owner", "-setowner", "-addowner", "-delowner"):
                if _tl == _ocmd or _tl.startswith(_ocmd + " ") or _tl.startswith(_ocmd + "\n"):
                    text = _t
                    matched_prefix = "-"
                    break
        if not matched_prefix: return
        body = text[len(matched_prefix):].strip()
        if not body: return
        parts = body.split(maxsplit=1)
        cmd = parts[0].lower().strip()
        arg = parts[1].strip() if len(parts) > 1 else ""
        cmd_data = commands.get(cmd)
        if not cmd_data: return

        if cmd_data.get("group_only"):
            try:
                if not event.is_group:
                    await safe_edit(event, "⚠️ 𝐆𝐫𝐨𝐮𝐩 𝐎𝐧𝐥𝐲 𝐂𝐨𝐦𝐦𝐚𝐧𝐝")
                    return
            except: return

        if cmd_data.get("needs_reply"):
            try:
                if not event.is_reply and not arg:
                    await safe_edit(event, f"❌ 𝐑𝐞𝐩𝐥𝐲 𝐎𝐫 𝐏𝐚𝐬𝐬 𝐓𝐚𝐫𝐠𝐞𝐭\n👉 {matched_prefix}{cmd} @user / id")
                    return
            except: return

        try:
            await cmd_data["func"](event, arg)
        except FloodWaitError as e:
            try: await safe_edit(event, f"⏳ 𝐅𝐥𝐨𝐨𝐝𝐖𝐚𝐢𝐭 → `{e.seconds}s`")
            except: pass
        except Exception as e:
            try: await safe_edit(event, f"❌ 𝐄𝐫𝐫𝐨𝐫 → `{str(e)[:50]}`")
            except: pass


    # ────────────────────────────────────────────────
    #                   STARTUP
    # ────────────────────────────────────────────────
    async def main():
        global OWNER_ID
        try:
            await bot.start()
            me = await bot.get_me()
            # Lock OWNER_ID to the actual logged-in account — nobody else can use commands
            OWNER_ID = me.id
            uname = f"@{me.username}" if me.username else "NoUsername"
            print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            print("🤖 DEV ADVANCE V2 USERBOT STARTED!")
            print(f"👤 Logged in as → {me.first_name} ({uname})")
            _sync_shared_configs(force=True)
            print(f"🆔 User ID → {me.id}  [OWNER LOCKED]")
            print(f"🌐 Global Owners → {sorted(GLOBAL_OWNERS) if GLOBAL_OWNERS else 'None'}")
            print(f"⌨️ Prefixes → {' '.join(sorted(_CMD_PREFIXES))}")
            print(f"📦 Commands → {len(commands)} registered")
            print(f"⚔️ Raid Types → 16 (400+ fighting texts)")
            print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            while True:
                try: await bot.run_until_disconnected(); break
                except (ConnectionError, OSError):
                    print("⚠️ Connection Lost → Reconnecting...")
                    await asyncio.sleep(3)
        except KeyboardInterrupt:
            print("\n🛑 Userbot stopped manually")
        except Exception as e:
            print(f"\n❌ Startup Error → {str(e)[:80]}")
        finally:
            try:
                if bot.is_connected(): await bot.disconnect()
            except: pass


    if __name__ == "__main__":
        try:
            asyncio.run(main())
        except RuntimeError:
            loop = asyncio.get_event_loop()
            loop.run_until_complete(main())

else:
    # ════════════════════════════════════════════════════════════════
    #   INLINE CONFIG — reads from environment variables
    # ════════════════════════════════════════════════════════════════
    import os
    import sys
    import html
    import urllib.request
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    def _get_cli_port():
        if "--port" in sys.argv:
            try:
                idx = sys.argv.index("--port")
                return int(sys.argv[idx + 1])
            except: pass
        return None

    BOT_TOKEN           = os.environ.get("BOT_TOKEN", "").strip() or "8883399169:AAHLW-iyPQHPMYQVD3ApLc39euvEVPrG1Sw"
    OWNER_ID            = int(os.environ.get("OWNER_ID", "6982820486") or "6982820486")
    SUPPORT_USERNAME    = os.environ.get("SUPPORT_USERNAME", "@Dev").strip() or "@Dev"
    MAX_USERBOTS        = int(os.environ.get("MAX_USERBOTS", "50") or "50")
    TELEGRAM_API_ID     = int(os.environ.get("TELEGRAM_API_ID", "2040") or "2040")
    TELEGRAM_API_HASH   = os.environ.get("TELEGRAM_API_HASH", "b18441a1ff607e10a989891a5462e627").strip() or "b18441a1ff607e10a989891a5462e627"
    PORT                = _get_cli_port() or int(os.environ.get("PORT", os.environ.get("SERVER_PORT", "8080")) or "8080")
    KEEP_ALIVE_HOST     = os.environ.get("KEEP_ALIVE_HOST", "0.0.0.0").strip() or "0.0.0.0"
    KEEP_ALIVE_INTERVAL = max(30, int(os.environ.get("KEEP_ALIVE_INTERVAL", "240") or "240"))
    KEEP_ALIVE_URL      = os.environ.get("KEEP_ALIVE_URL", "").strip()

    # ════════════════════════════════════════════════════════════════
    #   INLINE DATABASE — JSON file-based storage in ./data/
    # ════════════════════════════════════════════════════════════════
    import json
    import threading

    _DB_DIR = os.path.join(os.getcwd(), "data")
    _db_lock = threading.Lock()
    OWNERS_FILE = os.path.join(os.getcwd(), "dev_owners.json")
    PREFIX_FILE = os.path.join(os.getcwd(), "dev_prefixes.json")
    _DEFAULT_PREFIXES = [".", "//"]

    def get_global_owners():
        data = _read_json(OWNERS_FILE, {"owners": []})
        raw = data.get("owners", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
        out = []
        for x in raw:
            try:
                v = int(x)
                if v not in out: out.append(v)
            except: pass
        return sorted(out)

    def save_global_owners(owners_list):
        import time as _t
        clean = sorted({int(x) for x in owners_list})
        _write_json(OWNERS_FILE, {"owners": clean, "updated_at": _t.time()})
        return clean

    def get_global_prefixes():
        data = _read_json(PREFIX_FILE, {"prefixes": list(_DEFAULT_PREFIXES)})
        raw = data.get("prefixes", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
        clean = sorted({str(p).strip() for p in raw if str(p).strip()})
        return clean or list(_DEFAULT_PREFIXES)

    def save_global_prefixes(prefixes_list):
        import time as _t
        clean = sorted({str(p).strip() for p in prefixes_list if str(p).strip()}) or list(_DEFAULT_PREFIXES)
        _write_json(PREFIX_FILE, {"prefixes": clean, "updated_at": _t.time()})
        return clean

    def _db_path(*parts):
        p = os.path.join(_DB_DIR, *parts)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        return p

    def _read_json(path, default):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return default

    def _write_json(path, data):
        with _db_lock:
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, path)

    def user_exists(uid):
        return os.path.isfile(_db_path("users", str(uid), "meta.json"))

    def save_user_meta(uid, data):
        path = _db_path("users", str(uid), "meta.json")
        existing = _read_json(path, {})
        existing.update(data)
        _write_json(path, existing)

    def get_all_users():
        users_dir = os.path.join(_DB_DIR, "users")
        if not os.path.isdir(users_dir):
            return []
        return [d for d in os.listdir(users_dir)
                if os.path.isdir(os.path.join(users_dir, d))]

    def user_count():
        return len(get_all_users())

    def _accts_path(uid):
        return _db_path("users", str(uid), "accounts.json")

    def get_accounts(uid):
        return _read_json(_accts_path(uid), [])

    def get_account(uid, slot):
        for a in get_accounts(uid):
            if a.get("slot") == slot:
                return a
        return None

    def add_account(uid, acct):
        accounts = get_accounts(uid)
        accounts = [a for a in accounts if a.get("slot") != acct.get("slot")]
        accounts.append(acct)
        _write_json(_accts_path(uid), accounts)

    def remove_account(uid, slot):
        accounts = [a for a in get_accounts(uid) if a.get("slot") != slot]
        _write_json(_accts_path(uid), accounts)

    def hosted_count():
        total = 0
        for uid_str in get_all_users():
            for a in get_accounts(uid_str):
                if a.get("hosted"):
                    total += 1
        return total

    def _sudo_path():
        return _db_path("sudo.json")

    def get_sudo_users():
        return _read_json(_sudo_path(), [])

    def add_sudo(uid):
        s = get_sudo_users()
        if uid not in s:
            s.append(uid)
            _write_json(_sudo_path(), s)

    def remove_sudo(uid):
        s = [x for x in get_sudo_users() if x != uid]
        _write_json(_sudo_path(), s)

    def is_sudo(uid, owner_id):
        return uid == owner_id or uid in get_sudo_users()

    def _blocked_path():
        return _db_path("blocked.json")

    def get_blocked():
        return _read_json(_blocked_path(), [])

    def block_user(uid):
        b = get_blocked()
        if uid not in b:
            b.append(uid)
            _write_json(_blocked_path(), b)

    def unblock_user(uid):
        b = [x for x in get_blocked() if x != uid]
        _write_json(_blocked_path(), b)

    def is_blocked(uid):
        return uid in get_blocked()

    import types as _types
    db = _types.SimpleNamespace(
        user_exists=user_exists, save_user_meta=save_user_meta,
        get_all_users=get_all_users, user_count=user_count,
        get_accounts=get_accounts, get_account=get_account,
        add_account=add_account, remove_account=remove_account,
        hosted_count=hosted_count,
        get_sudo_users=get_sudo_users, add_sudo=add_sudo,
        remove_sudo=remove_sudo, is_sudo=is_sudo,
        get_blocked=get_blocked, block_user=block_user,
        unblock_user=unblock_user, is_blocked=is_blocked,
    )

    # ════════════════════════════════════════════════════════════════
    #   INLINE RUNNER — subprocess-based userbot process manager
    # ════════════════════════════════════════════════════════════════
    import subprocess
    import time as _time

    _procs = {}
    _start_times = {}

    def _this_file():
        return os.path.abspath(__file__)

    def _build_env(api_id, api_hash, session_string, owner_id_str):
        env = os.environ.copy()
        env.update({
            "API_ID":           str(api_id),
            "API_HASH":         str(api_hash),
            "SESSION_STRING":   session_string,
            "USERBOT_OWNER_ID": str(owner_id_str),
            "HOSTER_OWNER_ID":  str(OWNER_ID),
            "USERBOT_MODE":     "1",
            "PYTHONIOENCODING": "utf-8",
            "PYTHONUTF8":       "1",
        })
        return env

    def start_userbot(uid, slot, api_id, api_hash, session_string, owner_id_str):
        key = (int(uid), int(slot))
        stop_userbot(uid, slot)
        try:
            env = _build_env(api_id, api_hash, session_string, owner_id_str)
            os.makedirs("userbot_logs", exist_ok=True)
            log_file = open(f"userbot_logs/userbot_{uid}_slot{slot}.log", "a", encoding="utf-8", errors="replace")
            proc = subprocess.Popen(
                [sys.executable, _this_file(), "--userbot"],
                env=env,
                stdout=log_file,
                stderr=log_file,
            )
            _procs[key] = proc
            _start_times[key] = _time.time()
            return True
        except Exception as e:
            print(f"[RUNNER] start_userbot error: {e}")
            return False

    def restart_userbot(uid, slot, api_id, api_hash, session_string, owner_id_str):
        return start_userbot(uid, slot, api_id, api_hash, session_string, owner_id_str)

    def stop_userbot(uid, slot):
        key = (int(uid), int(slot))
        proc = _procs.pop(key, None)
        _start_times.pop(key, None)
        if proc:
            try:
                proc.terminate()
                proc.wait(timeout=5)
            except:
                try: proc.kill()
                except: pass

    def stop_all_for_user(uid):
        keys = [k for k in list(_procs.keys()) if k[0] == int(uid)]
        for k in keys:
            stop_userbot(k[0], k[1])

    def is_running(uid, slot):
        key = (int(uid), int(slot))
        proc = _procs.get(key)
        if not proc:
            return False
        if proc.poll() is not None:
            _procs.pop(key, None)
            _start_times.pop(key, None)
            return False
        return True

    def running_count():
        dead = [k for k, p in list(_procs.items()) if p.poll() is not None]
        for k in dead:
            _procs.pop(k, None)
            _start_times.pop(k, None)
        return len(_procs)

    def get_uptime(uid, slot):
        key = (int(uid), int(slot))
        t = _start_times.get(key)
        if not t:
            return "—"
        e = int(_time.time() - t)
        h, r = divmod(e, 3600)
        m, s = divmod(r, 60)
        return f"{h}h {m}m {s}s"

    runner = _types.SimpleNamespace(
        start_userbot=start_userbot, restart_userbot=restart_userbot,
        stop_userbot=stop_userbot, stop_all_for_user=stop_all_for_user,
        is_running=is_running, running_count=running_count,
        get_uptime=get_uptime,
    )

    # ════════════════════════════════════════════════════════════════
    #   HOSTER BOT CODE
    # ════════════════════════════════════════════════════════════════

    import asyncio
    import logging
    import os
    import time
    import shutil
    from telegram import (
        Update, InlineKeyboardButton, InlineKeyboardMarkup, BotCommand
    )
    from telegram.ext import (
        Application, CommandHandler, MessageHandler, ConversationHandler,
        CallbackQueryHandler, ContextTypes, filters
    )
    from telegram.constants import ParseMode
    from telethon import TelegramClient
    from telethon.sessions import StringSession
    from telethon.errors import (
        SessionPasswordNeededError, PhoneCodeExpiredError,
        PhoneCodeInvalidError, FloodWaitError
    )


    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )
    logger = logging.getLogger(__name__)

    START_TIME = time.time()

    MAX_ACCOUNTS_PER_USER = 3   # max accounts one user can host

    # ════════════════════════════════════════════════════════════════════════════════
    #   KEEP-ALIVE HTTP SERVER + PORTING + WEB URL + PERIODIC DUMMY PINGER
    # ════════════════════════════════════════════════════════════════════════════════

    _keepalive_started = False
    _keepalive_server  = None
    _keepalive_stats   = {
        "pings_sent": 0,
        "external_pings_sent": 0,
        "last_ping_at": 0.0,
        "last_ping_status": "Starting...",
        "last_ping_target": "",
        "last_error": "",
    }

    def _detect_web_url() -> str:
        if KEEP_ALIVE_URL:
            return KEEP_ALIVE_URL.rstrip("/")
        for env_key in ("PUBLIC_URL", "APP_URL", "WEB_URL", "RENDER_EXTERNAL_URL"):
            val = os.environ.get(env_key, "").strip()
            if val:
                if not val.startswith(("http://", "https://")):
                    val = "https://" + val
                return val.rstrip("/")
        for dom_key in ("RAILWAY_PUBLIC_DOMAIN", "KOYEB_PUBLIC_DOMAIN", "SPACE_HOST"):
            val = os.environ.get(dom_key, "").strip()
            if val:
                if not val.startswith(("http://", "https://")):
                    val = "https://" + val
                return val.rstrip("/")
        fly_app = os.environ.get("FLY_APP_NAME", "").strip()
        if fly_app:
            return f"https://{fly_app}.fly.dev"
        replit_doms = os.environ.get("REPLIT_DOMAINS", "").strip()
        if replit_doms:
            first_dom = replit_doms.split(",")[0].strip()
            if first_dom:
                return f"https://{first_dom}".rstrip("/")
        repl_slug = os.environ.get("REPL_SLUG", "").strip()
        repl_owner = os.environ.get("REPL_OWNER", "").strip()
        if repl_slug and repl_owner:
            return f"https://{repl_slug}.{repl_owner}.repl.co"
        return f"http://localhost:{PORT}"

    class _DevKeepAliveHTTPServer(ThreadingHTTPServer):
        allow_reuse_address = True
        daemon_threads = True

    class _KeepAliveHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return  # keep console clean from UptimeRobot polling noise

        def _build_payload(self):
            up_sec = int(time.time() - START_TIME)
            h, r = divmod(up_sec, 3600)
            m, s = divmod(r, 60)
            return {
                "status": "alive",
                "bot": "Dev Premium Hoster",
                "powered_by": "TECH ZONE",
                "port": PORT,
                "web_url": _detect_web_url(),
                "uptime": f"{h}h {m}m {s}s",
                "hosted_userbots": db.hosted_count(),
                "running_userbots": runner.running_count(),
                "keepalive_pings": _keepalive_stats["pings_sent"],
                "external_pings": _keepalive_stats["external_pings_sent"],
                "last_ping_status": _keepalive_stats["last_ping_status"],
                "timestamp": int(time.time()),
            }

        def _send_response(self, head_only: bool = False):
            path = (self.path or "/").split("?", 1)[0].lower()
            payload = self._build_payload()
            if path in ("/ping", "/health", "/alive", "/status"):
                body = json.dumps(payload).encode("utf-8")
                ctype = "application/json; charset=utf-8"
            else:
                html_page = (
                    "<!DOCTYPE html><html><head><meta charset='utf-8'>"
                    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                    "<title>Dev Premium Hoster — Alive</title>"
                    "<style>body{font-family:system-ui,-apple-system,sans-serif;background:#0b1020;"
                    "color:#eef2ff;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0}"
                    ".card{background:#141b33;border:1px solid #28345c;border-radius:16px;padding:28px 32px;"
                    "max-width:460px;width:90%;box-shadow:0 12px 40px rgba(0,0,0,.45)}"
                    ".badge{display:inline-block;background:#10b98122;color:#34d399;border:1px solid #10b98155;"
                    "padding:4px 12px;border-radius:999px;font-size:12px;font-weight:700}"
                    "h1{margin:12px 0 4px;font-size:22px}.sub{color:#94a3b8;font-size:13px;margin-bottom:18px}"
                    ".row{display:flex;justify-content:space-between;padding:8px 0;border-top:1px solid #1e294a;font-size:14px}"
                    "code{background:#0b1020;padding:2px 6px;border-radius:6px;color:#60a5fa}</style></head><body>"
                    f"<div class='card'><span class='badge'>● ALIVE & RUNNING</span>"
                    f"<h1>Dev Premium Hoster</h1><div class='sub'>Powered By TECH ZONE</div>"
                    f"<div class='row'><span>Port</span><b><code>{payload['port']}</code></b></div>"
                    f"<div class='row'><span>Uptime</span><b>{payload['uptime']}</b></div>"
                    f"<div class='row'><span>Userbots Running</span><b>{payload['running_userbots']} / {payload['hosted_userbots']}</b></div>"
                    f"<div class='row'><span>Dummy Self-Pings</span><b>{payload['keepalive_pings']}</b></div>"
                    f"<div class='row'><span>UptimeRobot Endpoint</span><b><code>/ping</code></b></div>"
                    "</div></body></html>"
                )
                body = html_page.encode("utf-8")
                ctype = "text/html; charset=utf-8"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if not head_only:
                self.wfile.write(body)

        def do_GET(self):
            self._send_response(head_only=False)

        def do_HEAD(self):
            self._send_response(head_only=True)

    def _dummy_ping_once(url: str) -> str:
        req = urllib.request.Request(url, headers={"User-Agent": "DevKeepAlive/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return f"HTTP {resp.status}"

    def _keepalive_pinger_loop():
        time.sleep(5)
        while True:
            local_url = f"http://127.0.0.1:{PORT}/ping"
            try:
                st = _dummy_ping_once(local_url)
                _keepalive_stats["pings_sent"] += 1
                _keepalive_stats["last_ping_at"] = time.time()
                _keepalive_stats["last_ping_status"] = st
                _keepalive_stats["last_ping_target"] = local_url
                _keepalive_stats["last_error"] = ""
            except Exception as e:
                _keepalive_stats["last_ping_at"] = time.time()
                _keepalive_stats["last_ping_status"] = "ERR"
                _keepalive_stats["last_error"] = str(e)[:120]
            ext_base = _detect_web_url()
            if ext_base.startswith(("http://", "https://")) and not any(
                h in ext_base for h in ("://localhost", "://127.0.0.1", "://0.0.0.0")
            ):
                ext_ping = f"{ext_base}/ping"
                try:
                    st_ext = _dummy_ping_once(ext_ping)
                    _keepalive_stats["external_pings_sent"] += 1
                    _keepalive_stats["last_ping_status"] = st_ext
                    _keepalive_stats["last_ping_target"] = ext_ping
                except Exception as e:
                    _keepalive_stats["last_error"] = str(e)[:120]
            time.sleep(KEEP_ALIVE_INTERVAL)

    def start_keep_alive_server():
        global _keepalive_started, _keepalive_server
        if _keepalive_started:
            return
        try:
            _keepalive_server = _DevKeepAliveHTTPServer((KEEP_ALIVE_HOST, PORT), _KeepAliveHandler)
            srv_thread = threading.Thread(target=_keepalive_server.serve_forever, daemon=True, name="KeepAliveHTTP")
            srv_thread.start()
            ping_thread = threading.Thread(target=_keepalive_pinger_loop, daemon=True, name="KeepAlivePinger")
            ping_thread.start()
            _keepalive_started = True
            web_url = _detect_web_url()
            logger.info(f"🌐  Keep-Alive Server: http://{KEEP_ALIVE_HOST}:{PORT}")
            logger.info(f"🔗  UptimeRobot URL  : {web_url}/ping")
        except Exception as e:
            logger.error(f"[KEEP-ALIVE] Could not start on {KEEP_ALIVE_HOST}:{PORT} -> {e}")

    # ─── CONVERSATION STATES ──────────────────────────────────────────────────────
    ASK_PHONE, ASK_CODE, ASK_2FA = range(3)

    # ─── PENDING LOGINS ───────────────────────────────────────────────────────────
    pending_logins: dict = {}


    # ════════════════════════════════════════════════════════════════════════════════
    #   FONT STYLES
    # ════════════════════════════════════════════════════════════════════════════════

    def bold_serif(t: str) -> str:
        result = ""
        for c in t:
            if 'A' <= c <= 'Z': result += chr(ord(c) - ord('A') + 0x1D400)
            elif 'a' <= c <= 'z': result += chr(ord(c) - ord('a') + 0x1D41A)
            elif '0' <= c <= '9': result += chr(ord(c) - ord('0') + 0x1D7CE)
            else: result += c
        return result

    def italic_serif(t: str) -> str:
        special = {'h': '𝒽', 'e': '𝑒', 'i': '𝑖', 'j': '𝑗'}
        result = ""
        for c in t:
            if c in special: result += special[c]
            elif 'A' <= c <= 'Z': result += chr(ord(c) - ord('A') + 0x1D434)
            elif 'a' <= c <= 'z': result += chr(ord(c) - ord('a') + 0x1D44E)
            else: result += c
        return result

    def script(t: str) -> str:
        result = ""
        for c in t:
            if 'A' <= c <= 'Z': result += chr(ord(c) - ord('A') + 0x1D4D0)
            elif 'a' <= c <= 'z': result += chr(ord(c) - ord('a') + 0x1D4EA)
            else: result += c
        return result

    def double_struck(t: str) -> str:
        special_map = {'C': 'ℂ', 'H': 'ℍ', 'N': 'ℕ', 'P': 'ℙ', 'Q': 'ℚ', 'R': 'ℝ', 'Z': 'ℤ'}
        result = ""
        for c in t:
            if c in special_map: result += special_map[c]
            elif 'A' <= c <= 'Z': result += chr(ord(c) - ord('A') + 0x1D538)
            elif 'a' <= c <= 'z': result += chr(ord(c) - ord('a') + 0x1D552)
            elif '0' <= c <= '9': result += chr(ord(c) - ord('0') + 0x1D7D8)
            else: result += c
        return result

    def sans_bold(t: str) -> str:
        result = ""
        for c in t:
            if 'A' <= c <= 'Z': result += chr(ord(c) - ord('A') + 0x1D5D4)
            elif 'a' <= c <= 'z': result += chr(ord(c) - ord('a') + 0x1D5EE)
            elif '0' <= c <= '9': result += chr(ord(c) - ord('0') + 0x1D7EC)
            else: result += c
        return result

    def mono(t: str) -> str:
        result = ""
        for c in t:
            if 'A' <= c <= 'Z': result += chr(ord(c) - ord('A') + 0x1D670)
            elif 'a' <= c <= 'z': result += chr(ord(c) - ord('a') + 0x1D68A)
            elif '0' <= c <= '9': result += chr(ord(c) - ord('0') + 0x1D7F6)
            else: result += c
        return result

    def fraktur(t: str) -> str:
        special = {'C': 'ℭ', 'H': 'ℌ', 'I': 'ℑ', 'R': 'ℜ', 'Z': 'ℨ'}
        result = ""
        for c in t:
            if c in special: result += special[c]
            elif 'A' <= c <= 'Z': result += chr(ord(c) - ord('A') + 0x1D504)
            elif 'a' <= c <= 'z': result += chr(ord(c) - ord('a') + 0x1D51E)
            else: result += c
        return result

    def bold_italic_serif(t: str) -> str:
        result = ""
        for c in t:
            if 'A' <= c <= 'Z': result += chr(ord(c) - ord('A') + 0x1D468)
            elif 'a' <= c <= 'z': result += chr(ord(c) - ord('a') + 0x1D482)
            else: result += c
        return result

    DIV  = "━━━━━━━━━━━━━━━━━━━━━━━━━━"
    DIV2 = "·͜·͜·͜·͜·͜·͜·͜·͜·͜·͜·͜·͜·͜·͜·͜·͜·͜·"
    DIV3 = "⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯⋯"
    TOP  = "╔══════════════════════════╗"
    BOT  = "╚══════════════════════════╝"
    MID  = "╠══════════════════════════╣"


    # ════════════════════════════════════════════════════════════════════════════════
    #   SAFE MESSAGE SENDER — FIXES WrongEntities / byte offset ERRORS
    # ════════════════════════════════════════════════════════════════════════════════
    # Unicode math characters (bold serif, fraktur etc.) are 4 bytes in UTF-8 but
    # 2 code units in UTF-16. When mixed with Markdown parse mode, Telegram's Bot
    # API miscalculates entity offsets → "WrongEntities" / "byte offset" error.
    # This wrapper catches the error and retries with parse_mode=None.

    async def _safe_reply(target, text, parse_mode=None, **kwargs):
        """Send/reply with auto-fallback when Unicode fonts break Markdown parsing."""
        try:
            return await target(text, parse_mode=parse_mode, **kwargs)
        except Exception as e:
            err_str = str(e).lower()
            if any(k in err_str for k in ["entities", "byte offset", "can't parse", "character"]):
                try:
                    return await target(text, parse_mode=None, **kwargs)
                except Exception:
                    # Strip all markdown and retry
                    import re as _re_safe
                    clean = _re_safe.sub(r'[_*`\[\]]', '', text)
                    return await target(clean, parse_mode=None, **kwargs)
            raise


    # ════════════════════════════════════════════════════════════════════════════════
    #   HELPERS
    # ════════════════════════════════════════════════════════════════════════════════

    def is_owner(uid): return uid == OWNER_ID
    def is_premium(uid): return is_owner(uid) or db.is_sudo(uid, OWNER_ID)

    def uptime_str():
        e = int(time.time() - START_TIME)
        h, r = divmod(e, 3600); m, s = divmod(r, 60)
        return f"{h}h {m}m {s}s"

    def _phone_label(acct: dict) -> str:
        phone = acct.get("phone", "")
        return phone if phone else f"Account #{acct.get('slot', 0) + 1}"

    async def owner_only(update: Update) -> bool:
        if not is_owner(update.effective_user.id):
            await update.message.reply_text(
                f"{TOP}\n║  🔒  {bold_serif('Access Denied')}  🔒  ║\n{BOT}\n\n"
                f"{script('This command is restricted to')}\n👑 {sans_bold('Owners Only')}",
                parse_mode=None,
            )
            return False
        return True

    async def premium_only(update: Update) -> bool:
        if not is_premium(update.effective_user.id):
            await update.message.reply_text(
                f"🌟 {bold_serif('Premium Required')}\n\n"
                f"{script('This feature is for')}\n"
                f"👑 {sans_bold('Owners')} & {sans_bold('Premium Users')} {script('only')}\n\n"
                f"📩 {mono('Contact:')} {SUPPORT_USERNAME}",
                parse_mode=None,
            )
            return False
        return True

    async def check_blocked(update: Update) -> bool:
        if db.is_blocked(update.effective_user.id):
            await update.message.reply_text(
                f"🚫 {bold_serif('You have been Blocked')}\n\n"
                f"{script('Contact support to appeal.')}",
                parse_mode=None,
            )
            return False
        return True

    async def cleanup_pending(uid: int):
        data = pending_logins.pop(uid, None)
        if data and data.get("client"):
            try: await data["client"].disconnect()
            except: pass


    # ════════════════════════════════════════════════════════════════════════════════
    #   /start
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await check_blocked(update): return
        uid  = update.effective_user.id
        name = update.effective_user.first_name or "User"

        if not db.user_exists(uid):
            db.save_user_meta(uid, {"first_name": name, "joined_at": int(time.time())})

        accounts = db.get_accounts(uid)
        hosted   = [a for a in accounts if a.get("hosted")]
        running  = [a for a in hosted if runner.is_running(uid, a["slot"])]

        if hosted:
            status_line = (
                f"\n📱 {fraktur('Accounts')} : {mono(str(len(hosted)))} hosted  "
                f"| {mono(str(len(running)))} running"
            )
        else:
            status_line = f"\n⚪ {fraktur('Userbot')}: {italic_serif('Not hosted yet')}"

        keyboard = [
            [
                InlineKeyboardButton("🚀  𝗛𝗼𝘀𝘁 𝗠𝘆 𝗨𝘀𝗲𝗿𝗯𝗼𝘁", callback_data="host"),
                InlineKeyboardButton("📋  𝗖𝗼𝗺𝗺𝗮𝗻𝗱𝘀",        callback_data="commands"),
            ],
            [
                InlineKeyboardButton("📊  𝗦𝘁𝗮𝘁𝘂𝘀",   callback_data="status"),
                InlineKeyboardButton("🗑️  𝗟𝗼𝗴𝗼𝘂𝘁",   callback_data="menu_logout"),
            ],
            [
                InlineKeyboardButton("📞  𝗦𝘂𝗽𝗽𝗼𝗿𝘁",          callback_data="support"),
                InlineKeyboardButton("❓  𝗛𝗲𝗹𝗽 & 𝗚𝘂𝗶𝗱𝗲", callback_data="help"),
            ],
        ]

        text = (
            f"{TOP}\n"
            f"║   🤖  {double_struck('Dev Premium Hoster')}   🤖   ║\n"
            f"{BOT}\n\n"
            f"🌟 {script('Welcome back')}, {bold_serif(name)}!\n\n"
            f"{DIV}\n"
            f"⚡ {sans_bold('Version')}  : {mono('Advance V2')}\n"
            f"📦 {sans_bold('Commands')} : {mono('500+')}\n"
            f"⚔️ {sans_bold('Raids')}    : {mono('16 Types  400+ Texts')}\n"
            f"{DIV}\n"
            f"🪪 {fraktur('Your ID')} : `{uid}`"
            f"{status_line}\n\n"
            f"{italic_serif('Select an option below')} 👇"
        )
        await update.message.reply_text(
            text, parse_mode=None,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /help
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await check_blocked(update): return
        text = (
            f"❓ {double_struck('Help')} & {double_struck('Commands')}\n"
            f"{DIV}\n\n"
            f"{'━'*3} {sans_bold('User Commands')} {'━'*3}\n\n"
            f"🔹 {mono('/start')}       {script('Grand Welcome Screen')}\n"
            f"🔹 {mono('/help')}        {script('This Help Menu')}\n"
            f"🔹 {mono('/commands')}    {script('Userbot Features List')}\n"
            f"🔹 {mono('/host')}        {script('Add & Deploy Account')}\n"
            f"🔹 {mono('/myaccounts')}  {script('Manage All Accounts')}\n"
            f"🔹 {mono('/status')}      {script('Check All Userbots')}\n"
            f"🔹 {mono('/restart')}     {script('Restart Userbot')}\n"
            f"🔹 {mono('/logout')}      {script('Logout an Account')}\n"
            f"🔹 {mono('/support')}     {script('Contact Admin')}\n\n"
            f"{DIV}\n"
            f"{'━'*3} {sans_bold('Premium Commands')} {'━'*3}\n\n"
            f"🔸 {mono('/supportraid')} {bold_italic_serif('Pro Support Raid')}\n\n"
            f"{DIV}\n"
            f"{'━'*3} 👑 {sans_bold('Owner Commands')} {'━'*3}\n\n"
            f"🔺 {mono('/restartall')}    {fraktur('Restart All Userbots')}\n"
            f"🔺 {mono('/refresh')}       {fraktur('Refresh Bot State')}\n"
            f"🔺 {mono('/sudolist')}      {fraktur('Manage Sudo Users')}\n"
            f"🔺 {mono('/setdp')}         {fraktur('Set Display Photo')}\n"
            f"🔺 {mono('/block')}         {fraktur('Block a User')}\n"
            f"🔺 {mono('/unblock')}       {fraktur('Unblock a User')}\n"
            f"🔺 {mono('/blockeduser')}   {fraktur('View Blocked List')}\n"
            f"🔺 {mono('/own')}           {fraktur('Global Userbot Owner')}\n"
            f"🔺 {mono('/setprefix')}     {fraktur('Change Userbot Prefix')}\n"
            f"🔺 {mono('/keepalive')}     {fraktur('Web URL & Keep-Alive')}\n"
            f"🔺 {mono('/stats')}         {fraktur('Bot Statistics')}\n"
            f"🔺 {mono('/secretfunction')} {fraktur('Secret Commands')}\n"
            f"{DIV}"
        )
        await update.message.reply_text(text, parse_mode=None)


    # ════════════════════════════════════════════════════════════════════════════════
    #   /commands
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_commands(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await check_blocked(update): return
        text = (
            f"⚡ {double_struck('Dev Advance V2')} — {script('Userbot Features')}\n"
            f"{DIV}\n\n"
            f"⚔️ {bold_serif('Raid & Fight')} {italic_serif('(16 Types  400+ Texts)')}\n"
            f"{mono('.attack .roast .diss .war .savage')}\n"
            f"{mono('.ultra .godwar .combo .troll .shame')}\n"
            f"{mono('.fire .devil .karma .ghost .legend .doom')}\n\n"
            f"🔁 {bold_serif('Auto-Reply')}\n"
            f"{mono('.reply .rreply .flag .hrreply .replygod .replydev')}\n\n"
            f"💥 {bold_serif('Spam & Spray')}\n"
            f"{mono('.spray .stopspray .spam .addspam .clearspam')}\n\n"
            f"🛠️ {bold_serif('Utility')}\n"
            f"{mono('.ping .alive .id .info .uptime .tts .qr .ytdl')}\n\n"
            f"🎭 {bold_serif('Profile')}\n"
            f"{mono('.setname .setbio .setpp .copy .normal')}\n\n"
            f"🛡️ {bold_serif('Group Management')}\n"
            f"{mono('.ban .unban .mute .unmute .kick .promote .demote')}\n\n"
            f"👁️ {bold_serif('Anti-Delete & Reaction')}\n"
            f"{mono('.antidel .autoreact .fastgc')}\n\n"
            f"🎲 {bold_serif('Fun & Clone')}\n"
            f"{mono('.clone .stopclone .addbots .notes')}\n\n"
            f"{DIV}\n"
            f"📦 {sans_bold('Total')}: {double_struck('500+')} {script('Commands')}  •  "
            f"{script('Prefix')}: {mono('.')}\n\n"
            f"🚀 {script('Deploy Yours')} → /host"
        )
        await update.message.reply_text(text, parse_mode=None)


    # ════════════════════════════════════════════════════════════════════════════════
    #   /host — Phone + OTP Login Flow  (supports multiple accounts)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_host_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if update.callback_query:
            await update.callback_query.answer()
            reply = update.callback_query.message.reply_text
        else:
            reply = update.message.reply_text

        if not await check_blocked(update): return ConversationHandler.END
        uid = update.effective_user.id

        accounts = db.get_accounts(uid)
        hosted   = [a for a in accounts if a.get("hosted")]
        if len(hosted) >= MAX_ACCOUNTS_PER_USER:
            await reply(
                f"📱 {bold_serif('Account Limit Reached')}\n\n"
                f"{script('You already have')} {mono(str(len(hosted)))} {script('accounts hosted.')}\n"
                f"📌 {italic_serif('Maximum:')} {mono(str(MAX_ACCOUNTS_PER_USER))} {italic_serif('per user')}\n\n"
                f"🗑️ {script('Logout an account first:')} /logout",
                parse_mode=None,
            )
            return ConversationHandler.END

        total = db.hosted_count()
        if total >= MAX_USERBOTS and not is_premium(uid):
            await reply(
                f"😔 {sans_bold('Slots Full')} ({total}/{MAX_USERBOTS})\n\n"
                f"{script('Contact')} {SUPPORT_USERNAME} {script('to get a slot.')}",
                parse_mode=None,
            )
            return ConversationHandler.END

        await cleanup_pending(uid)

        extra = f"\n\n📱 {italic_serif('Account')} {mono(str(len(hosted)+1))} {italic_serif('of')} {mono(str(MAX_ACCOUNTS_PER_USER))}" if hosted else ""

        await reply(
            f"{TOP}\n"
            f"║  🚀  {bold_serif('Deploy Your Userbot')}  🚀  ║\n"
            f"{BOT}\n\n"
            f"📱 {sans_bold('Step 1 of 3')}\n"
            f"{DIV3}\n"
            f"{script('Enter your Telegram Phone Number')}\n\n"
            f"🌍 {fraktur('Format')}: {mono('+91XXXXXXXXXX')}\n"
            f"_(with country code)_{extra}\n\n"
            f"🔴 {italic_serif('Send /cancel to abort')}",
            parse_mode=None,
        )
        return ASK_PHONE


    async def host_got_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
        uid   = update.effective_user.id
        phone = update.message.text.strip()
        digits = phone.replace("+", "").replace(" ", "").replace("-", "")
        if not digits.isdigit() or len(digits) < 7:
            await update.message.reply_text(
                f"❌ {bold_serif('Invalid Number')}\n\n"
                f"{script('Please enter in format')}: {mono('+91XXXXXXXXXX')}",
                parse_mode=None,
            )
            return ASK_PHONE

        msg = await update.message.reply_text(
            f"⏳ {sans_bold('Sending OTP to Telegram')}... 📨"
        )
        try:
            client = TelegramClient(StringSession(), TELEGRAM_API_ID, TELEGRAM_API_HASH)
            await client.connect()
            result = await client.send_code_request(phone)
            pending_logins[uid] = {
                "client": client,
                "phone":  phone,
                "phone_code_hash": result.phone_code_hash,
            }
            await msg.edit_text(
                f"{TOP}\n"
                f"║  📨  {bold_serif('OTP Sent Successfully')}  📨  ║\n"
                f"{BOT}\n\n"
                f"📱 {fraktur('Number')}: {mono(phone)}\n\n"
                f"📩 {sans_bold('Step 2 of 3')}\n"
                f"{DIV3}\n"
                f"{script('Enter the Login Code from your Telegram app')}\n\n"
                f"💡 {italic_serif('Tip: Send with spaces to avoid auto-forward')}\n"
                f"    {mono('Example')}: {bold_serif('1 2 3 4 5')}",
                parse_mode=None,
            )
            return ASK_CODE
        except FloodWaitError as e:
            await cleanup_pending(uid)
            await msg.edit_text(
                f"⏳ {sans_bold('Flood Wait!')} Try again after {mono(str(e.seconds) + 's')}."
            )
            return ConversationHandler.END
        except Exception as e:
            await cleanup_pending(uid)
            await msg.edit_text(
                f"❌ {bold_serif('Error')}\n{mono(str(e)[:120])}\n\n{script('Try again:')} /host",
                parse_mode=None,
            )
            return ConversationHandler.END


    async def host_got_code(update: Update, context: ContextTypes.DEFAULT_TYPE):
        uid  = update.effective_user.id
        code = update.message.text.strip().replace(" ", "")

        pending = pending_logins.get(uid)
        if not pending:
            await update.message.reply_text(
                f"❌ {sans_bold('Session expired. Try /host again.')}"
            )
            return ConversationHandler.END

        client: TelegramClient = pending["client"]
        phone: str = pending["phone"]
        hash_: str = pending["phone_code_hash"]

        msg = await update.message.reply_text(f"🔐 {sans_bold('Verifying OTP')}...")
        try:
            await client.sign_in(phone, code, phone_code_hash=hash_)
            session_string = client.session.save()
            await client.disconnect()
            pending_logins.pop(uid, None)
            await _deploy_userbot(update, context, uid, session_string, phone, msg)
            return ConversationHandler.END

        except SessionPasswordNeededError:
            await msg.edit_text(
                f"{TOP}\n║  🔒  {bold_serif('2FA Detected')}  🔒  ║\n{BOT}\n\n"
                f"🛡️ {sans_bold('Step 3 of 3')}\n{DIV3}\n"
                f"{script('Your account has Two-Step Verification')}\n\n"
                f"🔑 {fraktur('Enter your 2FA Password')}:",
                parse_mode=None,
            )
            return ASK_2FA

        except PhoneCodeInvalidError:
            await msg.edit_text(
                f"❌ {bold_serif('Wrong Code!')} Enter again:\n\n"
                f"💡 {mono('With spaces')}: {bold_serif('1 2 3 4 5')}",
                parse_mode=None,
            )
            return ASK_CODE

        except PhoneCodeExpiredError:
            await cleanup_pending(uid)
            await msg.edit_text(
                f"⏳ {sans_bold('Code Expired!')} Try /host again.",
                parse_mode=None,
            )
            return ConversationHandler.END

        except Exception as e:
            await cleanup_pending(uid)
            await msg.edit_text(
                f"❌ {bold_serif('Error')}\n{mono(str(e)[:120])}\n\nTry /host again.",
                parse_mode=None,
            )
            return ConversationHandler.END


    async def host_got_2fa(update: Update, context: ContextTypes.DEFAULT_TYPE):
        uid      = update.effective_user.id
        password = update.message.text.strip()
        pending  = pending_logins.get(uid)
        if not pending:
            await update.message.reply_text("❌ Session expired. Please run /host again.")
            return ConversationHandler.END

        client: TelegramClient = pending["client"]
        phone: str = pending.get("phone", "")
        msg = await update.message.reply_text(f"🔐 {sans_bold('Verifying 2FA Password')}...")
        try:
            await client.sign_in(password=password)
            session_string = client.session.save()
            await client.disconnect()
            pending_logins.pop(uid, None)
            await _deploy_userbot(update, context, uid, session_string, phone, msg)
            return ConversationHandler.END
        except Exception as e:
            await cleanup_pending(uid)
            await msg.edit_text(
                f"❌ {bold_serif('Wrong 2FA Password')}\n"
                f"{mono(str(e)[:120])}\n\nTry /host again.",
                parse_mode=None,
            )
            return ConversationHandler.END


    async def _deploy_userbot(update, context, uid, session_string, phone, msg):
        name     = update.effective_user.first_name or "User"
        accounts = db.get_accounts(uid)
        existing = {a.get("slot") for a in accounts}
        slot = 0
        while slot in existing:
            slot += 1
        acc_num = slot + 1

        await msg.edit_text(
            f"⏳ {double_struck('Deploying Account')} #{acc_num}... 🔄\n{DIV2}"
        )
        ok = runner.start_userbot(
            uid, slot, str(TELEGRAM_API_ID), TELEGRAM_API_HASH, session_string, str(uid),
        )
        if ok:
            # ── Save account to DB immediately so health-check can revive it ──
            db.save_user_meta(uid, {"first_name": name})
            db.add_account(uid, {
                "slot":           slot,
                "session_string": session_string,
                "hosted":         True,
                "hosted_at":      int(time.time()),
                "phone":          phone,
            })

            # ── Wait 4 seconds then verify process is actually still running ──
            await msg.edit_text(
                f"⏳ {double_struck('Verifying Account')} #{acc_num}... 🔍\n{DIV2}"
            )
            await asyncio.sleep(4)

            actually_running = runner.is_running(uid, slot)

            if actually_running:
                await msg.edit_text(
                    f"{TOP}\n║  🎉  {bold_serif('Deploy Successful')}  🎉  ║\n{BOT}\n\n"
                    f"✅ {sans_bold('Account')} : {mono('#' + str(acc_num))}\n"
                    f"📱 {sans_bold('Phone')}   : {mono(phone if phone else 'N/A')}\n"
                    f"⚡ {sans_bold('Version')} : {mono('Dev Advance V2')}\n"
                    f"📦 {sans_bold('Commands')}: {mono('500+')}\n\n"
                    f"{DIV}\n"
                    f"🔹 {italic_serif('Send')} {mono('.alive')} {italic_serif('in any chat')}\n"
                    f"🔹 /myaccounts {italic_serif('to view all accounts')}\n"
                    f"🔹 /host {italic_serif('to add another account')}",
                    parse_mode=None,
                )
            else:
                # Process crashed — try to read log for reason
                log_path = f"userbot_logs/userbot_{uid}_slot{slot}.log"
                crash_reason = ""
                try:
                    with open(log_path, "r", encoding="utf-8", errors="replace") as lf:
                        lines = lf.readlines()
                    # Get last 5 non-empty lines
                    tail = [l.strip() for l in lines if l.strip()][-5:]
                    if tail:
                        crash_reason = "\n".join(tail)
                except Exception:
                    pass

                reason_block = (
                    f"\n\n📋 {bold_serif('Log')}:\n{mono(crash_reason[:300])}"
                    if crash_reason else ""
                )
                await msg.edit_text(
                    f"{TOP}\n║  ⚠️  {bold_serif('Deploy Warning')}  ⚠️  ║\n{BOT}\n\n"
                    f"📱 {sans_bold('Account')} #{acc_num} {italic_serif('saved but process crashed.')}\n\n"
                    f"{script('Possible reasons:')}\n"
                    f"• {fraktur('Missing Python packages (telethon, gtts, qrcode, yt-dlp, requests)')}\n"
                    f"• {fraktur('Session invalid / banned by Telegram')}\n"
                    f"• {fraktur('Wrong API_ID or API_HASH')}\n"
                    f"{reason_block}\n\n"
                    f"🔄 {italic_serif('Bot health-check karega aur isko dobara start karega.')}\n"
                    f"📩 {sans_bold('Support')}: {SUPPORT_USERNAME}",
                    parse_mode=None,
                )
        else:
            await msg.edit_text(
                f"❌ {bold_serif('Deploy Failed')}\n\n"
                f"{script('Possible reasons:')}\n"
                f"• {fraktur('Account banned by Telegram')}\n"
                f"• {fraktur('Server error')}\n\n"
                f"📩 {sans_bold('Support')}: {SUPPORT_USERNAME}",
                parse_mode=None,
            )


    async def host_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
        await cleanup_pending(update.effective_user.id)
        await update.message.reply_text(
            f"🚫 {bold_serif('Login Cancelled')}\n\n"
            f"{script('Use /host to try again anytime.')}"
        )
        return ConversationHandler.END


    # ════════════════════════════════════════════════════════════════════════════════
    #   /myaccounts — list all accounts with inline manage buttons
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_myaccounts(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await check_blocked(update): return
        uid      = update.effective_user.id
        accounts = db.get_accounts(uid)
        hosted   = [a for a in accounts if a.get("hosted")]

        if not hosted:
            keyboard = [[InlineKeyboardButton("🚀 Host My First Userbot", callback_data="host")]]
            await update.message.reply_text(
                f"📱 {bold_serif('No Accounts Hosted Yet')}\n\n"
                f"{script('Get started with /host')}\n"
                f"{italic_serif('Host up to')} {mono(str(MAX_ACCOUNTS_PER_USER))} {italic_serif('accounts!')}",
                parse_mode=None,
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
            return

        lines = []
        keyboard = []
        for acct in hosted:
            slot   = acct.get("slot", 0)
            alive  = runner.is_running(uid, slot)
            uptime = runner.get_uptime(uid, slot) if alive else None
            icon   = "🟢" if alive else "🔴"
            phone  = _phone_label(acct)
            up_str = f"  ⏱️ {uptime}" if uptime else ""
            lines.append(
                f"{icon} {bold_serif('Acc #' + str(slot+1))} — {mono(phone)}{up_str}"
            )
            row = []
            if alive:
                row.append(InlineKeyboardButton(f"🔄 Restart #{slot+1}", callback_data=f"restart_acc_{slot}"))
            else:
                row.append(InlineKeyboardButton(f"▶️ Start #{slot+1}",   callback_data=f"start_acc_{slot}"))
            row.append(InlineKeyboardButton(f"🗑️ Logout #{slot+1}", callback_data=f"logout_acc_{slot}"))
            keyboard.append(row)

        if len(hosted) < MAX_ACCOUNTS_PER_USER:
            keyboard.append([InlineKeyboardButton("➕ Add Another Account", callback_data="add_acc")])

        header = (
            f"{TOP}\n"
            f"║  📱  {double_struck('My Accounts')} ({len(hosted)}/{MAX_ACCOUNTS_PER_USER})  📱  ║\n"
            f"{BOT}\n\n"
        )
        body = "\n".join(lines)
        footer = f"\n\n{DIV}\n🔹 /host {italic_serif('— add account')}"

        await update.message.reply_text(
            header + body + footer,
            parse_mode=None,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /status
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await check_blocked(update): return
        uid      = update.effective_user.id
        accounts = db.get_accounts(uid)
        hosted   = [a for a in accounts if a.get("hosted")]

        if not hosted:
            await update.message.reply_text(
                f"❌ {bold_serif('No Userbot Found')}\n\n"
                f"{script('Deploy one using')} /host",
                parse_mode=None,
            )
            return

        import datetime
        lines = []
        for acct in hosted:
            slot     = acct.get("slot", 0)
            alive    = runner.is_running(uid, slot)
            uptime   = runner.get_uptime(uid, slot) if alive else "—"
            hosted_at = acct.get("hosted_at", 0)
            since = datetime.datetime.fromtimestamp(hosted_at).strftime("%d %b %Y  %H:%M") if hosted_at else "—"
            icon = "🟢" if alive else "🔴"
            phone = _phone_label(acct)
            lines.append(
                f"{icon} {sans_bold('Account #' + str(slot+1))} — {mono(phone)}\n"
                f"   ⏱️ {italic_serif('Uptime')} : {mono(uptime)}\n"
                f"   📅 {italic_serif('Hosted')} : {mono(since)}"
            )

        footer = ""
        if any(not runner.is_running(uid, a["slot"]) for a in hosted):
            footer = f"\n\n🔄 {italic_serif('Use /restart to revive stopped accounts.')}"

        await update.message.reply_text(
            f"{TOP}\n║  📊  {double_struck('Userbot Status')}  📊  ║\n{BOT}\n\n"
            + "\n\n".join(lines) +
            f"\n\n{DIV}"
            f"\n⚡ {sans_bold('Version')} : {mono('Dev Advance V2')}"
            f"{footer}",
            parse_mode=None,
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /restart  (single → restart; multiple → show selection)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_restart(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await check_blocked(update): return
        uid      = update.effective_user.id
        accounts = db.get_accounts(uid)
        hosted   = [a for a in accounts if a.get("hosted")]

        if not hosted:
            await update.message.reply_text(
                f"❌ {bold_serif('No Userbot Found.')} {script('Use /host first.')}",
                parse_mode=None,
            )
            return

        if len(hosted) == 1:
            acct = hosted[0]
            slot = acct["slot"]
            await _do_restart(update, uid, slot, acct)
            return

        # Multiple accounts — show selection
        keyboard = []
        for acct in hosted:
            slot  = acct["slot"]
            phone = _phone_label(acct)
            alive = runner.is_running(uid, slot)
            icon  = "🟢" if alive else "🔴"
            keyboard.append([
                InlineKeyboardButton(
                    f"{icon} Restart #{slot+1} — {phone}",
                    callback_data=f"restart_acc_{slot}",
                )
            ])
        keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel_action")])

        await update.message.reply_text(
            f"🔄 {bold_serif('Which account to restart?')}\n\n"
            f"{script('Select below')} 👇",
            parse_mode=None,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


    async def _do_restart(update_or_query, uid, slot, acct):
        """Actually restart a specific slot. Works for both message and callback."""
        is_cb = hasattr(update_or_query, "callback_query") and update_or_query.callback_query
        if is_cb:
            msg_obj = update_or_query.callback_query.message
            send = msg_obj.reply_text
        else:
            send = update_or_query.message.reply_text

        msg = await send(f"🔄 {sans_bold('Restarting Account')} #{slot+1}...")
        ok = runner.restart_userbot(
            uid, slot, str(TELEGRAM_API_ID), TELEGRAM_API_HASH,
            acct.get("session_string", ""), str(uid),
        )
        if ok:
            await msg.edit_text(
                f"✅ {double_struck('Account #' + str(slot+1) + ' Restarted')}!\n\n"
                f"🟢 {sans_bold('Status')}: {script('Running')}\n"
                f"⚡ {italic_serif('Test with')} {mono('.alive')}",
                parse_mode=None,
            )
        else:
            await msg.edit_text(
                f"❌ {bold_serif('Restart Failed')}\n\n"
                f"📩 {script('Contact')} {SUPPORT_USERNAME}",
                parse_mode=None,
            )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /logout  (single → confirm; multiple → show selection)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_logout(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await check_blocked(update): return
        uid      = update.effective_user.id
        accounts = db.get_accounts(uid)
        hosted   = [a for a in accounts if a.get("hosted")]

        if not hosted:
            await update.message.reply_text(
                f"❌ {italic_serif('No active userbot found.')}"
            )
            return

        if len(hosted) == 1:
            acct = hosted[0]
            slot = acct["slot"]
            phone = _phone_label(acct)
            keyboard = [[
                InlineKeyboardButton("✅ Yes, Logout", callback_data=f"confirm_logout_{slot}"),
                InlineKeyboardButton("❌ Cancel",      callback_data="cancel_action"),
            ]]
            await update.message.reply_text(
                f"⚠️ {bold_serif('Logout Confirmation')}\n\n"
                f"📱 {sans_bold('Account')} : {mono(phone)}\n\n"
                f"{script('Logging out will delete the session.')}\n"
                f"{italic_serif('Use /host to re-deploy anytime.')}",
                parse_mode=None,
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
            return

        # Multiple accounts — show selection
        keyboard = []
        for acct in hosted:
            slot  = acct["slot"]
            phone = _phone_label(acct)
            alive = runner.is_running(uid, slot)
            icon  = "🟢" if alive else "🔴"
            keyboard.append([
                InlineKeyboardButton(
                    f"{icon} Logout #{slot+1} — {phone}",
                    callback_data=f"logout_acc_{slot}",
                )
            ])
        keyboard.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel_action")])

        await update.message.reply_text(
            f"🗑️ {bold_serif('Which Account Do You Want to Logout?')}\n\n"
            f"{script('Select below')} 👇",
            parse_mode=None,
            reply_markup=InlineKeyboardMarkup(keyboard),
        )


    async def _do_logout(uid, slot):
        """Actually perform logout for a slot."""
        runner.stop_userbot(uid, slot)
        db.remove_account(uid, slot)
        session_dir = f"data/sessions/{uid}/{slot}"
        shutil.rmtree(session_dir, ignore_errors=True)


    # ════════════════════════════════════════════════════════════════════════════════
    #   /support
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await check_blocked(update): return
        await update.message.reply_text(
            f"{TOP}\n║  📞  {double_struck('Support Center')}  📞  ║\n{BOT}\n\n"
            f"👤 {sans_bold('Admin')}    : {SUPPORT_USERNAME}\n"
            f"⚡ {sans_bold('Response')} : {script('Fast')}\n\n"
            f"{DIV}\n"
            f"🔧 {bold_serif('Try these first:')}\n\n"
            f"🔹 /myaccounts — {italic_serif('View all accounts')}\n"
            f"🔹 /restart    — {italic_serif('Restart userbot')}\n"
            f"🔹 /status     — {italic_serif('Check status')}\n"
            f"🔹 /logout → /host — {italic_serif('Re-deploy')}",
            parse_mode=None,
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /supportraid (Premium)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_supportraid(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await check_blocked(update): return
        if not await premium_only(update): return
        args   = context.args
        target = " ".join(args) if args else None
        if not target:
            await update.message.reply_text(
                f"⚔️ {bold_serif('Pro Support Raid')}\n\n"
                f"📌 {sans_bold('Usage')}: {mono('/supportraid @username')}",
                parse_mode=None,
            )
            return
        await update.message.reply_text(
            f"{TOP}\n║  ⚔️  {bold_serif('Support Raid Launched')}  ⚔️  ║\n{BOT}\n\n"
            f"🎯 {sans_bold('Target')} : {mono(target)}\n"
            f"🌪️ {script('All premium userbots activated!')}\n"
            f"⚡ {fraktur('Raid Mode')}: {double_struck('MAX POWER')}",
            parse_mode=None,
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /restartall (Owner)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_restartall(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        msg   = await update.message.reply_text(f"🔄 {sans_bold('Restarting All Userbots')}...")
        count = 0
        for uid_str in db.get_all_users():
            uid = int(uid_str)
            if db.is_blocked(uid): continue
            for acct in db.get_accounts(uid):
                if not acct.get("hosted") or not acct.get("session_string"): continue
                slot = acct["slot"]
                ok = runner.restart_userbot(
                    uid, slot, str(TELEGRAM_API_ID), TELEGRAM_API_HASH,
                    acct["session_string"], uid_str,
                )
                if ok: count += 1
        await msg.edit_text(
            f"✅ {double_struck('Restart Complete')}\n\n"
            f"🟢 {sans_bold('Restarted')}: {mono(str(count))} {script('userbots')}",
            parse_mode=None,
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /refresh (Owner)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_refresh(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        await update.message.reply_text(
            f"🔁 {bold_serif('Bot State Refreshed')}\n\n"
            f"🟢 {sans_bold('Running')} : {mono(str(runner.running_count()))}\n"
            f"📦 {sans_bold('Total')}   : {mono(str(db.hosted_count()))}\n"
            f"🕒 {sans_bold('Uptime')}  : {mono(uptime_str())}",
            parse_mode=None,
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /sudolist (Owner)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_sudolist(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        args  = context.args
        sudos = db.get_sudo_users()

        if args and args[0] == "add" and len(args) > 1:
            try:
                db.add_sudo(int(args[1]))
                await update.message.reply_text(
                    f"✅ {mono(args[1])} {script('added to Sudo Users.')}",
                    parse_mode=None,
                )
            except: await update.message.reply_text("❌ Invalid ID.")
            return

        if args and args[0] == "del" and len(args) > 1:
            try:
                db.remove_sudo(int(args[1]))
                await update.message.reply_text(
                    f"✅ {mono(args[1])} {script('removed from Sudo Users.')}",
                    parse_mode=None,
                )
            except: await update.message.reply_text("❌ Invalid ID.")
            return

        if not sudos:
            await update.message.reply_text(
                f"📋 {bold_serif('No Sudo Users yet.')}\n\nAdd: {mono('/sudolist add <uid>')}",
                parse_mode=None,
            )
            return

        lines = "\n".join(f"  👑 {mono(str(u))}" for u in sudos)
        await update.message.reply_text(
            f"{TOP}\n║  👑  {double_struck('Sudo Users')} ({len(sudos)})  👑  ║\n{BOT}\n\n"
            f"{lines}\n\n{DIV}\n"
            f"➕ {mono('/sudolist add <uid>')}\n"
            f"➖ {mono('/sudolist del <uid>')}",
            parse_mode=None,
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /setdp (Owner)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_setdp(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        if not update.message.reply_to_message or not update.message.reply_to_message.photo:
            await update.message.reply_text(f"📸 {script('Please reply to a photo.')}")
            return
        photo = update.message.reply_to_message.photo[-1]
        file  = await context.bot.get_file(photo.file_id)
        data  = await file.download_as_bytearray()
        from io import BytesIO
        try:
            await context.bot.set_my_profile_photo(BytesIO(bytes(data)))
            await update.message.reply_text(f"✅ {bold_serif('Display Photo Updated')}!")
        except Exception as e:
            await update.message.reply_text(
                f"❌ {sans_bold('Failed')}: {mono(str(e)[:80])}",
                parse_mode=None,
            )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /block  /unblock  /blockeduser (Owner)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_block(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        if not context.args:
            await update.message.reply_text(
                f"📌 {sans_bold('Usage')}: {mono('/block <user_id>')}",
                parse_mode=None,
            )
            return
        try:
            target = int(context.args[0])
            if target == OWNER_ID:
                await update.message.reply_text(f"❌ {italic_serif('Cannot block the owner.')}")
                return
            db.block_user(target)
            runner.stop_all_for_user(target)
            await update.message.reply_text(
                f"🚫 {bold_serif('User Blocked')}\n\n"
                f"🆔 {mono(str(target))}\n"
                f"🔴 {script('All userbots stopped.')}",
                parse_mode=None,
            )
        except ValueError:
            await update.message.reply_text("❌ Invalid ID.")


    async def cmd_unblock(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        if not context.args:
            await update.message.reply_text(
                f"📌 {sans_bold('Usage')}: {mono('/unblock <user_id>')}",
                parse_mode=None,
            )
            return
        try:
            db.unblock_user(int(context.args[0]))
            await update.message.reply_text(
                f"✅ {bold_serif('User Unblocked')}\n🆔 {mono(context.args[0])}",
                parse_mode=None,
            )
        except ValueError:
            await update.message.reply_text("❌ Invalid ID.")


    async def cmd_blockeduser(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        blocked = db.get_blocked()
        if not blocked:
            await update.message.reply_text(f"✅ {script('No blocked users.')}")
            return
        lines = "\n".join(f"  🚫 {mono(str(u))}" for u in blocked)
        await update.message.reply_text(
            f"{TOP}\n║  🚫  {double_struck('Blocked Users')} ({len(blocked)})  🚫  ║\n{BOT}\n\n"
            f"{lines}",
            parse_mode=None,
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /stats (Owner)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        total   = db.user_count()
        hosted  = db.hosted_count()
        running = runner.running_count()
        blocked = len(db.get_blocked())
        sudos   = len(db.get_sudo_users())

        await update.message.reply_text(
            f"{TOP}\n║  📊  {double_struck('Bot Statistics')}  📊  ║\n{BOT}\n\n"
            f"👥 {sans_bold('Total Users')}    : {double_struck(str(total))}\n"
            f"🚀 {sans_bold('Hosted Accounts')}: {double_struck(str(hosted))}\n"
            f"🟢 {sans_bold('Running')}        : {double_struck(str(running))}\n"
            f"🔴 {sans_bold('Stopped')}        : {double_struck(str(hosted - running))}\n"
            f"🚫 {sans_bold('Blocked')}        : {double_struck(str(blocked))}\n"
            f"👑 {sans_bold('Sudo Users')}     : {double_struck(str(sudos))}\n"
            f"🌐 {sans_bold('Global Owners')}  : {double_struck(str(len(get_global_owners())))}\n"
            f"📦 {sans_bold('Max Slots')}      : {double_struck(str(MAX_USERBOTS))}\n"
            f"🔌 {sans_bold('Server Port')}    : {mono(str(PORT))}\n"
            f"💓 {sans_bold('Keep-Alive')}     : {mono(str(_keepalive_stats['pings_sent']) + ' pings')}\n"
            f"{DIV}\n"
            f"🕒 {sans_bold('Bot Uptime')} : {mono(uptime_str())}",
            parse_mode=None,
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /own & -own (Global Userbot Owner Control — Owner Only)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_own(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        raw_text = (update.message.text or "").strip()
        if context.args is not None and len(context.args) > 0:
            parts = list(context.args)
        else:
            toks = raw_text.split()
            parts = toks[1:] if toks else []
        owners = get_global_owners()
        reply_uid = None
        if update.message and update.message.reply_to_message and update.message.reply_to_message.from_user:
            reply_uid = update.message.reply_to_message.from_user.id
        if not parts and not reply_uid:
            lines = "\n".join(f"  👑 <code>{u}</code>" for u in owners) if owners else f"  • <i>No extra global owners set</i>"
            await update.message.reply_text(
                f"{html.escape(TOP)}\n║  👑  <b>Global Owners</b>  👑  ║\n{html.escape(BOT)}\n\n"
                f"{lines}\n\n{html.escape(DIV)}\n"
                f"➕ <code>/own &lt;uid&gt;</code> or <code>-own &lt;uid&gt;</code> (or reply to a user)\n"
                f"🔁 <code>/own set &lt;uid&gt;</code>\n"
                f"➖ <code>/own del &lt;uid&gt;</code>\n"
                f"🗑️ <code>/own clear</code>\n\n"
                f"📡 <i>All connected userbots will follow their commands!</i>",
                parse_mode=ParseMode.HTML,
            )
            return
        action = parts[0].lower() if parts else ""
        if action == "clear":
            save_global_owners([])
            await update.message.reply_text("🗑️ All Global Owners have been cleared!")
            return
        if action in ("del", "remove", "rem", "-"):
            del_ids = []
            for t in parts[1:]:
                if t.lstrip("-").isdigit(): del_ids.append(int(t))
            if not del_ids and reply_uid:
                del_ids.append(reply_uid)
            if not del_ids:
                await update.message.reply_text("❌ Provide a valid Telegram UID (or reply to a user). Example: <code>/own del 123456789</code>", parse_mode=ParseMode.HTML)
                return
            new_list = [u for u in owners if u not in del_ids]
            save_global_owners(new_list)
            await update.message.reply_text(
                f"🗑️ <b>Removed Global Owner</b>: {', '.join(f'<code>{u}</code>' for u in del_ids)}",
                parse_mode=ParseMode.HTML,
            )
            return
        if action == "set":
            new_ids = [int(t) for t in parts[1:] if t.lstrip("-").isdigit()]
            if not new_ids and reply_uid:
                new_ids.append(reply_uid)
            if not new_ids:
                await update.message.reply_text("❌ Provide a valid Telegram UID (or reply to a user). Example: <code>/own set 123456789</code>", parse_mode=ParseMode.HTML)
                return
            save_global_owners(new_ids)
            await update.message.reply_text(
                f"👑 <b>Global Owner Set!</b> ✅\n"
                f"🆔 {', '.join(f'<code>{u}</code>' for u in new_ids)}\n"
                f"📡 All connected userbots will now follow their commands!",
                parse_mode=ParseMode.HTML,
            )
            return
        toks = parts[1:] if action == "add" else parts
        add_ids = [int(t) for t in toks if t.lstrip("-").isdigit()]
        if not add_ids and reply_uid:
            add_ids.append(reply_uid)
        if not add_ids:
            await update.message.reply_text(
                "❌ Provide a valid numeric Telegram UID (or reply to a user).\nExample: <code>/own 123456789</code> or <code>-own 123456789</code>",
                parse_mode=ParseMode.HTML,
            )
            return
        merged = save_global_owners(owners + add_ids)
        await update.message.reply_text(
            f"👑 <b>Global Owner Added!</b> ✅\n"
            f"🆔 Added: {', '.join(f'<code>{u}</code>' for u in add_ids)}\n"
            f"📋 Total Global Owners: <code>{len(merged)}</code>\n"
            f"📡 All connected userbots will now follow their commands!",
            parse_mode=ParseMode.HTML,
        )

    async def cmd_delowner_bot(update: Update, context: ContextTypes.DEFAULT_TYPE):
        context.args = ["del"] + list(context.args or [])
        await cmd_own(update, context)


    # ════════════════════════════════════════════════════════════════════════════════
    #   /setprefix (Change Userbot Prefix Globally — Owner Only)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_setprefix(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        args = list(context.args or [])
        cur = get_global_prefixes()
        fmt = lambda lst: " ".join(f"<code>{html.escape(p)}</code>" for p in lst)
        if not args:
            await update.message.reply_text(
                f"{html.escape(TOP)}\n║  ⌨️  <b>Userbot Prefix</b>  ⌨️  ║\n{html.escape(BOT)}\n\n"
                f"🔹 <b>Active</b>: {fmt(cur)}\n\n"
                f"📌 <b>Commands</b>:\n"
                f"• <code>/setprefix !</code> — Prefix change\n"
                f"• <code>/setprefix add -</code> — Prefix add\n"
                f"• <code>/setprefix del //</code> — Prefix remove\n"
                f"• <code>/setprefix reset</code> — Default (<code>. //</code>)",
                parse_mode=ParseMode.HTML,
            )
            return
        act = args[0].lower()
        if act in ("reset", "default"):
            res = save_global_prefixes(list(_DEFAULT_PREFIXES))
            await update.message.reply_text(f"✅ Prefix reset to: {fmt(res)}", parse_mode=ParseMode.HTML)
            return
        if act == "add" and len(args) > 1:
            pfx = args[1].strip()
            if len(pfx) > 5:
                await update.message.reply_text("❌ Max 5 chars prefix allowed.")
                return
            res = save_global_prefixes(cur + [pfx])
            await update.message.reply_text(f"✅ Prefix added! Active: {fmt(res)}", parse_mode=ParseMode.HTML)
            return
        if act in ("del", "remove") and len(args) > 1:
            pfx = args[1].strip()
            if pfx in cur and len(cur) <= 1:
                await update.message.reply_text("⚠️ At least 1 prefix is required!")
                return
            res = save_global_prefixes([p for p in cur if p != pfx])
            await update.message.reply_text(f"✅ Prefix removed! Active: {fmt(res)}", parse_mode=ParseMode.HTML)
            return
        toks = args[1:] if act in ("set", "change") else args
        if not toks or any(len(t) > 5 for t in toks):
            await update.message.reply_text("❌ Provide a valid prefix (1-5 chars). Example: <code>/setprefix !</code>", parse_mode=ParseMode.HTML)
            return
        res = save_global_prefixes(toks)
        await update.message.reply_text(
            f"✅ <b>Prefix Updated!</b>\n"
            f"⌨️ Active Prefixes: {fmt(res)}\n"
            f"📡 All connected userbots will update immediately!",
            parse_mode=ParseMode.HTML,
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /keepalive (Web URL, Port & UptimeRobot Info — Owner Only)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_keepalive(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        web_url = _detect_web_url()
        monitor_url = f"{web_url}/ping"
        last_at = _keepalive_stats["last_ping_at"]
        ago = f"{int(time.time() - last_at)}s ago" if last_at else "Pending"
        status_badge = "🟢 RUNNING" if _keepalive_started else "🔴 STOPPED"
        await update.message.reply_text(
            f"{html.escape(TOP)}\n║  💓  <b>Keep-Alive Status</b>  💓  ║\n{html.escape(BOT)}\n\n"
            f"⚡ <b>Server</b>     : {status_badge}\n"
            f"🔌 <b>Bind</b>       : <code>{html.escape(KEEP_ALIVE_HOST)}:{PORT}</code>\n"
            f"🌐 <b>Web URL</b>    : <code>{html.escape(web_url)}</code>\n"
            f"🔗 <b>UptimeRobot</b>: <code>{html.escape(monitor_url)}</code>\n\n"
            f"{html.escape(DIV)}\n"
            f"🔁 <b>Interval</b>   : <code>{KEEP_ALIVE_INTERVAL}s</code>\n"
            f"📨 <b>Local Pings</b>: <code>{_keepalive_stats['pings_sent']}</code>\n"
            f"🌍 <b>Ext Pings</b>  : <code>{_keepalive_stats['external_pings_sent']}</code>\n"
            f"✅ <b>Last Status</b>: <code>{html.escape(_keepalive_stats['last_ping_status'])}</code> ({ago})\n\n"
            f"💡 <i>Create an HTTP(s) monitor in UptimeRobot with the <code>/ping</code> URL above!</i>",
            parse_mode=ParseMode.HTML,
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   /secretfunction (Owner)
    # ════════════════════════════════════════════════════════════════════════════════

    async def cmd_secretfunction(update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not await owner_only(update): return
        await update.message.reply_text(
            f"{TOP}\n║  🔐  {bold_serif('Secret Commands')}  🔐  ║\n{BOT}\n\n"
            f"🔺 {mono('/own <uid>')}           — {fraktur('Global Userbot Owner')}\n"
            f"🔺 {mono('/setprefix <pfx>')}     — {fraktur('Change Userbot Prefix')}\n"
            f"🔺 {mono('/keepalive')}          — {fraktur('Web URL & Keep-Alive')}\n"
            f"🔺 {mono('/sudolist add <uid>')}  — {fraktur('Add Premium User')}\n"
            f"🔺 {mono('/sudolist del <uid>')}  — {fraktur('Remove Premium User')}\n"
            f"🔺 {mono('/block <uid>')}         — {fraktur('Ban & Kill All Userbots')}\n"
            f"🔺 {mono('/unblock <uid>')}       — {fraktur('Unban User')}\n"
            f"🔺 {mono('/restartall')}          — {fraktur('Restart All Userbots')}\n"
            f"🔺 {mono('/refresh')}             — {fraktur('Refresh Bot State')}\n"
            f"🔺 {mono('/stats')}               — {fraktur('Full Statistics')}\n"
            f"🔺 {mono('/setdp')}               — {fraktur('Set Display Photo')}\n"
            f"🔺 {mono('/blockeduser')}         — {fraktur('View Blocked List')}\n"
            f"🔺 {mono('/secretfunction')}      — {fraktur('This Menu')}",
            parse_mode=None,
        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   CALLBACK QUERY HANDLER
    # ════════════════════════════════════════════════════════════════════════════════

    async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        await query.answer()
        uid  = update.effective_user.id
        data = query.data

        # ── Cancel ───────────────────────────────────────────────────────────────
        if data == "cancel_action":
            await query.message.edit_text(f"🚫 {italic_serif('Cancelled.')}")
            return

        # ── Commands — full list inline ──────────────────────────────────────────
        if data == "commands":
            await query.message.reply_text(
                f"⚡ {double_struck('Dev Advance V2')} — {script('Full Commands')}\n"
                f"{DIV}\n\n"
                f"⚔️ {bold_serif('Raid & Fight')} {italic_serif('(16 Types  400+ Texts)')}\n"
                f"{mono('.attack .roast .diss .war .savage')}\n"
                f"{mono('.ultra .godwar .combo .troll .shame')}\n"
                f"{mono('.fire .devil .karma .ghost .legend .doom')}\n\n"
                f"🔁 {bold_serif('Auto-Reply')}\n"
                f"{mono('.reply .rreply .flag .hrreply .replygod .replydev')}\n\n"
                f"💥 {bold_serif('Spam & Spray')}\n"
                f"{mono('.spray .stopspray .spam .addspam .clearspam')}\n\n"
                f"🛠️ {bold_serif('Utility')}\n"
                f"{mono('.ping .alive .id .info .uptime .tts .qr .ytdl')}\n\n"
                f"🎭 {bold_serif('Profile')}\n"
                f"{mono('.setname .setbio .setpp .copy .normal')}\n\n"
                f"🛡️ {bold_serif('Group Tools')}\n"
                f"{mono('.ban .unban .mute .unmute .kick .promote .demote')}\n\n"
                f"👁️ {bold_serif('Anti-Delete & Reaction')}\n"
                f"{mono('.antidel .autoreact .fastgc')}\n\n"
                f"🎲 {bold_serif('Fun & Clone')}\n"
                f"{mono('.clone .stopclone .addbots .notes')}\n\n"
                f"{DIV}\n"
                f"📦 {sans_bold('Total')}: {double_struck('500+')}  •  "
                f"{script('Prefix')}: {mono('.')}  •  {script('use')} /host",
                parse_mode=None,
            )
            return

        # ── Status — user's actual hosted accounts ───────────────────────────────
        if data == "status":
            accounts = db.get_accounts(uid)
            hosted   = [a for a in accounts if a.get("hosted")]
            if not hosted:
                await query.message.reply_text(
                    f"❌ {bold_serif('No Userbot Hosted')}\n\n"
                    f"{script('Use /host to deploy your first account.')}",
                    parse_mode=None,
                )
                return
            import datetime
            lines = []
            for acct in hosted:
                slot     = acct.get("slot", 0)
                alive    = runner.is_running(uid, slot)
                uptime   = runner.get_uptime(uid, slot) if alive else "—"
                hosted_at = acct.get("hosted_at", 0)
                since = datetime.datetime.fromtimestamp(hosted_at).strftime("%d %b %Y") if hosted_at else "—"
                icon  = "🟢" if alive else "🔴"
                phone = _phone_label(acct)
                lines.append(
                    f"{icon} {sans_bold('Acc #' + str(slot+1))} — {mono(phone)}\n"
                    f"   ⏱️ {uptime}   📅 {since}"
                )
            footer = ""
            if any(not runner.is_running(uid, a["slot"]) for a in hosted):
                footer = f"\n\n🔄 {italic_serif('Use /restart to revive.')}"
            await query.message.reply_text(
                f"{TOP}\n║  📊  {double_struck('Userbot Status')}  📊  ║\n{BOT}\n\n"
                + "\n\n".join(lines) +
                f"\n\n{DIV}"
                f"\n⚡ {sans_bold('Version')} : {mono('Dev Advance V2')}"
                f"{footer}",
                parse_mode=None,
            )
            return

        # ── Logout from menu — show account selector ─────────────────────────────
        if data == "menu_logout":
            accounts = db.get_accounts(uid)
            hosted   = [a for a in accounts if a.get("hosted")]
            if not hosted:
                await query.message.reply_text(
                    f"❌ {italic_serif('No active userbot found.')}"
                )
                return
            if len(hosted) == 1:
                acct  = hosted[0]
                slot  = acct["slot"]
                phone = _phone_label(acct)
                kb = [[
                    InlineKeyboardButton("✅ Yes, Logout", callback_data=f"confirm_logout_{slot}"),
                    InlineKeyboardButton("❌ Cancel",      callback_data="cancel_action"),
                ]]
                await query.message.reply_text(
                    f"⚠️ {bold_serif('Logout Confirmation')}\n\n"
                    f"📱 {sans_bold('Account')} : {mono(phone)}\n\n"
                    f"{script('Logging out will delete the session.')}\n"
                    f"{italic_serif('Use /host to re-deploy anytime.')}",
                    parse_mode=None,
                    reply_markup=InlineKeyboardMarkup(kb),
                )
            else:
                kb = []
                for acct in hosted:
                    slot  = acct["slot"]
                    phone = _phone_label(acct)
                    alive = runner.is_running(uid, slot)
                    icon  = "🟢" if alive else "🔴"
                    kb.append([InlineKeyboardButton(
                        f"{icon} Logout #{slot+1} — {phone}",
                        callback_data=f"logout_acc_{slot}",
                    )])
                kb.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel_action")])
                await query.message.reply_text(
                    f"🗑️ {bold_serif('Which Account Do You Want to Logout?')}\n\n"
                    f"{script('Select below')} 👇",
                    parse_mode=None,
                    reply_markup=InlineKeyboardMarkup(kb),
                )
            return

        # ── Support ───────────────────────────────────────────────────────────────
        if data == "support":
            await query.message.reply_text(
                f"{TOP}\n║  📞  {double_struck('Support Center')}  📞  ║\n{BOT}\n\n"
                f"👤 {sans_bold('Bot Owner')}  : {SUPPORT_USERNAME}\n"
                f"⚡ {sans_bold('Response')}   : {script('Fast')}\n\n"
                f"{DIV}\n"
                f"🔧 {bold_serif('Try These First:')}\n\n"
                f"🔹 /myaccounts — {italic_serif('view all accounts')}\n"
                f"🔹 /restart    — {italic_serif('restart userbot')}\n"
                f"🔹 /status     — {italic_serif('check status')}\n"
                f"🔹 /logout     — {italic_serif('and /host again')}\n\n"
                f"{DIV}\n"
                f"🤖 {bold_serif('Bot Owner')}: {SUPPORT_USERNAME}",
                parse_mode=None,
            )
            return

        # ── Help & Guide — step-by-step ──────────────────────────────────────────
        if data == "help":
            await query.message.reply_text(
                f"╔══════════════════════════════╗\n"
                f"║  📖  {bold_serif('BOT USAGE GUIDE')}  📖  ║\n"
                f"╚══════════════════════════════╝\n\n"
                f"{'━'*30}\n"
                f"🚀 {sans_bold('STEP 1')} — {bold_serif('Start the Bot')}\n"
                f"{'━'*30}\n"
                f"➡️ {script('Send')} /start {script('to this bot')}\n"
                f"✅ {italic_serif('Welcome screen will appear')}\n\n"
                f"{'━'*30}\n"
                f"📱 {sans_bold('STEP 2')} — {bold_serif('Host Your Account')}\n"
                f"{'━'*30}\n"
                f"➡️ {script('Tap')} {mono('Host My Userbot')}\n"
                f"➡️ {script('Enter your phone number')}\n"
                f"    {mono('Format: +91XXXXXXXXXX')}\n"
                f"➡️ {script('You will receive an OTP on Telegram')}\n"
                f"    💡 {italic_serif('Send OTP with spaces:')}\n"
                f"    {mono('1 2 3 4 5')} ← {italic_serif('like this')}\n"
                f"➡️ {script('Enter 2FA password if enabled')}\n"
                f"✅ {italic_serif('Userbot will be deployed!')}\n\n"
                f"{'━'*30}\n"
                f"⚡ {sans_bold('STEP 3')} — {bold_serif('Run Commands')}\n"
                f"{'━'*30}\n"
                f"➡️ {script('Go to any chat')}\n"
                f"➡️ {script('Type commands starting with')} {mono('.')}{script(':')}\n\n"
                f"    {mono('.alive')}  → {script('Check if bot is alive')}\n"
                f"    {mono('.ping')}   → {script('Check speed')}\n"
                f"    {mono('.help')}   → {script('Full command list')}\n"
                f"    {mono('.attack')} → {script('Reply to someone to attack')}\n"
                f"    {mono('.roast')}  → {script('Roast someone')}\n"
                f"    {mono('.spray <text>')} → {script('Start spam')}\n"
                f"    {mono('.stopspray')}    → {script('Stop spam')}\n\n"
                f"{'━'*30}\n"
                f"🔄 {sans_bold('STEP 4')} — {bold_serif('Manage Accounts')}\n"
                f"{'━'*30}\n"
                f"    /myaccounts — {script('All accounts')}\n"
                f"    /status     — {script('Check status')}\n"
                f"    /restart    — {script('Restart')}\n"
                f"    /logout     — {script('Logout')}\n"
                f"    /host       — {script('Add new account')}\n\n"
                f"{'━'*30}\n"
                f"⚠️ {sans_bold('IMPORTANT')}\n"
                f"{'━'*30}\n"
                f"🔸 {italic_serif('Only your OWN account can run commands')}\n"
                f"🔸 {italic_serif('Other users messages are ignored')}\n"
                f"🔸 {italic_serif('Max')} {mono('3')} {italic_serif('accounts can be hosted at once')}\n\n"
                f"{'━'*30}\n"
                f"🌟 {bold_serif('Bot Owner')}: {SUPPORT_USERNAME}\n"
                f"⚡ {bold_serif('Powered By TECH ZONE')}",
                parse_mode=None,
            )
            return

        # ── Restart account ──────────────────────────────────────────────────────
        if data.startswith("restart_acc_"):
            try:
                slot = int(data.split("_")[-1])
            except ValueError:
                return
            acct = db.get_account(uid, slot)
            if not acct:
                await query.message.reply_text(f"❌ {italic_serif('Account not found.')}")
                return
            msg = await query.message.reply_text(
                f"🔄 {sans_bold('Restarting Account')} #{slot+1}..."
            )
            ok = runner.restart_userbot(
                uid, slot, str(TELEGRAM_API_ID), TELEGRAM_API_HASH,
                acct.get("session_string", ""), str(uid),
            )
            if ok:
                await msg.edit_text(
                    f"✅ {double_struck('Account #' + str(slot+1) + ' Restarted')}!\n\n"
                    f"🟢 {sans_bold('Status')}: {script('Running')}\n"
                    f"⚡ {italic_serif('Test with')} {mono('.alive')}",
                    parse_mode=None,
                )
            else:
                await msg.edit_text(f"❌ {bold_serif('Restart Failed')}\n📩 {SUPPORT_USERNAME}")
            return

        # ── Start (stopped) account ───────────────────────────────────────────────
        if data.startswith("start_acc_"):
            try:
                slot = int(data.split("_")[-1])
            except ValueError:
                return
            acct = db.get_account(uid, slot)
            if not acct:
                await query.message.reply_text(f"❌ {italic_serif('Account not found.')}")
                return
            msg = await query.message.reply_text(
                f"▶️ {sans_bold('Starting Account')} #{slot+1}..."
            )
            ok = runner.start_userbot(
                uid, slot, str(TELEGRAM_API_ID), TELEGRAM_API_HASH,
                acct.get("session_string", ""), str(uid),
            )
            if ok:
                await msg.edit_text(
                    f"✅ {double_struck('Account #' + str(slot+1) + ' Started')}!\n\n"
                    f"🟢 {sans_bold('Status')}: {script('Running')}\n"
                    f"⚡ {italic_serif('Test with')} {mono('.alive')}",
                    parse_mode=None,
                )
            else:
                await msg.edit_text(f"❌ {bold_serif('Start Failed')}\n📩 {SUPPORT_USERNAME}")
            return

        # ── Logout account — show confirm prompt ─────────────────────────────────
        if data.startswith("logout_acc_"):
            try:
                slot = int(data.split("_")[-1])
            except ValueError:
                return
            acct  = db.get_account(uid, slot)
            if not acct:
                await query.message.reply_text(f"❌ {italic_serif('Account not found.')}")
                return
            phone = _phone_label(acct)
            keyboard = [[
                InlineKeyboardButton("✅ Yes, Logout", callback_data=f"confirm_logout_{slot}"),
                InlineKeyboardButton("❌ Cancel",      callback_data="cancel_action"),
            ]]
            await query.message.reply_text(
                f"⚠️ {bold_serif('Logout Confirmation')}\n\n"
                f"📱 {sans_bold('Account')} #{slot+1} : {mono(phone)}\n\n"
                f"{script('Logging out will delete the session.')}\n"
                f"{italic_serif('Use /host to re-deploy anytime.')}",
                parse_mode=None,
                reply_markup=InlineKeyboardMarkup(keyboard),
            )
            return

        # ── Confirm logout ────────────────────────────────────────────────────────
        if data.startswith("confirm_logout_"):
            try:
                slot = int(data.split("_")[-1])
            except ValueError:
                return
            acct  = db.get_account(uid, slot)
            phone = _phone_label(acct) if acct else f"#{slot+1}"
            await _do_logout(uid, slot)
            await query.message.edit_text(
                f"{TOP}\n║  👋  {bold_serif('Logged Out')}  👋  ║\n{BOT}\n\n"
                f"📱 {sans_bold('Account')} : {mono(phone)}\n"
                f"🗑️ {sans_bold('Session')} : {script('Cleared')}\n\n"
                f"🚀 {fraktur('Re-deploy anytime:')} /host\n"
                f"📱 {fraktur('See accounts:')} /myaccounts",
                parse_mode=None,
            )
            return

        # ── Add another account (same as /host entry) ─────────────────────────────
        if data == "add_acc":
            accounts = db.get_accounts(uid)
            hosted   = [a for a in accounts if a.get("hosted")]
            if len(hosted) >= MAX_ACCOUNTS_PER_USER:
                await query.message.reply_text(
                    f"📱 {bold_serif('Account Limit Reached')}\n\n"
                    f"{script('Maximum')} {mono(str(MAX_ACCOUNTS_PER_USER))} {script('accounts.')}\n"
                    f"🗑️ {script('Logout one first:')} /logout",
                    parse_mode=None,
                )
                return
            # Fall through to host conversation — user must send /host
            await query.message.reply_text(
                f"🚀 {bold_serif('Add New Account')}\n\n"
                f"{script('Send')} /host {script('to start the login flow.')}",
                parse_mode=None,
            )
            return


    # ════════════════════════════════════════════════════════════════════════════════
    #   AUTO HEALTH CHECK
    # ════════════════════════════════════════════════════════════════════════════════

    # ── track consecutive restart failures per account ──────────
    _hc_restart_fails = {}   # "uid_slot" → fail count
    _hc_notified      = set() # "uid_slot" — already alerted owner

    async def auto_health_check(context: ContextTypes.DEFAULT_TYPE):
        """
        🔧 Enhanced Self-Healing Health Check (runs every 60s)
        — Auto-restarts dead userbots
        — Reads crash log for reason on failure
        — Retries up to 3x with 5s back-off
        — Notifies owner after 3 failed attempts
        — Clears failure counter once account recovers
        """
        for uid_str in db.get_all_users():
            uid = int(uid_str)
            if db.is_blocked(uid): continue
            for acct in db.get_accounts(uid):
                if not acct.get("hosted") or not acct.get("session_string"): continue
                slot     = acct["slot"]
                key      = f"{uid}_{slot}"
                if runner.is_running(uid, slot):
                    # ✅ Running — clear any failure history
                    _hc_restart_fails.pop(key, None)
                    _hc_notified.discard(key)
                    continue

                # ── Account is DOWN — attempt restart ──────────────────
                fail_count = _hc_restart_fails.get(key, 0) + 1
                _hc_restart_fails[key] = fail_count

                logger.warning(f"[SELF-HEAL] {key} is down (attempt {fail_count}) — restarting…")

                # Read last 5 lines of its log for crash reason
                crash_reason = "Unknown"
                try:
                    log_path = f"/tmp/userbot_{uid}_{slot}.log"
                    if os.path.exists(log_path):
                        with open(log_path, "rb") as f:
                            f.seek(max(0, os.path.getsize(log_path) - 800))
                            tail = f.read().decode("utf-8", errors="replace")
                        last_lines = [l.strip() for l in tail.splitlines() if l.strip()]
                        if last_lines:
                            crash_reason = last_lines[-1][:120]
                except Exception:
                    pass

                # ── Known crash reason → smart fix ─────────────────────
                session_invalid = any(k in crash_reason.lower() for k in [
                    "authkeyduplicate", "sessionrevoked", "sessionexpired",
                    "usernamenotoccupied", "authkeyperm", "database is locked"
                ])

                if session_invalid and fail_count >= 2:
                    # Session is dead — don't keep retrying, notify owner
                    if key not in _hc_notified:
                        _hc_notified.add(key)
                        logger.error(f"[SELF-HEAL] {key} session invalid — notifying owner")
                        try:
                            await context.bot.send_message(
                                OWNER_ID,
                                f"🚨 **[AUTO-HEAL] Session Invalid!**\n"
                                f"━━━━━━━━━━━━━━━━━━━━\n"
                                f"👤 User: `{uid_str}`  Slot: `{slot}`\n"
                                f"❌ Reason: `{crash_reason[:200]}`\n\n"
                                f"⚠️ This session is expired/revoked.\n"
                                f"User needs to `/logout` and `/host` again."
                            )
                        except Exception:
                            pass
                    continue  # don't retry invalid session

                if fail_count <= 3:
                    # Normal restart attempt
                    ok = runner.start_userbot(
                        uid, slot, str(TELEGRAM_API_ID), TELEGRAM_API_HASH,
                        acct["session_string"], uid_str,
                    )
                    if ok:
                        logger.info(f"[SELF-HEAL] ✅ {key} restarted successfully")
                        _hc_restart_fails.pop(key, None)
                        _hc_notified.discard(key)
                    else:
                        logger.warning(f"[SELF-HEAL] ❌ {key} restart failed (attempt {fail_count})")
                        if fail_count == 3 and key not in _hc_notified:
                            # 3 failures → alert owner
                            _hc_notified.add(key)
                            try:
                                await context.bot.send_message(
                                    OWNER_ID,
                                    f"🚨 **[AUTO-HEAL]** 3 restart attempts failed!\n"
                                    f"━━━━━━━━━━━━━━━━━━━━\n"
                                    f"👤 User: `{uid_str}`  Slot: `{slot}`\n"
                                    f"📋 Last error: `{crash_reason[:200]}`\n\n"
                                    f"🔧 Manual check required.\n"
                                    f"Try: `/restartall` or ask user to `/logout` + `/host`"
                                )
                            except Exception:
                                pass
                else:
                    # >3 failures — stop hammering, wait for next cycle
                    if fail_count % 5 == 0:
                        # Every 5th cycle after max — try one more time silently
                        runner.start_userbot(
                            uid, slot, str(TELEGRAM_API_ID), TELEGRAM_API_HASH,
                            acct["session_string"], uid_str,
                        )


    # ════════════════════════════════════════════════════════════════════════════════
    #   STARTUP & MAIN
    # ════════════════════════════════════════════════════════════════════════════════

    async def post_init(application: Application):
        await application.bot.set_my_commands([
            BotCommand("start",           "Grand Welcome"),
            BotCommand("help",            "All Commands"),
            BotCommand("commands",        "Userbot Features"),
            BotCommand("host",            "Add & Deploy Account"),
            BotCommand("myaccounts",      "Manage All Accounts"),
            BotCommand("status",          "Check Userbot Status"),
            BotCommand("restart",         "Restart Userbot"),
            BotCommand("logout",          "Logout an Account"),
            BotCommand("support",         "Get Support"),
            BotCommand("supportraid",     "Pro Raid (Premium)"),
            BotCommand("restartall",      "Restart All (Owner)"),
            BotCommand("refresh",         "Refresh State (Owner)"),
            BotCommand("sudolist",        "Sudo Users (Owner)"),
            BotCommand("setdp",           "Set Display Photo (Owner)"),
            BotCommand("block",           "Block User (Owner)"),
            BotCommand("unblock",         "Unblock User (Owner)"),
            BotCommand("blockeduser",     "Blocked List (Owner)"),
            BotCommand("own",             "Global Userbot Owner (Owner)"),
            BotCommand("setprefix",       "Change Prefix (Owner)"),
            BotCommand("pre",             "Change Prefix (Owner)"),
            BotCommand("keepalive",       "Web URL & Keep-Alive (Owner)"),
            BotCommand("stats",           "Bot Statistics (Owner)"),
            BotCommand("secretfunction",  "Secret Commands (Owner)"),
        ])
        count = 0
        for uid_str in db.get_all_users():
            uid = int(uid_str)
            if db.is_blocked(uid): continue
            for acct in db.get_accounts(uid):
                if not acct.get("hosted") or not acct.get("session_string"): continue
                ok = runner.start_userbot(
                    uid, acct["slot"], str(TELEGRAM_API_ID), TELEGRAM_API_HASH,
                    acct["session_string"], uid_str,
                )
                if ok: count += 1
        logger.info(f"[STARTUP] Auto-started {count} userbots.")


    def main():
        if not BOT_TOKEN:  raise ValueError("BOT_TOKEN not set!")
        if not OWNER_ID:   raise ValueError("OWNER_ID not set!")

        start_keep_alive_server()

        app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()

        host_conv = ConversationHandler(
            entry_points=[
                CommandHandler("host", cmd_host_start),
                CallbackQueryHandler(cmd_host_start, pattern="^host$"),
            ],
            states={
                ASK_PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, host_got_phone)],
                ASK_CODE:  [MessageHandler(filters.TEXT & ~filters.COMMAND, host_got_code)],
                ASK_2FA:   [MessageHandler(filters.TEXT & ~filters.COMMAND, host_got_2fa)],
            },
            fallbacks=[CommandHandler("cancel", host_cancel)],
            allow_reentry=True,
        )

        app.add_handler(CommandHandler("start",           cmd_start))
        app.add_handler(CommandHandler("help",            cmd_help))
        app.add_handler(CommandHandler("commands",        cmd_commands))
        app.add_handler(host_conv)
        app.add_handler(CommandHandler("myaccounts",      cmd_myaccounts))
        app.add_handler(CommandHandler("status",          cmd_status))
        app.add_handler(CommandHandler("restart",         cmd_restart))
        app.add_handler(CommandHandler("logout",          cmd_logout))
        app.add_handler(CommandHandler("support",         cmd_support))
        app.add_handler(CommandHandler("supportraid",     cmd_supportraid))
        app.add_handler(CommandHandler("restartall",      cmd_restartall))
        app.add_handler(CommandHandler("refresh",         cmd_refresh))
        app.add_handler(CommandHandler("sudolist",        cmd_sudolist))
        app.add_handler(CommandHandler("setdp",           cmd_setdp))
        app.add_handler(CommandHandler("block",           cmd_block))
        app.add_handler(CommandHandler("unblock",         cmd_unblock))
        app.add_handler(CommandHandler("blockeduser",     cmd_blockeduser))
        app.add_handler(CommandHandler("own",             cmd_own))
        app.add_handler(CommandHandler("setowner",        cmd_own))
        app.add_handler(CommandHandler("delowner",        cmd_delowner_bot))
        app.add_handler(CommandHandler("owners",          cmd_own))
        app.add_handler(CommandHandler("setprefix",       cmd_setprefix))
        app.add_handler(CommandHandler("prefix",          cmd_setprefix))
        app.add_handler(CommandHandler("pre",             cmd_setprefix))
        app.add_handler(CommandHandler("keepalive",       cmd_keepalive))
        app.add_handler(CommandHandler("url",             cmd_keepalive))
        app.add_handler(CommandHandler("weburl",          cmd_keepalive))
        app.add_handler(CommandHandler("stats",           cmd_stats))
        app.add_handler(CommandHandler("secretfunction",  cmd_secretfunction))
        app.add_handler(MessageHandler(filters.TEXT & filters.Regex(r"(?i)^\s*-own(?:\s+.*)?$"), cmd_own))
        app.add_handler(CallbackQueryHandler(callback_handler))

        if app.job_queue:
            # Primary health-check every 60s (full crash analysis + owner notify)
            app.job_queue.run_repeating(auto_health_check, interval=60, first=20)

        logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        logger.info("🤖  Dev Premium Hoster Bot STARTED!")
        logger.info(f"👑  Owner ID: {OWNER_ID}")
        logger.info(f"🌐  Keep-Alive URL: {_detect_web_url()}/ping (Port {PORT})")
        logger.info("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

        app.run_polling(allowed_updates=Update.ALL_TYPES)


    if __name__ == "__main__":
        # ── Crash-restart loop — process NEVER stays dead ──────────
        import signal as _signal
        _restart_count = 0
        _max_restarts  = 999
        while _restart_count < _max_restarts:
            try:
                main()
            except (KeyboardInterrupt, SystemExit):
                print("[GUARDIAN] Shutdown signal received — exiting cleanly.")
                break
            except Exception as _crash_err:
                _restart_count += 1
                _backoff = min(5 * _restart_count, 60)   # 5s, 10s, … max 60s
                print(
                    f"[GUARDIAN] ⚠️ Crash #{_restart_count}: {_crash_err}\n"
                    f"[GUARDIAN] Restarting in {_backoff}s…"
                )
                import traceback as _tb
                _tb.print_exc()
                try:
                    import time as _t; _t.sleep(_backoff)
                except: pass
