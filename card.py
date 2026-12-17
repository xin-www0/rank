"""/rank 用のカード画像（テーマ切り替え式）"""
import io
import os
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
# 丸ゴシック（M PLUS Rounded 1c など）を fonts/ に置けば優先して使う
FONT_CANDIDATES = [
    os.path.join(HERE, "fonts", "MPLUSRounded1c-ExtraBold.ttf"),
    os.path.join(HERE, "fonts", "MPLUSRounded1c-Bold.ttf"),
    os.path.join(HERE, "fonts", "NotoSansJP-Bold.otf"),
]
FONT_PATH = next(p for p in FONT_CANDIDATES if os.path.exists(p))

S = 2
W, H = 1000, 400

BG = [(255, 214, 232), (230, 214, 255), (206, 240, 236)]   # ピンク→ラベンダー→ミント
CARD = (255, 255, 255, 215)
INK = (110, 74, 120)          # 文字（やさしいプラム色）
INK_SUB = (176, 140, 180)
PINK = ((255, 150, 190), (255, 190, 140))     # テキスト: ピンク→ピーチ
MINT = ((120, 214, 200), (150, 190, 255))     # VC: ミント→水色
PINK_BG = (255, 236, 244, 255)
MINT_BG = (232, 248, 246, 255)


def font(size):
    return ImageFont.truetype(FONT_PATH, size * S)


def lerp(c1, c2, t):
    return tuple(int(c1[k] + (c2[k] - c1[k]) * t) for k in range(3))


def gradient(w, h, colors, horizontal=True):
    """複数色のなめらかなグラデ"""
    n = w if horizontal else h
    line = Image.new("RGBA", (n, 1))
    px = line.load()
    seg = len(colors) - 1
    for i in range(n):
        t = i / max(n - 1, 1) * seg
        k = min(int(t), seg - 1)
        px[i, 0] = lerp(colors[k], colors[k + 1], t - k) + (255,)
    if horizontal:
        return line.resize((w, h))
    return line.resize((h, 1)).rotate(-90, expand=True).resize((w, h))


def rmask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    return m


def overlay(card, fn):
    ov = Image.new("RGBA", card.size, (0, 0, 0, 0))
    fn(ImageDraw.Draw(ov))
    card.alpha_composite(ov)


# ---------- かざり ----------
def heart_pts(cx, cy, s):
    pts = []
    for i in range(48):
        t = i / 48 * 2 * math.pi
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * s / 16, cy - y * s / 16))
    return pts


