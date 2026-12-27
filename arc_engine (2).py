import os
import re
import sys
import json
import time
import random
import tempfile
import urllib.parse
import subprocess
import requests
import yt_dlp

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True)


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


class SilentYTDLLogger:
    def debug(self, msg):
        pass

    def warning(self, msg):
        pass

    def error(self, msg):
        pass


# ==========================================
# 1. CONFIGURATION & FLEET RULES
# ==========================================
META_TOKENS = [
    t.strip()
    for t in [os.getenv("META_TOKEN_1"), os.getenv("META_TOKEN_2"), os.getenv("META_TOKEN_3")]
    if t and t.strip()
]
YT_ID = (os.getenv("YT_CLIENT_ID") or "").strip()
YT_SEC = (os.getenv("YT_CLIENT_SECRET") or "").strip()
YT_TOKS = [t.strip() for t in re.split(r"[\n,]+", os.getenv("YT_REFRESH_TOKENS") or "") if t.strip()]
IG_COOKIES_RAW = (os.getenv("IG_COOKIES_TXT") or "").strip()

GRAPH_API_VERSION = "v26.0"
META_UPLOAD_API_VERSION = "v21.0"
FONT_BOLD = "Montserrat-Bold.ttf"
EXTRA_BED = "bg_bed.mp3"
ARC_LOGO = "arc_logo.png"
TARGET_BODY_DUR = 10.25
END_SCREEN_DUR = 5.00
END_XFADE_DUR = 0.25

LINKS_FILE = "reel_links.txt"
HISTORY_FILE = "arc_ig_history.txt"
ACCOUNT_HISTORY_FILE = "posted_history.json"
DEAD_SHORTCODES_FILE = "arc_dead_shortcodes.txt"
DISCOVERED_POOL_FILE = "arc_discovered_pool.txt"
ASSETS_DIR = "assets"

GREEN = {
    "arcbloodline2", "arcbloodline3", "arcbloodline4", "arcbloodline9",
    "arcbloodline19", "arcbloodline20", "arcbloodline23", "arcbloodline25", "arcbloodline26",
}
FLAGGED = set()

DEFAULT_TARGET_IG_ACCOUNTS = [
    "https://www.instagram.com/heriitageborn?bqrl=MWdybGdiZnp6NDJqbw==",
    "https://www.instagram.com/worthy?knvt=MWZzMG9oOXo0Z2plag==",
    "https://www.instagram.com/aureonlux?avpt=MTJzNmY5cGNpbWZi",
    "https://www.instagram.com/luxurclassy?dmpr=MWNnYnVsbGUxcGpjaw==",
    "https://www.instagram.com/leornabs?gwpx=cHUwejFhYWNqeTVx",
    "https://www.instagram.com/theheircircle?fqnt=MTFsdmUya3Q5Y3JkMw==",
    "https://www.instagram.com/moneyrefined?bqrl=MTVsOHUycm9vbHM3NQ==",
    "https://www.instagram.com/heritlegacy?bqrl=M2Jpa200MWQzc2Jq",
    "https://www.instagram.com/elegantlyrich?fqnt=dmg1djB2Mmhod3g0",
    "https://www.instagram.com/millionaire1ife?avpt=YTVjY2oyaGxpODN1",
    "https://www.instagram.com/millionmaxxed?fqnt=MXVtbDczM3NucnBqbg==",
    "https://www.instagram.com/novaurx?dmpr=MXNmNDZhY2MyamloNg==",
    "https://www.instagram.com/sylexreal?evlk=MWE0YXF2M2R4aDY5OA==",
    "https://www.instagram.com/luxivanta?hvrq=MW5qeWJycjVuYjNiOA==",
]

_ENV_SOURCES = [u.strip() for u in re.split(r"[\n,]+", os.getenv("IG_SOURCE_ACCOUNTS") or "") if u.strip()]
TARGET_IG_ACCOUNTS_TO_SCRAPE = _ENV_SOURCES if _ENV_SOURCES else DEFAULT_TARGET_IG_ACCOUNTS

USER_AGENTS = [
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
]
BROWSER_HEADERS = {
    "User-Agent": USER_AGENTS[0],
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,application/json,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}
BOT_EMBED_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; Discordbot/2.0; +https://discordapp.com)",
    "Accept": "*/*",
}


# ==========================================
# 2. HIGH-CONVERTING PSYCHOLOGY HOOKS, END SCREEN & UNIQUE CAPTIONS
# ==========================================
FIXED_END_PUNCHLINE = "WATCHING PAYS NOTHING."
FIXED_END_CTA_LINES = (
    "TAP THE LINK IN BIO",
    "OR COMMENT ARC",
    "TO JOIN THE NETWORK",
)

GOLD_HOOKS = [
    ("YOU ARE ONE DECISION", "AWAY FROM A NEW LIFE."),
    ("STOP WATCHING OTHERS", "LIVE YOUR PLAN."),
    ("SAME PHONE. SAME DAY.", "DIFFERENT SYSTEM."),
    ("EVERY MONTH YOU WAIT", "COSTS ANOTHER YEAR."),
    ("A PAYCHECK CAPS YOU.", "A SYSTEM FREES YOU."),
    ("MOST PEOPLE SCROLL.", "OPERATORS BUILD."),
    ("NOBODY IS SAVING YOU.", "BUILD YOUR EXIT."),
    ("STOP SAVING VIDEOS.", "START BUILDING CASH."),
    ("COMFORT IS THE MOST", "EXPENSIVE HABIT."),
    ("SIX MONTHS OF FOCUS", "CHANGES YOUR NAME."),
    ("WATCHERS MAKE EXCUSES.", "BUILDERS MAKE MONEY."),
    ("YOUR CIRCLE DECIDES", "YOUR ENTIRE CEILING."),
    ("TIME PASSES EITHER WAY.", "OWN SOMETHING."),
    ("AVERAGE IS A CHOICE.", "ARC IS THE EXIT."),
    ("QUIT CONSUMING NOISE.", "PLUG INTO A SYSTEM."),
    ("WORKING HARD ALONE", "NEVER BEAT LEVERAGE."),
    ("ONE REAL SKILL BEATS", "FOUR YEARS OF GUESSING."),
    ("THEY CALL IT LUCK.", "WE CALL IT EXECUTION."),
    ("SILENCE THE NOISE.", "BUILD YOUR BLOODLINE."),
    ("STILL WATCHING FROM", "THE SIDELINES."),
    ("STOP STUDYING SUCCESS.", "STEP IN THE ROOM."),
    ("NO BOSS WILL EVER", "PAY YOU TO BE FREE."),
    ("SCROLLING KEEPS YOU", "EXACTLY WHERE YOU ARE."),
    ("THE BLUEPRINT IS LIVE.", "ONLY YOU ARE MISSING."),
]

CAPTION_OPENERS = [
    "Same phone. Same 24 hours. Completely different outcome when you plug into a real system.",
    "You either build leverage that pays you on repeat, or spend the next decade funding someone else's freedom.",
    "Most people save videos like it counts as work. Operators execute daily and disappear until the results speak.",
    "Nobody is walking through your door to hand you ownership. You build the exit or you stay in the loop.",
    "Scroll past this and twelve months from today looks identical to tonight.",
    "Hard work inside a broken vehicle just burns your twenties faster.",
    "Your environment quietly sets your income ceiling. Upgrade the room before you wonder why nothing moves.",
    "Watching other people live your plan from a 6-inch screen gets old fast.",
    "Six focused months inside a real execution network beats three years of guessing alone.",
    "Information is everywhere. Execution systems and the right circle are rare.",
    "A salary pays you just enough to never build your own thing.",
    "Comfort feels free today and sends the real bill five years from now.",
    "Stop asking for motivation when what you actually lack is a repeatable blueprint.",
    "Every week you delay the first move is another week you stay in the spectator lane.",
    "They call it luck because they never saw the system running quietly behind the scenes.",
    "One real digital asset changes your entire trajectory faster than five raises ever will.",
    "You already know you were built for more than clock-in, clock-out, repeat.",
    "Silence the noise. Lock in with operators who actually ship.",
    "The gap between where you are and where you want to be is one committed system.",
    "Don't confuse consuming business content with actually building income.",
    "While everyone debates online, a small group is quietly stacking real skills and cashflow.",
    "Time is moving either way — make the next 180 days count for your bloodline.",
    "No boss will ever reward you enough to buy your time back.",
    "The doors don't stay open for people who only watch.",
]

