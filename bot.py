"""
テキスト＆VCレベルBot
- テキスト: 送った文字数に応じてXP
- VC: 1分ごとにXP（1人きり・スピーカーミュート・AFKチャンネルは対象外）
"""
import os
import sqlite3
import asyncio
import discord
from discord import app_commands
from discord.ext import commands, tasks
from card import render_card, THEMES, DEFAULT_THEME

TOKEN = os.environ["DISCORD_BOT_TOKEN"]
DB_PATH = os.environ.get("DB_PATH", "data/levels.db")

# ===== バランス調整 =====
TEXT_XP_MIN = 3           # 短文でももらえる最低XP
TEXT_XP_PER_CHARS = 5     # 何文字で+1XPか
TEXT_XP_MAX = 30          # 1メッセージの上限XP
VC_XP_PER_MIN = 8         # VC 1分あたりのXP


def xp_for_next(level: int) -> int:
    """level → level+1 に必要なXP"""
    return 5 * level * level + 50 * level + 100


def level_from_xp(total: int):
    """累計XP → (レベル, 今のレベル内XP, 次まで必要XP)"""
    level = 0
    while total >= xp_for_next(level):
        total -= xp_for_next(level)
        level += 1
    return level, total, xp_for_next(level)


# ===== DB =====
os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
db = sqlite3.connect(DB_PATH)
db.execute("""CREATE TABLE IF NOT EXISTS users (
    guild_id INTEGER, user_id INTEGER,
    text_xp INTEGER DEFAULT 0, vc_xp INTEGER DEFAULT 0,
    messages INTEGER DEFAULT 0, chars INTEGER DEFAULT 0,
    vc_minutes INTEGER DEFAULT 0,
    PRIMARY KEY (guild_id, user_id))""")
db.execute("""CREATE TABLE IF NOT EXISTS card_theme (
    user_id INTEGER PRIMARY KEY, theme TEXT)""")
db.commit()


def get_theme(uid):
    row = db.execute("SELECT theme FROM card_theme WHERE user_id=?", (uid,)).fetchone()
    return row[0] if row and row[0] in THEMES else DEFAULT_THEME


def set_theme(uid, theme):
    db.execute("INSERT INTO card_theme (user_id, theme) VALUES (?, ?) "
               "ON CONFLICT(user_id) DO UPDATE SET theme=excluded.theme", (uid, theme))
    db.commit()


def get_user(gid, uid):
    db.execute("INSERT OR IGNORE INTO users (guild_id, user_id) VALUES (?, ?)", (gid, uid))
    row = db.execute(
        "SELECT text_xp, vc_xp, messages, chars, vc_minutes FROM users WHERE guild_id=? AND user_id=?",
        (gid, uid)).fetchone()
    return dict(zip(["text_xp", "vc_xp", "messages", "chars", "vc_minutes"], row))


def add_xp(gid, uid, kind, xp, chars=0, minutes=0):
    get_user(gid, uid)
    if kind == "text":
        db.execute("UPDATE users SET text_xp=text_xp+?, messages=messages+1, chars=chars+? "
                   "WHERE guild_id=? AND user_id=?", (xp, chars, gid, uid))
    else:
        db.execute("UPDATE users SET vc_xp=vc_xp+?, vc_minutes=vc_minutes+? "
                   "WHERE guild_id=? AND user_id=?", (xp, minutes, gid, uid))
    db.commit()


# ===== Bot =====
intents = discord.Intents.default()
intents.message_content = True   # 文字数を数えるのに必要
intents.voice_states = True
bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready():
    await bot.tree.sync()
    if not vc_loop.is_running():
        vc_loop.start()
    print(f"ログイン: {bot.user}")