def star_pts(cx, cy, r, inner=0.45, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        rr = r if i % 2 == 0 else r * inner
        a = math.radians(rot + i * 180 / n)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def sparkle_pts(cx, cy, r):
    return star_pts(cx, cy, r, inner=0.22, n=4, rot=-90)


def bubble_icon(d, x, y, s, col):
    d.rounded_rectangle((x, y, x + s, y + s * 0.75), s * 0.28, fill=col)
    d.polygon([(x + s * 0.22, y + s * 0.65), (x + s * 0.18, y + s * 0.95), (x + s * 0.5, y + s * 0.7)], fill=col)
    for i in range(3):
        cx = x + s * (0.28 + i * 0.22)
        d.ellipse((cx - s * 0.06, y + s * 0.31, cx + s * 0.06, y + s * 0.43), fill=(255, 255, 255))


def headphone_icon(d, x, y, s, col):
    w = int(s * 0.13)
    d.arc((x + s * 0.08, y, x + s * 0.92, y + s * 0.84), 180, 360, fill=col, width=w)
    d.line((x + s * 0.08 + w / 2, y + s * 0.42, x + s * 0.08 + w / 2, y + s * 0.6), fill=col, width=w)
    d.line((x + s * 0.92 - w / 2, y + s * 0.42, x + s * 0.92 - w / 2, y + s * 0.6), fill=col, width=w)
    d.rounded_rectangle((x, y + s * 0.5, x + s * 0.3, y + s * 0.95), s * 0.12, fill=col)
    d.rounded_rectangle((x + s * 0.7, y + s * 0.5, x + s, y + s * 0.95), s * 0.12, fill=col)



# ---------- テーマごとのモチーフ ----------
def _rot(pts, cx, cy, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]


def motif(d, kind, cx, cy, s, col, rot=0):
    """s = だいたいの半径"""
    lw = max(int(s * 0.22), 2)
    if kind == "heart":
        d.polygon(heart_pts(cx, cy, s), fill=col)
    elif kind == "diamond":          # シンプル：ひし形
        d.polygon(_rot([(cx, cy - s), (cx + s * 0.62, cy), (cx, cy + s), (cx - s * 0.62, cy)], cx, cy, rot), fill=col)
    elif kind == "bow":              # かわいい：リボン
        L = [(cx, cy), (cx - s, cy - s * 0.6), (cx - s, cy + s * 0.6)]
        R = [(cx, cy), (cx + s, cy - s * 0.6), (cx + s, cy + s * 0.6)]
        d.polygon(_rot(L, cx, cy, rot), fill=col)
        d.polygon(_rot(R, cx, cy, rot), fill=col)
        d.ellipse((cx - s * 0.28, cy - s * 0.28, cx + s * 0.28, cy + s * 0.28), fill=col)
    elif kind == "snow":             # クール：雪の結晶
        for k in range(3):
            a = math.radians(rot + k * 60)
            dx, dy = math.cos(a) * s, math.sin(a) * s
            d.line((cx - dx, cy - dy, cx + dx, cy + dy), fill=col, width=lw)
        d.ellipse((cx - lw, cy - lw, cx + lw, cy + lw), fill=col)
    elif kind == "tri":              # ネオン：三角
        pts = [(cx + s * math.cos(math.radians(rot - 90 + k * 120)), cy + s * math.sin(math.radians(rot - 90 + k * 120))) for k in range(3)]
        d.polygon(pts, outline=col, width=lw)
    elif kind == "moon":             # ダーク：三日月
        outer = [(cx + s * math.cos(math.radians(t)), cy + s * math.sin(math.radians(t))) for t in range(40, 321, 10)]
        ox = s * 0.45
        inner = [(cx + ox + s * 0.8 * math.cos(math.radians(t)), cy + s * 0.8 * math.sin(math.radians(t))) for t in range(300, 59, -10)]
        d.polygon(_rot(outer + inner, cx, cy, rot), fill=col)
    elif kind == "sakura":           # 和風：さくら
        for k in range(5):
            a = math.radians(rot - 90 + k * 72)
            px, py = cx + math.cos(a) * s * 0.52, cy + math.sin(a) * s * 0.52
            d.ellipse((px - s * 0.45, py - s * 0.45, px + s * 0.45, py + s * 0.45), fill=col)
        d.ellipse((cx - s * 0.2, cy - s * 0.2, cx + s * 0.2, cy + s * 0.2), fill=lerp(col, (255, 255, 255), 0.6))
    elif kind == "leaf":             # 自然：葉っぱ
        pts = []
        for t in range(0, 181, 15):
            pts.append((cx - s + 2 * s * t / 180, cy - math.sin(math.radians(t)) * s * 0.5))
        for t in range(180, -1, -15):
            pts.append((cx - s + 2 * s * t / 180, cy + math.sin(math.radians(t)) * s * 0.5))
        d.polygon(_rot(pts, cx, cy, rot - 35), fill=col)
        d.line(_rot([(cx - s * 0.8, cy), (cx + s * 0.8, cy)], cx, cy, rot - 35), fill=lerp(col, (255, 255, 255), 0.5), width=max(lw // 2, 1))
    elif kind == "lemon":            # レモン：輪切り
        d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=col)
        r2 = s * 0.78
        d.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), fill=lerp(col, (255, 255, 255), 0.55))
        for k in range(6):
            a = math.radians(rot + k * 60)
            d.line((cx, cy, cx + math.cos(a) * r2, cy + math.sin(a) * r2), fill=col, width=max(lw // 2, 1))
    elif kind == "sun":              # サンセット：おひさま
        for k in range(8):
            a = math.radians(rot + k * 45)
            d.line((cx + math.cos(a) * s * 0.62, cy + math.sin(a) * s * 0.62,
                    cx + math.cos(a) * s, cy + math.sin(a) * s), fill=col, width=lw)
        r2 = s * 0.48
        d.ellipse((cx - r2, cy - r2, cx + r2, cy + r2), fill=col)
    elif kind == "crown":            # ブラックゴールド：王冠
        pts = [(cx - s, cy + s * 0.55), (cx - s, cy - s * 0.35), (cx - s * 0.5, cy + s * 0.05), (cx, cy - s * 0.7),
               (cx + s * 0.5, cy + s * 0.05), (cx + s, cy - s * 0.35), (cx + s, cy + s * 0.55)]
        d.polygon(_rot(pts, cx, cy, rot), fill=col)
    elif kind == "anchor":           # ネイビー：いかり
        d.ellipse((cx - s * 0.22, cy - s, cx + s * 0.22, cy - s * 0.56), outline=col, width=lw)
        d.line((cx, cy - s * 0.56, cx, cy + s * 0.9), fill=col, width=lw)
        d.line((cx - s * 0.45, cy - s * 0.3, cx + s * 0.45, cy - s * 0.3), fill=col, width=lw)
        d.arc((cx - s * 0.8, cy - s * 0.2, cx + s * 0.8, cy + s * 0.95), 20, 160, fill=col, width=lw)



# ---------- テーマごとのかざりの置き方 ----------
def _ov(card, fn, blur=0):
    ov = Image.new("RGBA", card.size, (0, 0, 0, 0))
    fn(ImageDraw.Draw(ov))
    if blur:
        ov = ov.filter(ImageFilter.GaussianBlur(blur))
    card.alpha_composite(ov)


def decorate(card, theme, P, rnd, w, h, m):
    t0, v0, t1, v1 = P["text"][0], P["vc"][0], P["text"][1], P["vc"][1]
    A = lambda c, a: tuple(c[:3]) + (a,)

    if theme == "yumekawa":          # ハートがふわふわ散らばる
        def fn(d):
            for _ in range(7):
                motif(d, "heart", rnd.randint(660, 940) * S, rnd.randint(46, 160) * S,
                      rnd.randint(9, 15) * S, rnd.choice([t0, v0, t1, v1]))
        _ov(card, fn)

    elif theme == "simple":          # 細い線とひし形を一列に、上品に
        def fn(d):
            y = 70 * S
            d.line((690 * S, y, 950 * S, y), fill=A(t0, 140), width=1 * S)
            for i, x in enumerate(range(700, 950, 40)):
                motif(d, "diamond", x * S, y, (7 if i % 2 else 4) * S, A(t0, 220))
            d.line((760 * S, y + 22 * S, 950 * S, y + 22 * S), fill=A(v0, 90), width=1 * S)
        _ov(card, fn)

    elif theme == "cute":            # カードのかどに大きなリボン
        def fn(d):
            cx, cy = w - m - 70 * S, m + 52 * S
            d.line((cx, cy, cx - 34 * S, cy + 78 * S), fill=A(t0, 230), width=9 * S)
            d.line((cx, cy, cx + 30 * S, cy + 74 * S), fill=A(t0, 230), width=9 * S)
            motif(d, "bow", cx, cy, 48 * S, A(t0, 245), rot=-8)
            d.ellipse((cx - 12 * S, cy - 12 * S, cx + 12 * S, cy + 12 * S), fill=A(t1, 255))
            for x, y, r in ((780, 70, 9), (830, 140, 7), (720, 120, 6)):
                motif(d, "bow", x * S, y * S, r * S, A(v0, 170), rot=rnd.randint(-20, 20))
        _ov(card, fn)

    elif theme == "cool":            # カード全体に雪がちらちら
        def fn(d):
            for _ in range(40):
                x, y = rnd.randint(30, 970) * S, rnd.randint(25, 380) * S
                if x < 660 * S and y < 215 * S:   # 名前のところは避ける
                    continue
                motif(d, "snow", x, y, rnd.randint(4, 9) * S, A(rnd.choice([t0, v0]), rnd.randint(60, 140)), rot=rnd.randint(0, 60))
            for x, y, r in ((880, 90, 26), (800, 150, 14)):
                motif(d, "snow", x * S, y * S, r * S, A(t0, 200), rot=15)
        _ov(card, fn)

    elif theme == "neon":            # 光る三角が重なる
        def shapes(d, a):
            motif(d, "tri", 860 * S, 110 * S, 62 * S, A(t0, a), rot=12)
            motif(d, "tri", 905 * S, 140 * S, 36 * S, A(v0, a), rot=-20)
            motif(d, "tri", 770 * S, 70 * S, 20 * S, A(v0, a), rot=30)
        _ov(card, lambda d: shapes(d, 255), blur=6 * S)
        _ov(card, lambda d: shapes(d, 255))

    elif theme == "dark":            # 大きな月がぼんやり光る
        _ov(card, lambda d: d.ellipse((790 * S, 40 * S, 930 * S, 180 * S), fill=A(t0, 90)), blur=22 * S)
        def fn(d):
            motif(d, "moon", 860 * S, 110 * S, 56 * S, A(t1, 235), rot=-20)
            for _ in range(14):
                x, y, r = rnd.randint(660, 960) * S, rnd.randint(40, 190) * S, rnd.choice([1, 2]) * S
                d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rnd.randint(80, 200)))
        _ov(card, fn)

    elif theme == "japanese":        # 花びらがななめに舞う
        def fn(d):
            for i in range(16):
                t = i / 15
                x = (980 - 520 * t + rnd.randint(-40, 40)) * S
                y = (30 + 330 * t + rnd.randint(-30, 30)) * S
                if x < 660 * S and y < 215 * S:
                    continue
                motif(d, "sakura", x, y, rnd.randint(6, 12) * S, A(rnd.choice([t0, (235, 150, 165)]), rnd.randint(110, 220)),
                      rot=rnd.randint(0, 72))
        _ov(card, fn)

    elif theme == "nature":          # かどからツタと葉っぱ
        def fn(d):
            pts = [(w - m, m + 10 * S)]
            for k in range(1, 13):
                pts.append((w - m - k * 26 * S, m + 10 * S + math.sin(k * 0.8) * 16 * S + k * 6 * S))
            d.line(pts, fill=A(t0, 170), width=3 * S, joint="curve")
            for k, (x, y) in enumerate(pts[1:]):
                motif(d, "leaf", x, y + (12 if k % 2 else -12) * S, (14 if k % 3 == 0 else 10) * S,
                      A(t0 if k % 2 else v0, 220), rot=(40 if k % 2 else -40))
        _ov(card, fn)

    elif theme == "lemon":           # 大きな輪切りがはみ出す
        def fn(d):
            motif(d, "lemon", (w - m - 30 * S), (m + 40 * S), 80 * S, A(t0, 150), rot=10)
            motif(d, "lemon", 820 * S, 160 * S, 26 * S, A(v0, 170), rot=30)
        _ov(card, fn)

    elif theme == "sunset":          # 右はしに沈む夕日
        _ov(card, lambda d: d.ellipse((800 * S, 30 * S, 1040 * S, 270 * S), fill=A(t1, 120)), blur=26 * S)
        def fn(d):
            cx, cy, r = 930 * S, 150 * S, 70 * S
            for k in range(12):
                a = math.radians(180 + k * 15)
                d.line((cx + math.cos(a) * (r + 14 * S), cy + math.sin(a) * (r + 14 * S),
                        cx + math.cos(a) * (r + 40 * S), cy + math.sin(a) * (r + 40 * S)), fill=A(t0, 160), width=4 * S)
            d.pieslice((cx - r, cy - r, cx + r, cy + r), 180, 360, fill=A(t0, 190))
            for k in range(3):
                yy = cy + (8 + k * 12) * S
                d.line((cx - r - (30 - k * 8) * S, yy, cx + r, yy), fill=A(v0, 140 - k * 30), width=4 * S)
        _ov(card, fn)

    elif theme == "blackgold":       # 金の細いふちどり＋王冠ひとつ
        def fn(d):
            i1, i2 = m + 10 * S, m + 16 * S
            d.rounded_rectangle((i1, i1, w - i1, h - i1), 26 * S, outline=A(t0, 200), width=2 * S)
            d.rounded_rectangle((i2, i2, w - i2, h - i2), 22 * S, outline=A(t0, 80), width=1 * S)
            motif(d, "crown", 880 * S, 100 * S, 34 * S, A(t0, 240))
            d.line((800 * S, 140 * S, 960 * S, 140 * S), fill=A(t0, 150), width=2 * S)
            motif(d, "diamond", 880 * S, 140 * S, 6 * S, A(t1, 255))
        _ov(card, fn)

    elif theme == "navy":            # 波線といかり
        def fn(d):
            for k in range(4):
                y0 = (60 + k * 30) * S
                pts = [(x * S, y0 + math.sin(x / 18 + k) * 6 * S) for x in range(680, 965, 4)]
                d.line(pts, fill=A(v0 if k % 2 else t0, 70 + k * 25), width=3 * S)
            motif(d, "anchor", 890 * S, 112 * S, 30 * S, A(t0, 240))
        _ov(card, fn)