CAPTION_MIDDLES = [
    "Inside ARC you get the exact digital execution protocols, tools, and operator network under one roof.",
    "ARC isn't recycled theory — it's step-by-step execution systems built for real online cashflow.",
    "Everything you need to go from zero to an active online engine is already structured inside ARC.",
    "No fluff, no 40-hour filler lectures — just practical blueprints, tools, and daily execution.",
    "Plug into the ARC network, pick one protocol, and execute it cleanly from Day 1.",
    "Real leverage starts the day you stop improvising and follow a proven operating system.",
    "Inside the ARC Vault, members run proven online models instead of chasing random trends.",
    "Step out of the crowd and into a network built specifically for silent builders.",
    "ARC gives you the roadmap, the tools, and the standard so you stop starting over every month.",
    "One room. Clear protocols. Zero excuses — that's what ARC was built for.",
    "You don't need ten new ideas; you need one real system and the discipline to run it.",
    "The blueprint, execution stack, and network are already live and waiting.",
    "Builders don't wait for perfect timing — they plug into a working engine and move.",
    "Replace endless scrolling with daily execution alongside people moving at your pace.",
    "If you have a phone and wifi, you already have everything needed to start inside ARC.",
    "ARC turns wasted screen time into structured, repeatable online execution.",
    "Stop trading all your hours for capped pay when digital systems scale without permission.",
    "Step inside a network where execution is the bare minimum, not a rare event.",
    "Real ownership begins the moment you move from consumer to operator.",
    "Everything is laid out step by step inside ARC so you can launch without the guesswork.",
]

IG_CTA_LINES = [
    "Tap the link in bio or comment ARC to join the network.",
    "Ready to move? Tap the link in bio or drop ARC in the comments.",
    "Hit the link in bio now — or comment ARC and step inside.",
    "Doors to ARC are open. Link in bio or comment ARC to join.",
    "Tap the profile link to enter ARC today, or comment ARC below.",
    "Claim your seat inside the network — link in bio or comment ARC.",
    "Stop watching from the outside. Link in bio or comment ARC to join.",
    "Start Day 1 inside ARC — tap the link in bio or comment ARC.",
    "Your move. Hit the link in bio or comment ARC to get access.",
    "Join the ARC network tonight — link in bio or comment ARC.",
    "Tap my bio link to unlock ARC, or drop ARC below for details.",
    "Enter the network now via the link in bio — or comment ARC.",
]

YT_CTA_LINES = [
    "Tap the link in our channel bio or comment ARC below to join the network.",
    "Ready to build? Check our channel bio link or comment ARC to enter.",
    "Join the ARC network today — link in channel bio or drop ARC in the comments.",
    "Tap our channel name for the bio link, or comment ARC below to get inside.",
    "Enrollment is live. Head to the channel bio link or comment ARC now.",
    "Start Day 1 inside ARC — hit the link in our channel bio or comment ARC.",
    "Stop watching and start building. Channel bio link or comment ARC to join.",
    "Claim your spot inside the network via our channel bio link or comment ARC.",
    "Full ARC access is sitting in our channel bio — or comment ARC below.",
    "Move from watcher to operator: tap the channel bio link or comment ARC.",
    "Doors are open right now. Check the channel bio link or drop ARC below.",
    "Step inside ARC today — tap the link on our channel page or comment ARC.",
]

IG_TAGS = [
    "#arcnetwork", "#digitalleverage", "#onlinebusiness", "#operator",
    "#buildinsilence", "#silentwealth", "#wealthmindset", "#digitalincome",
    "#entrepreneurmindset", "#financialfreedom", "#highvalue", "#escapethematrix",
    "#onlineincome", "#execution", "#moneymindset", "#selfmade",
    "#businesssystems", "#modernwealth",
]

YT_TAGS = [
    "#Shorts", "#arcnetwork", "#onlinebusiness", "#digitalleverage",
    "#wealthmindset", "#buildinsilence", "#silentwealth", "#entrepreneurship",
    "#financialfreedom", "#moneymindset", "#operator", "#selfmade",
    "#digitalincome", "#businessmindset", "#successmindset", "#leverage",
]

YT_TITLES = [
    "Watching Pays Nothing. Build Your Exit. #Shorts",
    "Average Is a Choice. ARC Is the Exit. #Shorts",
    "Same Phone. Different System. #Shorts",
    "Why Silent Operators Always Win #Shorts",
    "Stop Watching Others Live Your Plan #Shorts",
    "6 Months Inside ARC Changes Everything #Shorts",
    "Ownership Beats a Paycheck Every Time #Shorts",
    "Most People Watch. Operators Execute. #Shorts",
    "New Room. New Standard. Enter ARC. #Shorts",
    "The System Nobody Talks About #Shorts",
    "Build Your Exit in Silence #Shorts",
    "Quit Consuming Noise. Build Leverage. #Shorts",
    "One Decision Separates Watchers From Builders #Shorts",
    "Comfort Is the Most Expensive Habit #Shorts",
    "Nobody Is Coming to Save Your Future #Shorts",
    "Stop Saving Videos. Start Building Income. #Shorts",
    "Your Circle Sets Your Income Ceiling #Shorts",
    "Time Passes Either Way. Own Something. #Shorts",
    "Hard Work Alone Never Beat Leverage #Shorts",
    "No Boss Will Ever Pay You to Be Free #Shorts",
    "They Call It Luck. We Call It Execution. #Shorts",
    "Leave the Spectator Lane Behind #Shorts",
    "Every Month You Wait Costs Another Year #Shorts",
    "One Real Skill Beats Years of Guessing #Shorts",
    "Stop Studying Success. Step in the Room. #Shorts",
    "Build for Your Bloodline in Silence #Shorts",
    "Scrolling Keeps You Exactly Where You Are #Shorts",
    "The Blueprint Is Live. Your Move. #Shorts",
    "Why Most People Stay Stuck Watching #Shorts",
    "Plug Into a Real Execution Network #Shorts",
    "From Consumer to Operator in 180 Days #Shorts",
    "A Paycheck Caps You. Leverage Frees You. #Shorts",
    "Silence the Noise. Stack Real Assets. #Shorts",
    "Stop Waiting for the Perfect Moment #Shorts",
    "Change the Room. Change Your Standard. #Shorts",
    "Operators Don't Wait. They Execute. #Shorts",
]


# ==========================================
# 3. GLOBAL & PER-ACCOUNT STATE MANAGER
# ==========================================
def load_set_file(filepath):
    if not os.path.exists(filepath):
        return set()
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return {line.strip() for line in f if line.strip()}
    except Exception:
        return set()


def append_to_set_file(filepath, identifier, memory_set):
    if not identifier:
        return
    clean = str(identifier).strip()
    if clean and clean not in memory_set:
        memory_set.add(clean)
        try:
            with open(filepath, "a", encoding="utf-8") as f:
                f.write(f"{clean}\n")
        except Exception:
            pass


def load_global_burned_reels(filepath):
    raw = load_set_file(filepath)
    burned = set()
    for line in raw:
        burned.add(line)
        if ":" in line:
            part = line.split(":", 1)[1].strip()
            if part:
                burned.add(part)
    return burned