@bot.event
async def on_message(msg: discord.Message):
    if msg.author.bot or msg.guild is None:
        return
    chars = len(msg.content.strip())
    if chars == 0 and not msg.attachments:
        return
    xp = min(TEXT_XP_MAX, TEXT_XP_MIN + chars // TEXT_XP_PER_CHARS)
    add_xp(msg.guild.id, msg.author.id, "text", xp, chars=chars)


@tasks.loop(minutes=1)
async def vc_loop():
    for guild in bot.guilds:
        for vc in guild.voice_channels + guild.stage_channels:
            if guild.afk_channel and vc.id == guild.afk_channel.id:
                continue
            humans = [m for m in vc.members if not m.bot]
            if len(humans) < 2:      # 1人きりはカウントしない
                continue
            for m in humans:
                vs = m.voice
                if vs is None or vs.self_deaf or vs.deaf:   # スピーカーミュートは対象外
                    continue
                add_xp(guild.id, m.id, "vc", VC_XP_PER_MIN, minutes=1)


def fmt_minutes(mins):
    h, m = divmod(mins, 60)
    return f"{h}時間{m}分" if h else f"{m}分"


async def build_rank_card(guild: discord.Guild, user: discord.Member, theme: str):
    d = get_user(guild.id, user.id)
    tl, tc, tn = level_from_xp(d["text_xp"])
    vl, vc, vn = level_from_xp(d["vc_xp"])
    try:
        avatar = await user.display_avatar.replace(size=512, format="png").read()
    except Exception:
        avatar = b""
    buf = await asyncio.to_thread(
        render_card, avatar, user.display_name, user.name,
        {"level": tl, "cur": tc, "need": tn,
         "detail": f"発言 {d['messages']:,}回・{d['chars']:,}文字"},
        {"level": vl, "cur": vc, "need": vn,
         "detail": f"通話 {fmt_minutes(d['vc_minutes'])}"},
        theme, guild.name,
    )
    return discord.File(buf, "rank.png")


class ThemeSelect(discord.ui.Select):
    def __init__(self, owner_id: int, current: str):
        self.owner_id = owner_id
        options = [
            discord.SelectOption(label=name, value=key, emoji=emoji, default=(key == current))
            for key, (name, emoji, *_rest) in THEMES.items()
        ]
        super().__init__(placeholder="カードのデザインを選ぶ", options=options)

    async def callback(self, inter: discord.Interaction):
        if inter.user.id != self.owner_id:
            await inter.response.send_message("このメニューは本人しか使えないよ！", ephemeral=True)
            return
        theme = self.values[0]
        set_theme(self.owner_id, theme)
        await inter.response.defer()
        file = await build_rank_card(inter.guild, inter.user, theme)
        await inter.edit_original_response(attachments=[file], view=ThemeView(self.owner_id, theme))


class ThemeView(discord.ui.View):
    def __init__(self, owner_id: int, current: str):
        super().__init__(timeout=180)
        self.add_item(ThemeSelect(owner_id, current))


@bot.tree.command(name="rank", description="テキストレベルとVCレベルをカードで見る")
@app_commands.describe(user="見たい人（空なら自分）")
async def rank(inter: discord.Interaction, user: discord.Member | None = None):
    user = user or inter.user
    await inter.response.defer()
    theme = get_theme(user.id)
    file = await build_rank_card(inter.guild, user, theme)
    if user.id == inter.user.id:
        await inter.followup.send(file=file, view=ThemeView(user.id, theme))
    else:
        await inter.followup.send(file=file)


@bot.tree.command(name="top", description="レベルランキング")
@app_commands.describe(kind="どっちのランキング？")
@app_commands.choices(kind=[
    app_commands.Choice(name="💬 テキスト", value="text"),
    app_commands.Choice(name="🎙️ VC", value="vc"),
])
async def top(inter: discord.Interaction, kind: app_commands.Choice[str]):
    col = "text_xp" if kind.value == "text" else "vc_xp"
    rows = db.execute(f"SELECT user_id, {col}, chars, vc_minutes FROM users "
                      f"WHERE guild_id=? AND {col}>0 ORDER BY {col} DESC LIMIT 10",
                      (inter.guild.id,)).fetchall()
    medals = ["🥇", "🥈", "🥉"]
    lines = []
    for i, (uid, xp, chars, mins) in enumerate(rows):
        lv = level_from_xp(xp)[0]
        mark = medals[i] if i < 3 else f"`{i+1}.`"
        extra = f"{chars:,}文字" if kind.value == "text" else fmt_minutes(mins)
        lines.append(f"{mark} <@{uid}> — **Lv.{lv}**（{extra}）")
    e = discord.Embed(title=f"{kind.name} ランキング",
                      description="\n".join(lines) or "まだ誰もいないよ",
                      color=0xFEE75C)
    await inter.response.send_message(embed=e, allowed_mentions=discord.AllowedMentions.none())


bot.run(TOKEN)