def fit_text(draw, text, size, max_w, min_size=28):
    while size > min_size:
        f = font(size)
        if draw.textlength(text, font=f) <= max_w:
            return text, f
        size -= 2
    f = font(size)
    while text and draw.textlength(text + "…", font=f) > max_w:
        text = text[:-1]
    return text + "…", f


# =====================================================================
# テーマ（全部ゆめかわと同じ 1000×400 のレイアウト）
# =====================================================================
CARD_ASSET_DIR = os.path.join(HERE, "assets", "cards")
DEFAULT_THEME = "yumekawa"


def _on(c):
    """色の上に乗せる文字色（明るい色なら濃い文字）"""
    return (34, 34, 42) if 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2] > 190 else (255, 255, 255)


def _lighter(c, t=0.45):
    return lerp(c, (255, 255, 255), t)


def _palette(text_col, vc_col, dark, bg_image=None, deco="sparkle", mix=0.3, grad=None):
    if dark:
        return dict(
            bg_image=bg_image, mix=mix, bg_grad=grad or [lerp((16, 14, 30), text_col, 0.22), lerp((16, 14, 30), vc_col, 0.22)], dark=True, deco=deco,
            card=(14, 12, 28, 205), ink=(250, 248, 255), ink_sub=(190, 186, 214),
            text=(text_col, _lighter(text_col, 0.3)), vc=(vc_col, _lighter(vc_col, 0.3)),
            text_bg=lerp((20, 18, 36), text_col, 0.18) + (225,),
            vc_bg=lerp((20, 18, 36), vc_col, 0.18) + (225,),
            shadow=(0, 0, 0, 110),
        )
    return dict(
        bg_image=bg_image, mix=mix, bg_grad=grad or [_lighter(text_col, 0.72), _lighter(vc_col, 0.72)],
        dark=False, deco=deco,
        card=(255, 255, 255, 215), ink=lerp(text_col, (40, 36, 52), 0.7), ink_sub=lerp(text_col, (150, 146, 160), 0.6),
        text=(text_col, _lighter(text_col, 0.35)), vc=(vc_col, _lighter(vc_col, 0.35)),
        text_bg=_lighter(text_col, 0.88) + (240,), vc_bg=_lighter(vc_col, 0.88) + (240,),
        shadow=lerp(text_col, (120, 100, 140), 0.5) + (70,),
    )