class AccountStateStore:
    def __init__(self, filepath=ACCOUNT_HISTORY_FILE):
        self.filepath = filepath
        self.data = self._load()

    def _load(self):
        if os.path.exists(self.filepath):
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    if isinstance(d, dict):
                        return d
            except Exception:
                pass
        return {}

    def save(self):
        try:
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
        except Exception as e:
            log(f"[STATE WARN] Could not save {self.filepath}: {e}")

    def _entry(self, account_id, label=""):
        key = str(account_id)
        if key not in self.data or not isinstance(self.data[key], dict):
            self.data[key] = {
                "label": label or key,
                "used_source_reels": [],
                "used_hooks": [],
                "used_end_ctas": [],
                "used_captions": [],
                "used_titles": [],
                "total_posts": 0,
                "last_posted_utc": "",
            }
        elif label:
            self.data[key]["label"] = label
        return self.data[key]

    def get_account_used_reels(self, account_id):
        return set(self._entry(account_id).get("used_source_reels", []))

    def _pick_non_repeating(self, entry, hist_key, pool_len):
        used = entry.setdefault(hist_key, [])
        remaining = [idx for idx in range(pool_len) if idx not in used]
        if not remaining:
            used.clear()
            remaining = list(range(pool_len))
        chosen = random.choice(remaining)
        used.append(chosen)
        if len(used) >= pool_len:
            entry[hist_key] = used[-(pool_len - 1):]
        return chosen

    def _pick_non_repeating_wave_aware(self, entry, hist_key, pool_len, wave_used=None):
        used = entry.setdefault(hist_key, [])
        wave_set = wave_used if wave_used is not None else set()
        remaining = [idx for idx in range(pool_len) if idx not in used and idx not in wave_set]
        if not remaining:
            remaining = [idx for idx in range(pool_len) if idx not in used]
        if not remaining:
            used.clear()
            remaining = [idx for idx in range(pool_len) if idx not in wave_set]
        if not remaining:
            remaining = list(range(pool_len))
        chosen = random.choice(remaining)
        used.append(chosen)
        if len(used) >= pool_len:
            entry[hist_key] = used[-(pool_len - 1):]
        if wave_used is not None:
            wave_used.add(chosen)
        return chosen

    def pick_copy_bundle(self, account_id, label="", platform="ig", wave_copy_state=None):
        entry = self._entry(account_id, label)
        ws = wave_copy_state if isinstance(wave_copy_state, dict) else {}

        hook_idx = self._pick_non_repeating_wave_aware(
            entry, "used_hooks", len(GOLD_HOOKS), ws.setdefault("hooks", set())
        )
        opener_idx = self._pick_non_repeating_wave_aware(
            entry, "used_cap_openers", len(CAPTION_OPENERS), ws.setdefault("openers", set())
        )
        middle_idx = self._pick_non_repeating_wave_aware(
            entry, "used_cap_middles", len(CAPTION_MIDDLES), ws.setdefault("middles", set())
        )
        cta_pool = YT_CTA_LINES if platform == "yt" else IG_CTA_LINES
        cta_hist_key = "used_yt_ctas" if platform == "yt" else "used_ig_ctas"
        cta_idx = self._pick_non_repeating_wave_aware(
            entry, cta_hist_key, len(cta_pool), ws.setdefault(f"ctas_{platform}", set())
        )
        title_idx = self._pick_non_repeating_wave_aware(
            entry, "used_titles", len(YT_TITLES), ws.setdefault("titles", set())
        )

        hook = GOLD_HOOKS[hook_idx]
        opener = CAPTION_OPENERS[opener_idx]
        middle = CAPTION_MIDDLES[middle_idx]
        cta_line = cta_pool[cta_idx]
        title = YT_TITLES[title_idx]

        if platform == "yt":
            extra_tags = random.sample([t for t in YT_TAGS if t != "#Shorts"], k=3)
            tags = " ".join(["#Shorts"] + extra_tags)
            caption = f"{opener}\n\n{middle}\n\n{cta_line}\n\n{tags}"
        else:
            tags = " ".join(random.sample(IG_TAGS, k=3))
            caption = f"{opener}\n\n{middle}\n\n{cta_line}\n\n{tags}"

        return hook, FIXED_END_CTA_LINES, caption, title

    def record_publish(self, account_id, reel_ids, label=""):
        entry = self._entry(account_id, label)
        used = entry.setdefault("used_source_reels", [])
        for rid in reel_ids:
            if rid not in used:
                used.append(rid)
        if len(used) > 2000:
            entry["used_source_reels"] = used[-2000:]
        entry["total_posts"] = int(entry.get("total_posts", 0)) + 1
        entry["last_posted_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.save()


# ==========================================
# 4. 5-LAYER AUTONOMOUS REEL HARVESTER
# ==========================================
def unescape_ig_payload(raw_text):
    if not raw_text:
        return ""
    s = raw_text
    for _ in range(2):
        s = s.replace(r"\\/", "/").replace(r"\/", "/")
        s = s.replace(r"\\u0026", "&").replace(r"\u0026", "&")
        s = s.replace(r"\\u0022", '"').replace(r"\u0022", '"')
        s = s.replace(r'\\"', '"').replace(r'\"', '"')
    return s.replace("&quot;", '"').replace("&amp;", "&")


def extract_ig_handle(raw_entry):
    if not raw_entry:
        return ""
    s = str(raw_entry).strip()
    if "instagram.com" in s.lower():
        try:
            parsed = urllib.parse.urlparse(s if s.startswith("http") else f"https://{s}")
            parts = [p for p in parsed.path.split("/") if p and p.lower() not in ("reel", "reels", "p", "stories", "tv")]
            if parts:
                return parts[0].strip().lstrip("@").lower()
        except Exception:
            pass
    return s.lstrip("@").split("?")[0].strip("/").strip().lower()


def resolve_and_normalize_link(raw_line):
    if not raw_line:
        return None, None
    match = re.search(r'(https?://[^\s"\'<>]+)', str(raw_line).strip())
    if not match:
        return None, None
    url = match.group(1).strip()
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc.lower().replace("m.instagram.com", "www.instagram.com")
    path = parsed.path.rstrip("/")
    ig_match = re.search(r'/(?:reel|reels|p)/([A-Za-z0-9_-]+)', path)
    if "instagram.com" in host and ig_match:
        shortcode = ig_match.group(1)
        return f"https://www.instagram.com/reel/{shortcode}/", f"ig_{shortcode}"
    clean_url = f"{parsed.scheme}://{host}{path}"
    return clean_url, clean_url


def probe_dur(path):
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", path],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15,
        )
        return float(r.stdout.decode().strip())
    except Exception:
        return 0.0


def probe_aud(path):
    try:
        r = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "a",
             "-show_entries", "stream=codec_type", "-of", "csv=p=0", path],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15,
        )
        return bool(r.stdout.decode().strip())
    except Exception:
        return False


def verify_high_quality_reel_source(video_path):
    if not os.path.exists(video_path) or os.path.getsize(video_path) < 220000:
        return False
    try:
        dur = probe_dur(video_path)
        if dur < 4.0 or dur > 95.0:
            return False
        cmd = [
            "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-of", "default=noprint_wrappers=1:nokey=1", video_path,
        ]
        res = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        lines = [x.strip() for x in res.stdout.decode("utf-8").strip().splitlines() if x.strip()]
        if len(lines) < 2:
            return False
        w, h = int(lines[0]), int(lines[1])
        return w >= 480 and h >= 640
    except Exception:
        return False


def save_and_verify_stream(raw_url, out_path, headers=None):
    if not raw_url or not raw_url.startswith("http"):
        return False
    try:
        r = requests.get(raw_url, headers=headers or BROWSER_HEADERS, allow_redirects=True, timeout=25)
        if r.status_code == 200 and len(r.content) > 220000:
            with open(out_path, "wb") as f:
                f.write(r.content)
            if verify_high_quality_reel_source(out_path):
                return True
            if os.path.exists(out_path):
                os.remove(out_path)
    except Exception:
        pass
    return False

def register_shortcode(handle, sc, v_url, seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog):
    if not sc or len(sc) < 8 or len(sc) > 15:
        return 0
    reserved = {"embed", "captioned", "reels", "stories", "explore", "accounts", handle.lower()}
    if sc.lower() in reserved:
        return 0
    cid = f"ig_{sc}"
    if cid in dead_shortcodes:
        return 0
    pool_entry = f"{handle}|{cid}"
    was_new = pool_entry not in discovered_pool_set
    append_to_set_file(DISCOVERED_POOL_FILE, pool_entry, discovered_pool_set)
    if cid in seen_shortcodes:
        return 0
    seen_shortcodes.add(cid)
    catalog.append((cid, v_url or "", f"https://www.instagram.com/reel/{sc}/", handle))
    return 1 if was_new else 0


def extract_all_shortcodes_from_text(handle, raw_text, seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog):
    added = 0
    clean = unescape_ig_payload(raw_text)
    for m in re.finditer(r'"shortcode"\s*:\s*"([A-Za-z0-9_-]{8,15})".{0,1200}?"video_url"\s*:\s*"(https?://[^"]+)"', clean, re.DOTALL):
        added += register_shortcode(handle, m.group(1), m.group(2), seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog)
    for sc in re.findall(r'"shortcode"\s*:\s*"([A-Za-z0-9_-]{8,15})"', clean):
        added += register_shortcode(handle, sc, "", seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog)
    for sc in re.findall(r'instagram\.com/(?:[A-Za-z0-9_.-]+/)?(?:reel|reels|p)/([A-Za-z0-9_-]{8,15})', clean):
        added += register_shortcode(handle, sc, "", seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog)
    for sc in re.findall(r'/(?:reel|reels|p)/([A-Za-z0-9_-]{8,15})/', clean):
        added += register_shortcode(handle, sc, "", seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog)
    return added


def harvest_handle_fresh_reels(handle, seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog, cookie_path=None):
    count = 0
    session = requests.Session()

    for embed_url in [f"https://www.instagram.com/{handle}/embed/captioned/", f"https://www.instagram.com/{handle}/embed/"]:
        try:
            headers = dict(BROWSER_HEADERS)
            headers["User-Agent"] = random.choice(USER_AGENTS)
            r = session.get(embed_url, headers=headers, timeout=15)
            if r.status_code == 200 and len(r.text) > 400:
                count += extract_all_shortcodes_from_text(handle, r.text, seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog)
        except Exception:
            pass

    try:
        api_headers = {
            "User-Agent": random.choice(USER_AGENTS),
            "X-IG-App-ID": "936619743392459",
            "X-ASBD-ID": "129477",
            "X-IG-WWW-Claim": "0",
            "X-Requested-With": "XMLHttpRequest",
            "Accept": "*/*",
            "Referer": f"https://www.instagram.com/{handle}/",
        }
        r = session.get(f"https://www.instagram.com/api/v1/users/web_profile_info/?username={handle}", headers=api_headers, timeout=15)
        if r.status_code == 200 and len(r.text) > 200:
            count += extract_all_shortcodes_from_text(handle, r.text, seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog)
            uid_match = re.search(r'"id"\s*:\s*"(\d{5,25})"', r.text)
            if uid_match:
                ig_uid = uid_match.group(1)
                variables = json.dumps({"id": ig_uid, "first": 50})
                for q_hash in ["69cba40317214236af40e7efa697781d", "e769aa130647d2354c40ea6a439bfc08"]:
                    gql_url = f"https://www.instagram.com/graphql/query/?query_hash={q_hash}&variables={urllib.parse.quote(variables)}"
                    gr = session.get(gql_url, headers=api_headers, timeout=15)
                    if gr.status_code == 200 and len(gr.text) > 200:
                        count += extract_all_shortcodes_from_text(handle, gr.text, seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog)
    except Exception:
        pass

    for m_url in [
        f"https://r.jina.ai/https://www.instagram.com/{handle}/reels/",
        f"https://r.jina.ai/https://www.instagram.com/{handle}/",
        f"https://www.ddinstagram.com/u/{handle}",
    ]:
        if count >= 14:
            break
        try:
            r = requests.get(m_url, headers=BROWSER_HEADERS, timeout=10)
            if r.status_code == 200 and len(r.text) > 200:
                count += extract_all_shortcodes_from_text(handle, r.text, seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog)
        except Exception:
            pass

    if count < 10:
        for profile_url in [f"https://www.instagram.com/{handle}/reels/", f"https://www.instagram.com/{handle}/"]:
            try:
                ydl_opts = {
                    "extract_flat": True,
                    "playlistend": 60,
                    "quiet": True,
                    "no_warnings": True,
                    "logger": SilentYTDLLogger(),
                    "socket_timeout": 12,
                    "http_headers": BROWSER_HEADERS,
                }
                if cookie_path:
                    ydl_opts["cookiefile"] = cookie_path
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(profile_url, download=False)
                    for entry in (info or {}).get("entries") or []:
                        if not entry:
                            continue
                        sc = entry.get("id") or ""
                        e_url = entry.get("url") or entry.get("webpage_url") or ""
                        if not sc and e_url:
                            m = re.search(r'/(?:reel|reels|p)/([A-Za-z0-9_-]{8,15})', e_url)
                            if m:
                                sc = m.group(1)
                        count += register_shortcode(handle, sc, "", seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog)
            except Exception:
                continue

    return count





def try_route_embed_page(shortcode, out_path):
    for prefix in ["reel", "p"]:
        for suffix in ["embed/captioned/", "embed/"]:
            embed_url = f"https://www.instagram.com/{prefix}/{shortcode}/{suffix}"
            try:
                r = requests.get(embed_url, headers=BROWSER_HEADERS, timeout=15)
                if r.status_code == 200 and len(r.text) > 500:
                    clean_html = unescape_ig_payload(r.text)
                    if '"is_video":false' in clean_html and '"video_url"' not in clean_html:
                        return False
                    urls = re.findall(r'"video_url"\s*:\s*"(https?://[^"]+)"', clean_html)
                    urls += re.findall(r'"contentUrl"\s*:\s*"(https?://[^"]+)"', clean_html)
                    urls += re.findall(r'<meta[^>]+property="og:video"[^>]+content="(https?://[^"]+)"', clean_html)
                    for u in urls:
                        if save_and_verify_stream(u, out_path):
                            return True
            except Exception:
                pass
    return False

def build_fresh_reel_catalog(dead_shortcodes, burned_reels, cookie_path=None):
    catalog = []
    seen_shortcodes = set()
    discovered_pool_set = load_set_file(DISCOVERED_POOL_FILE)

    clean_handles = []
    for raw in TARGET_IG_ACCOUNTS_TO_SCRAPE:
        h = extract_ig_handle(raw)
        if h and h not in clean_handles:
            clean_handles.append(h)

    active_handles_set = set(clean_handles)
    random.shuffle(clean_handles)

    for handle in clean_handles:
        c = harvest_handle_fresh_reels(
            handle, seen_shortcodes, dead_shortcodes, burned_reels, discovered_pool_set, catalog, cookie_path
        )
        log(f"[CATALOG] Harvested {c} new Reels from @{handle}")
        time.sleep(random.uniform(0.9, 1.8))

    restored = 0
    for entry in discovered_pool_set:
        if "|" in entry:
            h, cid = entry.split("|", 1)
            h, cid = h.strip().lower(), cid.strip()
            if (
                h in active_handles_set
                and cid.startswith("ig_")
                and cid not in seen_shortcodes
                and cid not in dead_shortcodes
            ):
                sc = cid[3:]
                seen_shortcodes.add(cid)
                catalog.append((cid, "", f"https://www.instagram.com/reel/{sc}/", h))
                restored += 1

    if os.path.exists(LINKS_FILE):
        try:
            with open(LINKS_FILE, "r", encoding="utf-8") as f:
                for line in f:
                    clean_u, cid = resolve_and_normalize_link(line.strip())
                    if clean_u and cid and cid not in seen_shortcodes and cid not in dead_shortcodes:
                        seen_shortcodes.add(cid)
                        catalog.append((cid, "", clean_u, "reel_links.txt"))
        except Exception:
            pass

    random.shuffle(catalog)
    log(f"[CATALOG READY] {len(catalog)} candidate Reels ready across {len(clean_handles)} sources ({restored} from pool).")
    return catalog
            