# key: (表示名, 絵文字, パレット)
THEMES = {
    "yumekawa": ("ゆめかわ", "🎀", dict(
        bg_image=None, mix=0, bg_grad=BG, dark=False, deco="cute", motif="heart",
        card=CARD, ink=INK, ink_sub=INK_SUB, text=PINK, vc=MINT,
        text_bg=PINK_BG, vc_bg=MINT_BG, shadow=(190, 120, 170, 70))),
    "simple":   ("シンプル", "🤍", dict(motif="diamond", **_palette((190, 155, 95),  (120, 140, 175), False, "simple", mix=0.55))),
    "cute":     ("かわいい", "💗", dict(motif="bow", **_palette((244, 104, 157), (170, 135, 230), False, "cute", "cute"))),
    "cool":     ("クール",   "💎", dict(motif="snow", **_palette((52, 132, 230),  (70, 185, 220),  False, "cool"))),
    "neon":     ("ネオン",   "🌌", dict(motif="tri", **_palette((255, 38, 176),  (40, 220, 255),  True,  "neon"))),
    "dark":     ("ダーク",   "🌑", dict(motif="moon", **_palette((190, 70, 180),  (215, 50, 80),   True,  "dark"))),
    "japanese": ("和風",     "🌸", dict(motif="sakura", **_palette((190, 52, 48),   (196, 150, 50),  False, "japanese"))),
    "nature":   ("自然",     "🌿", dict(motif="leaf", **_palette((56, 132, 74),   (95, 165, 175),  False, "nature"))),
    # --- 追加：かわいい系 ---
    "lemon":    ("レモン", "🍋", dict(motif="lemon", **_palette((236, 190, 40), (150, 205, 70), False, deco="cute",
                                       grad=[(255, 246, 200), (240, 252, 214)]))),
    "sunset":   ("サンセット", "🍊", dict(motif="sun", **_palette((250, 130, 60), (245, 95, 120), False, deco="cute",
                                       grad=[(255, 226, 200), (255, 214, 214)]))),
    # --- 追加：かっこいい系 ---
    "blackgold": ("ブラックゴールド", "🖤", dict(motif="crown", **_palette((222, 178, 80), (200, 140, 60), True,
                                       grad=[(26, 24, 22), (12, 11, 10)]))),
    "navy":     ("ネイビー", "⚓", dict(motif="anchor", **_palette((255, 140, 60), (90, 150, 255), True,
                                       grad=[(18, 30, 62), (10, 18, 40)]))),
}