def try_route_bot_proxies(shortcode, out_path):
    for host in ["www.vxinstagram.com", "d.ddinstagram.com", "www.ddinstagram.com", "www.kkinstagram.com"]:
        proxy_url = f"https://{host}/reel/{shortcode}"
        try:
            r = requests.get(proxy_url, headers=BOT_EMBED_HEADERS, allow_redirects=True, timeout=18)
            if r.status_code == 200:
                if len(r.content) > 220000 and "video" in r.headers.get("Content-Type", "").lower():
                    with open(out_path, "wb") as f:
                        f.write(r.content)
                    if verify_high_quality_reel_source(out_path):
                        return True
                    if os.path.exists(out_path):
                        os.remove(out_path)
                clean_html = unescape_ig_payload(r.text)
                for og_u in re.findall(r'<meta[^>]+property="og:video(?::secure_url)?"[^>]+content="(https?://[^"]+)"', clean_html):
                    if save_and_verify_stream(og_u, out_path):
                        return True
        except Exception:
            pass
    try:
        r = requests.get(f"https://api.vxinstagram.com/reel/{shortcode}", headers=BOT_EMBED_HEADERS, timeout=15)
        if r.status_code == 200 and r.text.strip().startswith("{"):
            for m in r.json().get("media_extended") or []:
                if m.get("type") in ("video", "reel", None) and save_and_verify_stream(m.get("url", ""), out_path):
                    return True
    except Exception:
        pass
    return False


def try_route_graphql_and_ytdlp(shortcode, clean_url, out_path, cookie_path=None):
    for doc_id in ["8845758582119845", "10015901848480474"]:
        try:
            gql_headers = {
                "User-Agent": BROWSER_HEADERS["User-Agent"],
                "X-IG-App-ID": "936619743392459",
                "Content-Type": "application/x-www-form-urlencoded",
                "Origin": "https://www.instagram.com",
                "Referer": clean_url,
            }
            r = requests.post(
                "https://www.instagram.com/graphql/query",
                headers=gql_headers,
                data={"variables": json.dumps({"shortcode": shortcode}), "doc_id": doc_id},
                timeout=15,
            )
            if r.status_code == 200 and "video_url" in r.text:
                for raw_cdn in re.findall(r'"video_url"\s*:\s*"(https?://[^"]+)"', unescape_ig_payload(r.text)):
                    if save_and_verify_stream(raw_cdn, out_path):
                        return True
        except Exception:
            pass

    ydl_opts = {
        "format": "bestvideo[height<=1920][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": out_path,
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
        "logger": SilentYTDLLogger(),
        "socket_timeout": 18,
        "http_headers": BROWSER_HEADERS,
    }
    if cookie_path:
        ydl_opts["cookiefile"] = cookie_path
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.extract_info(clean_url, download=True)
        if verify_high_quality_reel_source(out_path):
            return True
        if os.path.exists(out_path):
            os.remove(out_path)
    except Exception:
        if os.path.exists(out_path):
            try:
                os.remove(out_path)
            except Exception:
                pass
    return False


def download_instagram_reel_all_routes(clean_url, out_path, cookie_path=None):
    ig_match = re.search(r'/(?:reel|reels|p)/([A-Za-z0-9_-]+)', clean_url)
    shortcode = ig_match.group(1) if ig_match else ""
    if not shortcode:
        return False
    if try_route_embed_page(shortcode, out_path):
        return True
    if try_route_bot_proxies(shortcode, out_path):
        return True
    if try_route_graphql_and_ytdlp(shortcode, clean_url, out_path, cookie_path):
        return True
    return False


def pick_exclusive_reels_for_account(
    account_key,
    master_catalog,
    burned_reels,
    account_used_reels,
    dead_shortcodes,
    used_in_wave,
    downloaded_files_to_clean,
    target_count=3,
    cookie_path=None,
):
    os.makedirs(ASSETS_DIR, exist_ok=True)

    # Group ALL available reels by source handle (excluding only confirmed dead shortcodes)
    by_source = {}
    for item in master_catalog:
        cid, media_url, permalink, src_handle = item
        if cid in dead_shortcodes:
            continue
        by_source.setdefault(src_handle, []).append(item)

    sources = [h for h, items in by_source.items() if items]
    if not sources:
        return [], []

    last_reel = None
    if account_used_reels:
        last_reel = next(reversed(account_used_reels)) if hasattr(account_used_reels, "__reversed__") else None

    picked_ids = []
    picked_paths = []
    tried_items = set()

    for _ in range(target_count):
        slot_picked = False
        src_order = sources[:]
        random.shuffle(src_order)

        for src_handle in src_order:
            pool = by_source[src_handle]
            fresh_choices = [x for x in pool if x[0] not in tried_items and x[0] != last_reel]
            choices = fresh_choices if fresh_choices else [x for x in pool if x[0] not in tried_items]
            if not choices:
                choices = pool[:]
            random.shuffle(choices)

            for canonical_id, media_url, permalink, source_handle in choices[:5]:
                tried_items.add(canonical_id)
                full_path = os.path.join(ASSETS_DIR, f"src_{account_key}_{canonical_id}.mp4")
                downloaded = False
                if media_url:
                    downloaded = save_and_verify_stream(media_url, full_path)
                if not downloaded and permalink:
                    downloaded = download_instagram_reel_all_routes(permalink, full_path, cookie_path)

                if downloaded:
                    used_in_wave.add(canonical_id)
                    picked_ids.append(canonical_id)
                    picked_paths.append(full_path)
                    downloaded_files_to_clean.append(full_path)
                    log(f"[PICK] @{source_handle} -> {canonical_id} -> {account_key} ({len(picked_paths)}/{target_count})")
                    slot_picked = True
                    break
                else:
                    append_to_set_file(DEAD_SHORTCODES_FILE, canonical_id, dead_shortcodes)
            if slot_picked:
                break

        if not slot_picked:
            break

    return picked_ids, picked_paths


# ==========================================
# 5. GRAPH API ACCOUNT DISCOVERY
# ==========================================
def allowed_ig(username, page_name):
    u = (username or "").strip().lower()
    p = (page_name or "").strip().lower()
    if u in GREEN:
        return True
    if u in FLAGGED:
        return False
    return not any(re.search(rf"(^|[^a-z0-9]){re.escape(b)}([^0-9]|$)", p) for b in FLAGGED)


def get_connected_instagram_accounts(tokens):
    accounts, seen_ig_ids = [], set()
    for token in tokens:
        try:
            url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/me/accounts"
            params = {
                "fields": "id,name,access_token,instagram_business_account{id,username}",
                "limit": 100,
                "access_token": token,
            }
            response = requests.get(url, params=params, timeout=(10, 20)).json()
            if "error" in response:
                log(f"[TOKEN WARN] {response['error'].get('message')}")
                continue
            for page in response.get("data", []):
                ig_biz = page.get("instagram_business_account")
                if not ig_biz or "id" not in ig_biz:
                    continue
                ig_id = str(ig_biz["id"])
                ig_user = ig_biz.get("username", "")
                page_name = page.get("name", "ARC")
                if ig_id not in seen_ig_ids and allowed_ig(ig_user, page_name):
                    seen_ig_ids.add(ig_id)
                    accounts.append({
                        "page_id": page.get("id"),
                        "page_name": page_name,
                        "page_token": page.get("access_token", token),
                        "ig_user_id": ig_id,
                        "ig_username": ig_user,
                        "token": token,
                    })
        except Exception as e:
            log(f"[TOKEN ERR] {e}")
    log(f"[FLEET] {len(accounts)} active IG accounts: {[a['ig_username'] or a['page_name'] for a in accounts]}")
    return accounts