def _cover(path, w, h):
    im = Image.open(path).convert("RGBA")
    sc = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * sc + 0.5), int(im.height * sc + 0.5)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


DEFAULTS = dict(pattern="dots", style="round", bar="candy", tip=None, avatar="plain")


def paw(d, cx, cy, s, col):
    d.ellipse((cx - s * 0.55, cy - s * 0.1, cx + s * 0.55, cy + s * 0.75), fill=col)
    for tx, ty in ((-0.62, -0.35), (-0.22, -0.72), (0.22, -0.72), (0.62, -0.35)):
        d.ellipse((cx + (tx - 0.2) * s, cy + (ty - 0.24) * s, cx + (tx + 0.2) * s, cy + (ty + 0.24) * s), fill=col)


def _tip(d, kind, x, y, col):
    if kind == "heart":
        d.polygon(heart_pts(x, y, 15 * S), fill=(255, 255, 255))
        d.polygon(heart_pts(x, y, 10 * S), fill=col)
    elif kind == "paw":
        d.ellipse((x - 15 * S, y - 15 * S, x + 15 * S, y + 15 * S), fill=(255, 255, 255))
        paw(d, x, y + 1 * S, 10 * S, col)
    elif kind == "star":
        d.polygon(star_pts(x, y, 15 * S, inner=0.5), fill=(255, 255, 255))
        d.polygon(star_pts(x, y, 9 * S, inner=0.5), fill=col)


def _background(P, w, h, rnd):
    card = gradient(w, h, P["bg_grad"])
    if P["bg_image"]:
        try:
            art = _cover(os.path.join(CARD_ASSET_DIR, f"{P['bg_image']}.jpg"), w, h)
            card = Image.blend(card, art, P["mix"])
        except Exception:
            pass
    pat = P["pattern"]
    if pat == "dots":
        dot = (255, 255, 255, 40 if P["dark"] else 70)

        def fn(d):
            for yy in range(0, h, 44 * S):
                for xx in range((yy // (44 * S)) % 2 * 22 * S, w, 44 * S):
                    d.ellipse((xx - 4 * S, yy - 4 * S, xx + 4 * S, yy + 4 * S), fill=dot)
        overlay(card, fn)
    elif pat == "gingham":
        band, step = 26 * S, 52 * S
        for col, horiz in ((P["text"][0], True), (P["text"][0], False)):
            def fn(d, horiz=horiz, col=col):
                for p in range(0, max(w, h), step):
                    if horiz:
                        d.rectangle((0, p, w, p + band), fill=col + (24,))
                    else:
                        d.rectangle((p, 0, p + band, h), fill=col + (24,))
            overlay(card, fn)
    elif pat == "paws":
        def fn(d):
            for yy in range(30 * S, h, 90 * S):
                for xx in range(((yy // (90 * S)) % 2) * 60 * S + 30 * S, w, 120 * S):
                    paw(d, xx, yy, 12 * S, P["text"][0] + (22,))
        overlay(card, fn)
    elif pat == "grid":
        c = P["text"][0]

        def fn(d):
            for xx in range(0, w, 40 * S):
                d.line((xx, 0, xx, h), fill=c + (18,), width=1 * S)
            for yy in range(0, h, 40 * S):
                d.line((0, yy, w, yy), fill=c + (18,), width=1 * S)
        overlay(card, fn)
    elif pat == "galaxy":
        neb = Image.new("RGBA", (w // 8, h // 8), (0, 0, 0, 0))
        nd = ImageDraw.Draw(neb)
        for col, (x0, y0, x1, y1) in ((P["text"][0], (40, 10, 120, 70)), (P["vc"][0], (80, 30, 125, 50)),
                                       ((230, 90, 170), (0, 25, 50, 50))):
            nd.ellipse((x0, y0, x1, y1), fill=col + (70,))
        card.alpha_composite(neb.filter(ImageFilter.GaussianBlur(9)).resize((w, h), Image.LANCZOS))

        def fn(d):
            for _ in range(90):
                x, y, r = rnd.randint(0, w), rnd.randint(0, h), rnd.choice([1, 1, 2]) * S // 2 + 1
                d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, rnd.randint(50, 170)))
        overlay(card, fn)
    return card


def section(card, x, y, w, h, kind, data, P):
    colors = P["text"] if kind == "text" else P["vc"]
    bg = P["text_bg"] if kind == "text" else P["vc_bg"]
    label = "テキスト" if kind == "text" else "ボイス"
    cur, need = data["cur"], data["need"]
    sharp = P["style"] == "sharp"
    r_sec = 6 * S if sharp else 26 * S

    overlay(card, lambda d: d.rounded_rectangle((x, y, x + w, y + h), r_sec, fill=bg,
                                                outline=(colors[0] + (150,)) if sharp else None,
                                                width=2 * S))
    d = ImageDraw.Draw(card)

    ic = 34 * S
    ix, iy = x + 24 * S, y + 18 * S
    if sharp:
        d.rectangle((ix - 6 * S, iy - 6 * S, ix + ic + 6 * S, iy + ic + 6 * S), fill=colors[0])
    else:
        d.ellipse((ix - 6 * S, iy - 6 * S, ix + ic + 6 * S, iy + ic + 6 * S), fill=colors[0])
    (bubble_icon if kind == "text" else headphone_icon)(d, ix + 7 * S, iy + 8 * S, ic - 14 * S, _on(colors[0]))
    d.text((ix + ic + 16 * S, iy - 2 * S), label, font=font(24), fill=P["ink"])

    lv_text = f"Lv.{data['level']}"
    f_lv = font(30)
    tw = d.textlength(lv_text, font=f_lv)
    bw, bh = int(tw + 36 * S), 50 * S
    bx, by = x + w - 20 * S - bw, y + 14 * S
    if sharp:
        d.rectangle((bx, by, bx + bw, by + bh), outline=colors[0], width=2 * S)
        d.text((bx + 18 * S, by + 3 * S), lv_text, font=f_lv, fill=colors[0])
    else:
        card.paste(gradient(bw, bh, list(colors)), (bx, by), rmask(bw, bh, bh // 2))
        d.text((bx + 18 * S, by + 3 * S), lv_text, font=f_lv, fill=_on(lerp(colors[0], colors[1], 0.5)))

    px, py, pw, ph = x + 24 * S, y + 84 * S, w - 48 * S, 22 * S
    ratio = cur / need if need else 0
    if P["bar"] == "segment":
        n, gap = 20, 3 * S
        segw = (pw - gap * (n - 1)) / n
        on_n = int(round(n * ratio))
        for k in range(n):
            x0 = px + k * (segw + gap)
            col = lerp(colors[0], colors[1], k / (n - 1)) if k < on_n else lerp(bg[:3], colors[0], 0.18)
            d.rectangle((x0, py, x0 + segw, py + ph), fill=col)
    else:
        rim = (255, 255, 255) if not P["dark"] else lerp(bg[:3], (255, 255, 255), 0.25)
        d.rounded_rectangle((px - 4 * S, py - 4 * S, px + pw + 4 * S, py + ph + 4 * S), (ph + 8 * S) // 2, fill=rim)
        d.rounded_rectangle((px, py, px + pw, py + ph), ph // 2, fill=lerp(bg[:3], colors[0], 0.22))
        fw = max(int(pw * ratio), ph) if cur > 0 and need else 0
        if fw:
            g = gradient(fw, ph, list(colors))
            stripes = Image.new("RGBA", (fw, ph), (0, 0, 0, 0))
            sd = ImageDraw.Draw(stripes)
            for sx in range(-ph, fw + ph, 16 * S):
                sd.polygon([(sx, ph), (sx + 7 * S, ph), (sx + 7 * S + ph, 0), (sx + ph, 0)], fill=(255, 255, 255, 60))
            g.alpha_composite(stripes)
            overlay(g, lambda dd: dd.rounded_rectangle((ph // 3, 3 * S, fw - ph // 3, 8 * S), 3 * S, fill=(255, 255, 255, 110)))
            card.paste(g, (px, py), rmask(fw, ph, ph // 2))
            tx, ty = px + fw - ph // 2, py + ph // 2
            d.ellipse((tx - 15 * S, ty - 15 * S, tx + 15 * S, ty + 15 * S), fill=(255, 255, 255))
            motif(d, P.get("motif", "diamond"), tx, ty, 10 * S, colors[0])

    f_small = font(18)
    d.text((px, py + ph + 14 * S), data["detail"], font=f_small, fill=P["ink_sub"])
    xp = f"{cur:,} / {need:,} XP"
    d.text((px + pw - d.textlength(xp, font=f_small), py + ph + 14 * S), xp, font=f_small, fill=P["ink"])


def render_card(avatar_bytes, display_name, username, text, vc, theme=DEFAULT_THEME, guild_name=""):
    if theme not in THEMES:
        theme = DEFAULT_THEME
    P = {**DEFAULTS, **THEMES[theme][2]}
    w, h = W * S, H * S
    rnd = random.Random(username)
    sharp = P["style"] == "sharp"

    card = _background(P, w, h, rnd)

    # 内側のカード
    m = 18 * S
    r_card = 8 * S if sharp else 34 * S
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((m, m + (0 if sharp else 8 * S), w - m, h - m + (0 if sharp else 8 * S)),
                                             r_card, fill=P["shadow"])
    card.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(12 * S)))
    overlay(card, lambda d: d.rounded_rectangle((m, m, w - m, h - m), r_card, fill=P["card"]))
    d = ImageDraw.Draw(card)

    if sharp:   # 四すみのカギかっこ
        c, L, t = P["text"][0], 34 * S, 3 * S
        for (cx, cy, sx, sy) in ((m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)):
            d.line((cx, cy, cx + sx * L, cy), fill=c, width=t)
            d.line((cx, cy, cx, cy + sy * L), fill=c, width=t)
        tag = "// LEVEL STATUS"
        f_tag = font(16)
        d.text((w - m - 24 * S - d.textlength(tag, font=f_tag), 40 * S), tag, font=f_tag, fill=P["ink_sub"])

    # かざり（テーマごとに置き方を変える）
    decorate(card, theme, P, rnd, w, h, m)
    d = ImageDraw.Draw(card)

    # アイコン
    ring_cols = [P["text"][0], lerp(P["text"][0], P["vc"][0], 0.5), P["vc"][0]]
    ax, ay, ad = 52 * S, 50 * S, 140 * S
    ring = 10 * S
    acx, acy = ax + ad // 2, ay + ad // 2
    if P["avatar"] == "cat":   # ねこみみ
        R = ad / 2 + ring

        def pt(deg, rr):
            return (acx + rr * math.cos(math.radians(deg)), acy + rr * math.sin(math.radians(deg)))
        for mid in (-128, -52):
            d.polygon([pt(mid - 24, R - 6 * S), pt(mid, R + 52 * S), pt(mid + 24, R - 6 * S)], fill=P["text"][0])
            d.polygon([pt(mid - 13, R + 2 * S), pt(mid, R + 34 * S), pt(mid + 13, R + 2 * S)], fill=P["vc"][1])
    if P["avatar"] == "orbit":   # 惑星の輪（うしろ側）
        orb = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(orb).ellipse((acx - 104 * S, acy - 32 * S, acx + 104 * S, acy + 32 * S),
                                    outline=P["vc"][1] + (200,), width=4 * S)
        card.alpha_composite(orb.rotate(-18, center=(acx, acy), resample=Image.BICUBIC))
    if sharp:
        d.rectangle((ax - ring, ay - ring, ax + ad + ring, ay + ad + ring), fill=P["text"][0])
        d.rectangle((ax - 3 * S, ay - 3 * S, ax + ad + 3 * S, ay + ad + 3 * S), fill=(0, 0, 0))
    else:
        rg = gradient(ad + ring * 2, ad + ring * 2, ring_cols)
        cm = Image.new("L", rg.size, 0)
        ImageDraw.Draw(cm).ellipse((0, 0, rg.size[0] - 1, rg.size[1] - 1), fill=255)
        card.paste(rg, (ax - ring, ay - ring), cm)
        d.ellipse((ax - 4 * S, ay - 4 * S, ax + ad + 4 * S, ay + ad + 4 * S), fill=(255, 255, 255))
    try:
        av = Image.open(io.BytesIO(avatar_bytes)).convert("RGBA").resize((ad, ad), Image.LANCZOS)
    except Exception:
        av = gradient(ad, ad, [P["text"][1], P["vc"][1]])
    am = Image.new("L", (ad, ad), 0)
    if sharp:
        am.paste(255, (0, 0, ad, ad))
    else:
        ImageDraw.Draw(am).ellipse((0, 0, ad - 1, ad - 1), fill=255)
    card.paste(av, (ax, ay), am)
    if P["avatar"] == "orbit":   # 輪の手前側と小さな衛星
        front = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        fd = ImageDraw.Draw(front)
        fd.arc((acx - 104 * S, acy - 32 * S, acx + 104 * S, acy + 32 * S), 0, 180, fill=P["vc"][1] + (230,), width=4 * S)
        fd.ellipse((acx - 112 * S, acy - 9 * S, acx - 94 * S, acy + 9 * S), fill=P["text"][1])
        card.alpha_composite(front.rotate(-18, center=(acx, acy), resample=Image.BICUBIC))
    d = ImageDraw.Draw(card)
    hx, hy = ax + ad - 6 * S, ay + ad - 8 * S
    if not sharp and P["avatar"] != "orbit":
        d.ellipse((hx - 22 * S, hy - 22 * S, hx + 22 * S, hy + 22 * S), fill=(255, 255, 255))
        motif(d, P.get("motif", "diamond"), hx, hy + 1 * S, 14 * S, P["text"][0])

    # 名前
    nx = ax + ad + 40 * S
    max_w = 600 * S - nx + 52 * S
    name, f_name = fit_text(d, display_name, 42, max_w)
    d.text((nx, 56 * S), name, font=f_name, fill=P["ink"])
    sub_line = f"@{username}" + (f"  ・  {guild_name}" if guild_name else "")
    user_text, f_user = fit_text(d, sub_line, 20, max_w, min_size=16)
    d.text((nx, 118 * S), user_text, font=f_user, fill=P["ink_sub"])

    # トータル
    total = f"トータル Lv.{text['level'] + vc['level']}"
    f_tot = font(19)
    tw = d.textlength(total, font=f_tot)
    pw, ph = int(tw + 58 * S), 38 * S
    if sharp:
        d.rectangle((nx, 154 * S, nx + pw, 154 * S + ph), fill=P["text"][0])
        on = _on(P["text"][0])
        d.text((nx + 16 * S, 157 * S), "▶", font=f_tot, fill=on)
    else:
        card.paste(gradient(pw, ph, ring_cols), (nx, 154 * S), rmask(pw, ph, ph // 2))
        on = _on(ring_cols[1])
        motif(d, P.get("motif", "diamond"), nx + 22 * S, 154 * S + ph // 2, 9 * S, on)
    d.text((nx + 40 * S, 157 * S), total, font=f_tot, fill=on)

    # テキスト / VC
    sy, sh, gap, sx = 216 * S, 152 * S, 18 * S, 40 * S
    sw = (w - sx * 2 - gap) // 2
    section(card, sx, sy, sw, sh, "text", text, P)
    section(card, sx + sw + gap, sy, sw, sh, "vc", vc, P)

    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(card, (0, 0), rmask(w, h, (12 if sharp else 40) * S))
    out = out.resize((W, H), Image.LANCZOS)
    buf = io.BytesIO()
    out.save(buf, "PNG")
    buf.seek(0)
    return buf