# ==========================================
# 6. SMOOTH ORIGINAL MASHUP ENGINE (NO VOICEOVER)
# ==========================================
def esc_dt(text):
    return (
        text.replace("\\", "")
        .replace("'", "")
        .replace(":", " -")
        .replace(",", "")
        .replace("%", "")
    )


def get_bold_font():
    if os.path.exists(FONT_BOLD) and os.path.getsize(FONT_BOLD) > 15000:
        return FONT_BOLD
    urls = [
        "https://raw.githubusercontent.com/JulietaUla/Montserrat/master/fonts/ttf/Montserrat-Bold.ttf",
        "https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Bold.ttf",
    ]
    for u in urls:
        try:
            r = requests.get(u, timeout=15)
            if r.status_code == 200 and len(r.content) > 15000:
                with open(FONT_BOLD, "wb") as f:
                    f.write(r.content)
                return FONT_BOLD
        except Exception:
            pass
    for fallback in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if os.path.exists(fallback):
            return fallback
    return "DejaVuSans-Bold"


def detect_clean_shot_window(src_path, target_dur):
    tot = probe_dur(src_path)
    if tot <= target_dur + 0.3:
        return 0.0, round(max(1.5, tot - 0.1), 2)

    cuts = [0.2]
    try:
        r = subprocess.run(
            ["ffmpeg", "-nostdin", "-hide_banner", "-i", src_path,
             "-vf", "select='gt(scene,0.32)',showinfo", "-f", "null", "-"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30,
        )
        for m in re.finditer(r"pts_time:([0-9]+\.?[0-9]*)", r.stderr.decode(errors="ignore")):
            t = float(m.group(1))
            if 0.4 <= t <= tot - 0.4 and (t - cuts[-1]) >= 0.8:
                cuts.append(t)
    except Exception:
        pass
    cuts.append(max(0.2, tot - 0.2))

    good_shots = []
    for i in range(len(cuts) - 1):
        s = round(cuts[i] + 0.06, 2)
        e = round(cuts[i + 1] - 0.06, 2)
        if e - s >= target_dur:
            good_shots.append((s, e - target_dur))

    if good_shots:
        s_min, s_max = random.choice(good_shots)
        start_t = round(random.uniform(s_min, max(s_min, s_max)), 2)
        return start_t, round(target_dur, 2)

    max_st = max(0.2, tot - target_dur - 0.2)
    start_t = round(random.uniform(0.2, max_st), 2)
    return start_t, round(target_dur, 2)


def build_mashup_command(source_paths, out_mp4, hook_lines, end_cta_lines, font_path):
    valid = []
    for p in source_paths:
        if os.path.exists(p):
            d = probe_dur(p)
            if d >= 2.2:
                valid.append((p, d, probe_aud(p)))

    if not valid:
        raise RuntimeError("No valid downloaded source clips available for rendering.")

    random.shuffle(valid)

    xfade_d = 0.18
    end_d = END_SCREEN_DUR
    end_xfade_d = END_XFADE_DUR
    target_body = TARGET_BODY_DUR  # ~10.25s body + 5.00s end card - 0.25s xfade = ~15.00s total

    segments = []
    num_initial = 4
    raw_needed = target_body + xfade_d * (num_initial - 1)
    base_seg = raw_needed / num_initial

    usage_count = {}
    for idx in range(num_initial):
        p, d, has_a = valid[idx % len(valid)]
        use_n = usage_count.get(p, 0)
        usage_count[p] = use_n + 1
        max_usable = max(1.6, round(d - 0.35, 2))
        seg_target = round(min(max_usable, max(1.8, random.uniform(base_seg - 0.18, base_seg + 0.18))), 2)
        if use_n == 0:
            st, seg_len = detect_clean_shot_window(p, seg_target)
        else:
            span = max(0.2, d - seg_target - 0.2)
            st = round(min(span, max(0.15, (span * ((use_n * 0.43 + random.uniform(0.05, 0.25)) % 1.0)))), 2)
            seg_len = round(min(seg_target, max(1.5, d - st - 0.1)), 2)
        segments.append([p, st, seg_len, d, has_a])

    def calc_body_dur(segs):
        return round(sum(s[2] for s in segs) - xfade_d * (len(segs) - 1), 2)

    guard = 0
    while calc_body_dur(segments) < 9.80 and len(segments) < 6 and guard < 6:
        guard += 1
        p, d, has_a = max(valid, key=lambda x: x[1])
        deficit = target_body - calc_body_dur(segments) + xfade_d
        seg_len = round(min(max(1.6, deficit), max(1.6, d - 0.35)), 2)
        span = max(0.2, d - seg_len - 0.2)
        st = round(random.uniform(0.15, span), 2)
        segments.append([p, st, seg_len, d, has_a])

    body_d = calc_body_dur(segments)
    if body_d > 10.55:
        excess = round(body_d - target_body, 2)
        if segments[-1][2] - excess >= 1.6:
            segments[-1][2] = round(segments[-1][2] - excess, 2)
            body_d = calc_body_dur(segments)

    tot_d = round(body_d + end_d - end_xfade_d, 2)

    aud_candidates = [s for s in segments if s[4]]
    aud_candidates.sort(key=lambda x: x[3], reverse=True)
    aud_path = aud_candidates[0][0] if aud_candidates else None
    bed_ok = (aud_path is None) and os.path.exists(EXTRA_BED) and os.path.getsize(EXTRA_BED) > 5000
    if bed_ok:
        aud_path = EXTRA_BED

    aud_speed = round(random.uniform(1.02, 1.05), 3)

    ow, oh = 1080, 1920
    zoom_pct = random.uniform(1.025, 1.055)
    sw = int(round(ow * zoom_pct / 2.0) * 2)
    sh = int(round(oh * zoom_pct / 2.0) * 2)
    con = round(random.uniform(1.03, 1.07), 3)
    sat = round(random.uniform(1.04, 1.10), 3)
    gam = round(random.uniform(0.98, 1.02), 3)

    inputs = []
    for p, _, _, _, _ in segments:
        inputs.extend(["-i", p])

    logo_in_idx = None
    has_logo = os.path.exists(ARC_LOGO) and os.path.getsize(ARC_LOGO) > 1000
    if has_logo:
        logo_in_idx = len(segments)
        inputs.extend(["-loop", "1", "-framerate", "30", "-t", f"{end_d:.2f}", "-i", ARC_LOGO])

    aud_in_idx = None
    if aud_path:
        aud_in_idx = len(segments) + (1 if has_logo else 0)
        inputs.extend(["-stream_loop", "-1", "-i", aud_path])

    filters = []
    for i, (_, st, seg_len, _, _) in enumerate(segments):
        filters.append(
            f"[{i}:v]trim=start={st}:duration={seg_len},setpts=PTS-STARTPTS,"
            f"fps=30,settb=AVTB,"
            f"scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={ow}:{oh}:(iw-{ow})/2:(ih-{oh})/2,"
            f"setsar=1,unsharp=5:5:0.35:3:3:0.0,"
            f"eq=contrast={con}:saturation={sat}:gamma={gam}:brightness=0.004,"
            f"format=yuv420p[v{i}]"
        )

    prev = "v0"
    offset = round(segments[0][2] - xfade_d, 3)
    for i in range(1, len(segments)):
        nxt_lbl = f"xf{i}"
        filters.append(
            f"[{prev}][v{i}]xfade=transition=fade:duration={xfade_d}:offset={offset}[{nxt_lbl}]"
        )
        prev = nxt_lbl
        offset = round(offset + segments[i][2] - xfade_d, 3)

    h1, h2 = esc_dt(hook_lines[0]), esc_dt(hook_lines[1])
    hook_end = min(3.5, round(body_d - 0.4, 2))
    filters.append(
        f"[{prev}]"
        f"drawtext=fontfile='{font_path}':text='{h1}':"
        f"fontcolor=0xF5C542:fontsize=52:"
        f"borderw=4:bordercolor=black@0.90:"
        f"shadowcolor=black@0.85:shadowx=2:shadowy=4:"
        f"x=(w-text_w)/2:y=260:enable='between(t,0.0,{hook_end})',"
        f"drawtext=fontfile='{font_path}':text='{h2}':"
        f"fontcolor=0xF5C542:fontsize=52:"
        f"borderw=4:bordercolor=black@0.90:"
        f"shadowcolor=black@0.85:shadowx=2:shadowy=4:"
        f"x=(w-text_w)/2:y=332:enable='between(t,0.0,{hook_end})',"
        f"fps=30,settb=AVTB,setsar=1,format=yuv420p[body_v]"
    )

    punch = esc_dt(FIXED_END_PUNCHLINE)
    cta_l1 = esc_dt(end_cta_lines[0])
    cta_l2 = esc_dt(end_cta_lines[1])
    cta_l3 = esc_dt(end_cta_lines[2])

    filters.append(
        f"color=c=0x080706:s={ow}x{oh}:r=30:d={end_d:.2f},fps=30,settb=AVTB,setsar=1,format=yuv420p[ec_bg]"
    )
    if has_logo and logo_in_idx is not None:
        filters.append(
            f"[{logo_in_idx}:v]scale=400:400:force_original_aspect_ratio=decrease:flags=lanczos,format=rgba[logo_s]"
        )
        filters.append(
            f"[ec_bg][logo_s]overlay=(W-w)/2:390+(400-h)/2:shortest=1:format=auto[ec_base]"
        )
        logo_fallback_dt = ""
    else:
        filters.append("[ec_bg]null[ec_base]")
        logo_fallback_dt = (
            f"drawtext=fontfile='{font_path}':text='A R C':"
            f"fontcolor=0xF5C542:fontsize=124:"
            f"borderw=3:bordercolor=black@0.90:"
            f"x=(w-text_w)/2:y=530,"
        )

    filters.append(
        f"[ec_base]"
        f"{logo_fallback_dt}"
        f"drawbox=x=(iw-260)/2:y=835:w=260:h=4:color=0xF5C542@0.92:t=fill,"
        f"drawtext=fontfile='{font_path}':text='{punch}':"
        f"fontcolor=0xF5C542:fontsize=56:"
        f"borderw=3:bordercolor=black@0.85:"
        f"shadowcolor=black@0.80:shadowx=0:shadowy=4:"
        f"x=(w-text_w)/2:y=890,"
        f"drawbox=x=90:y=1010:w=900:h=290:color=0x14120E@0.92:t=fill,"
        f"drawbox=x=90:y=1010:w=900:h=3:color=0xF5C542@0.85:t=fill,"
        f"drawbox=x=90:y=1297:w=900:h=3:color=0xF5C542@0.85:t=fill,"
        f"drawtext=fontfile='{font_path}':text='{cta_l1}':"
        f"fontcolor=0xFFFFFF:fontsize=54:"
        f"shadowcolor=black@0.80:shadowx=0:shadowy=3:"
        f"x=(w-text_w)/2:y=1045,"
        f"drawtext=fontfile='{font_path}':text='{cta_l2}':"
        f"fontcolor=0xF5C542:fontsize=56:"
        f"shadowcolor=black@0.80:shadowx=0:shadowy=3:"
        f"x=(w-text_w)/2:y=1122,"
        f"drawtext=fontfile='{font_path}':text='{cta_l3}':"
        f"fontcolor=0xFFFFFF:fontsize=48:"
        f"shadowcolor=black@0.80:shadowx=0:shadowy=3:"
        f"x=(w-text_w)/2:y=1202,"
        f"fps=30,settb=AVTB,setsar=1,setpts=PTS-STARTPTS,format=yuv420p[end_v]"
    )

    end_offset = round(body_d - end_xfade_d, 3)
    filters.append(
        f"[body_v][end_v]xfade=transition=fade:duration={end_xfade_d}:offset={end_offset},format=yuv420p[vout]"
    )

    fade_out_st = max(0.2, round(tot_d - 0.45, 2))
    if aud_in_idx is not None:
        filters.append(
            f"[{aud_in_idx}:a]aresample=48000,aformat=channel_layouts=stereo,"
            f"atempo={aud_speed},atrim=0:{tot_d:.2f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d=0.15,afade=t=out:st={fade_out_st:.2f}:d=0.45,"
            f"loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
        )
    else:
        filters.append(
            f"anullsrc=r=48000:cl=stereo,atrim=0:{tot_d:.2f},asetpts=PTS-STARTPTS[aout]"
        )

    cmd = [
        "ffmpeg", "-y", "-nostdin", "-hide_banner", "-loglevel", "error",
        *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "[aout]",
        "-t", f"{tot_d:.2f}",
        "-c:v", "libx264", "-preset", "faster", "-crf", "18",
        "-maxrate", "8M", "-bufsize", "16M",
        "-profile:v", "high", "-level", "4.1",
        "-pix_fmt", "yuv420p", "-r", "30",
        "-g", "60", "-keyint_min", "60", "-sc_threshold", "0",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart", "-use_editlist", "0",
        "-map_metadata", "-1",
        out_mp4,
    ]
    return cmd, tot_d, aud_speed


def render_original_mashup(source_paths, out_mp4, hook_lines, end_cta_lines, font_path):
    cmd, tot_d, aud_speed = build_mashup_command(source_paths, out_mp4, hook_lines, end_cta_lines, font_path)
    res = subprocess.run(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180)
    if res.returncode != 0 or not os.path.exists(out_mp4) or os.path.getsize(out_mp4) < 50000:
        raise RuntimeError(f"FFmpeg render failed: {res.stderr.decode(errors='ignore')[-500:]}")
    log(f"[RENDER OK] {out_mp4} ({tot_d:.2f}s | {len(source_paths)} reels + 5s ARC CTA | audio {aud_speed}x)")


# ==========================================
# 7. IG & YOUTUBE PUBLISHING
# ==========================================
def publish_ig_reel(ig_user_id, mp4_path, caption, access_token, api_ver=META_UPLOAD_API_VERSION):
    base = f"https://graph.facebook.com/{api_ver}"

    c_res = requests.post(
        f"{base}/{ig_user_id}/media",
        data={
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
            "share_to_feed": "true",
            "access_token": access_token,
        },
        timeout=30,
    ).json()
    cid = c_res.get("id")
    upload_uri = c_res.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{api_ver}/{cid}"
    if not cid:
        raise RuntimeError(f"Container create failed: {c_res}")

    fsize = os.path.getsize(mp4_path)
    with open(mp4_path, "rb") as f:
        u_res = requests.post(
            upload_uri,
            headers={
                "Authorization": f"OAuth {access_token}",
                "Content-Type": "application/octet-stream",
                "offset": "0",
                "file_size": str(fsize),
            },
            data=f,
            timeout=90,
        ).json()
    if not u_res.get("success"):
        raise RuntimeError(f"Meta binary upload failed: {u_res}")

    last_st = {}
    for _ in range(18):
        time.sleep(5)
        st = requests.get(
            f"{base}/{cid}",
            params={"fields": "id,status,status_code,video_status", "access_token": access_token},
            timeout=20,
        ).json()
        last_st = st
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Meta rejected video: {st}")
    else:
        raise RuntimeError(f"Meta processing timed out (90s): {last_st}")

    p_res = requests.post(
        f"{base}/{ig_user_id}/media_publish",
        data={"creation_id": cid, "access_token": access_token},
        timeout=30,
    ).json()
    if not p_res.get("id"):
        raise RuntimeError(f"Meta publish failed: {p_res}")
    log(f"[IG OK] Media ID: {p_res['id']}")
    return p_res["id"]


def publish_short_to_youtube(file_path, title, description, refresh_token):
    tok_res = requests.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": YT_ID,
            "client_secret": YT_SEC,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        },
        timeout=20,
    ).json()
    access_token = tok_res.get("access_token")
    if not access_token:
        raise RuntimeError(f"YT OAuth failed: {tok_res}")
    init = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json; charset=UTF-8"},
        data=json.dumps({
            "snippet": {"title": title[:95], "description": description, "categoryId": "22"},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False},
        }),
        timeout=30,
    )
    upload_url = init.headers.get("Location")
    if not upload_url:
        raise RuntimeError(f"YT init failed: {init.text}")
    with open(file_path, "rb") as f:
        up = requests.put(upload_url, headers={"Content-Type": "video/mp4"}, data=f, timeout=180)
    if up.status_code not in (200, 201):
        raise RuntimeError(f"YT upload failed: {up.text}")
    log(f"[YT OK] Video ID: {up.json().get('id')}")


# ==========================================
# 8. MAIN EXECUTION
# ==========================================
def main():
    wave_start_ts = time.time()
    log("=== ARC AUTONOMOUS ENGINE v2 (NO-VO SMOOTH MASHUP) STARTED ===")

    if not META_TOKENS and not (YT_ID and YT_SEC and YT_TOKS):
        log("[ERROR] Neither META_TOKEN nor YT credentials found in environment.")
        return

    cookie_path = None
    if IG_COOKIES_RAW:
        try:
            tf = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8")
            tf.write(IG_COOKIES_RAW)
            tf.close()
            cookie_path = tf.name
        except Exception:
            cookie_path = None

    downloaded_files_to_clean = []
    try:
        font_path = get_bold_font()
        burned_reels = load_global_burned_reels(HISTORY_FILE)
        dead_shortcodes = load_set_file(DEAD_SHORTCODES_FILE)
        account_store = AccountStateStore(ACCOUNT_HISTORY_FILE)

        wave_accounts = get_connected_instagram_accounts(META_TOKENS) if META_TOKENS else []
        random.shuffle(wave_accounts)

        master_catalog = build_fresh_reel_catalog(dead_shortcodes, burned_reels, cookie_path)
        if not master_catalog:
            raise RuntimeError("Zero Reels discovered in catalog or pool.")

        used_in_wave = set()
        wave_copy_state = {}
        ig_ok, yt_ok = 0, 0
        total_nodes = len(wave_accounts) + (len(YT_TOKS) if (YT_ID and YT_SEC and YT_TOKS) else 0)
        clips_per_video = 4 if len(master_catalog) >= 4 else max(1, len(master_catalog))
        log(f"[CONFIG] Stitching {clips_per_video} reels (~10s) + 5s ARC logo CTA (~15s total) per account ({total_nodes} nodes).")

        # --- INSTAGRAM FLEET ---
        total_ig = len(wave_accounts)
        for index, acc in enumerate(wave_accounts):
            ig_uid = str(acc["ig_user_id"])
            label = acc["ig_username"] or acc["page_name"]
            log(f"\n--- IG [{index + 1}/{total_ig}]: {label} ({ig_uid}) ---")
            out_mp4 = f"arc_ig_{index}.mp4"
            posted_this_node = False
            try:
                acc_used = account_store.get_account_used_reels(ig_uid)
                picked_ids, picked_paths = pick_exclusive_reels_for_account(
                    ig_uid, master_catalog, burned_reels, acc_used, dead_shortcodes,
                    used_in_wave, downloaded_files_to_clean, target_count=clips_per_video, cookie_path=cookie_path,
                )
                if not picked_paths:
                    log(f"[OVERFLOW] No fresh unused Reels left for {label}, moving on...")
                    continue

                hook, end_cta, caption, _ = account_store.pick_copy_bundle(ig_uid, label, platform="ig", wave_copy_state=wave_copy_state)
                render_original_mashup(picked_paths, out_mp4, hook, end_cta, font_path)
                publish_ig_reel(ig_user_id=ig_uid, mp4_path=out_mp4, caption=caption, access_token=acc["token"])

                for rid in picked_ids:
                    append_to_set_file(HISTORY_FILE, rid, burned_reels)
                account_store.record_publish(ig_uid, picked_ids, label)
                ig_ok += 1
                posted_this_node = True
            except Exception as e:
                log(f"[IG SKIP] {label}: {e}")
            finally:
                if os.path.exists(out_mp4):
                    try:
                        os.remove(out_mp4)
                    except Exception:
                        pass

            if posted_this_node and index < total_ig - 1:
                wait_s = random.randint(45, 105)
                log(f"[WAIT] {wait_s}s before next IG account...")
                time.sleep(wait_s)

        # --- YOUTUBE SHORTS FLEET ---
        if YT_ID and YT_SEC and YT_TOKS:
            yt_indices = list(range(len(YT_TOKS)))
            random.shuffle(yt_indices)
            total_yt = len(yt_indices)
            for pos, orig_idx in enumerate(yt_indices):
                rtok = YT_TOKS[orig_idx]
                yt_key = f"yt_{orig_idx}"
                log(f"\n--- YT [{pos + 1}/{total_yt}] (channel #{orig_idx + 1}) ---")
                out_mp4 = f"arc_yt_{orig_idx}.mp4"
                posted_this_node = False
                try:
                    acc_used = account_store.get_account_used_reels(yt_key)
                    picked_ids, picked_paths = pick_exclusive_reels_for_account(
                        yt_key, master_catalog, burned_reels, acc_used, dead_shortcodes,
                        used_in_wave, downloaded_files_to_clean, target_count=clips_per_video, cookie_path=cookie_path,
                    )
                    if not picked_paths:
                        log(f"[OVERFLOW] No fresh unused Reels left for {yt_key}, moving on...")
                        continue

                    hook, end_cta, caption, title = account_store.pick_copy_bundle(yt_key, yt_key, platform="yt", wave_copy_state=wave_copy_state)
                    render_original_mashup(picked_paths, out_mp4, hook, end_cta, font_path)
                    publish_short_to_youtube(out_mp4, title, caption, rtok)

                    for rid in picked_ids:
                        append_to_set_file(HISTORY_FILE, rid, burned_reels)
                    account_store.record_publish(yt_key, picked_ids, yt_key)
                    yt_ok += 1
                    posted_this_node = True
                except Exception as e:
                    log(f"[YT SKIP] channel #{orig_idx + 1}: {e}")
                finally:
                    if os.path.exists(out_mp4):
                        try:
                            os.remove(out_mp4)
                        except Exception:
                            pass

                if posted_this_node and pos < total_yt - 1:
                    wait_s = random.randint(25, 55)
                    log(f"[WAIT] {wait_s}s before next YT channel...")
                    time.sleep(wait_s)

        total_ok = ig_ok + yt_ok
        log(f"\n=== WAVE DONE: {ig_ok}/{len(wave_accounts)} IG | {yt_ok}/{len(YT_TOKS)} YT in {int(time.time() - wave_start_ts)}s ===")
        if total_ok == 0:
            raise RuntimeError("Zero uploads succeeded across IG and YT.")
    finally:
        for fpath in downloaded_files_to_clean:
            if fpath and os.path.exists(fpath):
                try:
                    os.remove(fpath)
                except Exception:
                    pass
        if cookie_path and os.path.exists(cookie_path):
            try:
                os.remove(cookie_path)
            except Exception:
                pass


if __name__ == "__main__":
    try:
        main()
    except Exception as fatal_err:
        log(f"[FATAL] Exception caught: {fatal_err}")
        sys.exit(1)
# END_ARC_ENGINE
