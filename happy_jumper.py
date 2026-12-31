"""بازی پرش شاد  |  pip install pygame arabic-reshaper python-bidi"""
import time
import pygame as pg, json, math, random, os, shutil, uuid, zipfile, array
import mobile
if mobile.TOUCH:
    from mobile import tk, filedialog, simpledialog, messagebox
else:
    import tkinter as tk
    from tkinter import filedialog, simpledialog, messagebox
import arabic_reshaper
from bidi.algorithm import get_display

W, H, C, ROWS, TOP, VIEW = 1100, 670, 40, 14, 90, 880
BASE = os.path.dirname(os.path.abspath(__file__))
LV, AS = os.path.join(BASE, "levels"), os.path.join(BASE, "assets")
os.makedirs(LV, exist_ok=True); os.makedirs(AS, exist_ok=True)

pg.mixer.pre_init(22050, -16, 1, 512, allowedchanges=0)
pg.init()
ICON = os.path.join(BASE, "icon.png")
if os.path.exists(ICON): pg.display.set_icon(pg.image.load(ICON))
screen = pg.display.set_mode((W, H), pg.SCALED | pg.RESIZABLE)
pg.display.set_caption("Happy Jumper")
clock = pg.time.Clock()
root = tk.Tk(); root.withdraw(); root.attributes("-topmost", True)
HEROES = [(70, 170, 240), (80, 200, 120), (245, 110, 160), (165, 120, 230), (255, 160, 60), (80, 90, 130)]
FOES = ("enemy", "frog", "bat", "ghost", "golem")

WHITE, INK = (255, 255, 255), (60, 60, 90)
ORANGE, GREEN, BLUE, PINK, YELLOW = (255, 160, 60), (80, 200, 120), (70, 170, 240), (245, 110, 160), (255, 210, 50)
FONTS = {}

def text(s, pos, size=20, color=INK, center=True):
    f = FONTS.get(size)
    if f is None:
        ttf = os.path.join(BASE, "font.ttf")  # روی گوشی برای فارسی لازم است
        f = FONTS[size] = pg.font.Font(ttf, size) if os.path.exists(ttf) else pg.font.SysFont("tahoma,segoeui,dejavusans", size)
    img = f.render(get_display(arabic_reshaper.reshape(T(str(s)))), True, color)
    screen.blit(img, img.get_rect(center=pos) if center else pos)

mobile.ui["text"] = text

# ---------- صداها ----------
def tone(notes, dur=.15):
    buf = array.array("h")
    for n in notes:
        total = int(22050 * dur)
        for i in range(total):
            v = math.sin(2 * math.pi * n * i / 22050) if n else 0
            buf.append(int(7000 * v * (1 - i / total)))
    return pg.mixer.Sound(buffer=buf.tobytes())

SOUNDS = {
    "پرندگان": tone([1568, 2093, 0, 1760, 2349, 0, 0], .09),
    "باران": pg.mixer.Sound(buffer=array.array("h", (random.randint(-1200, 1200) for _ in range(44100))).tobytes()),
    "شادی": tone([523, 659, 784, 1047, 784, 659], .18),
    "لالایی": tone([392, 330, 392, 440, 392, 330], .35),
    "هیجان": tone([220, 0, 220, 330, 220, 0, 440, 330], .11),
}
FX = {"jump": tone([400, 600], .06), "coin": tone([988, 1319], .07), "die": tone([300, 200, 120], .1), "win": tone([523, 659, 784, 1047], .12)}
MUSIC = tone([523, 0, 659, 784, 0, 659, 587, 0, 698, 880, 784, 0], .22)
music_ch, zone_ch = pg.mixer.Channel(0), pg.mixer.Channel(1)
pg.mixer.set_reserved(2)
cfg = {"music": 0.4, "fx": 0.7, "hero": 0, "lang": "fa", "wallet": 0, "unlocked": 1, "extra": 0, "owned": [], "hat": ""}
SAVE = os.path.join(BASE, "save.json")
try:
    with open(SAVE, encoding="utf-8") as fh: cfg.update(json.load(fh))
except (OSError, ValueError): pass
def keep():
    with open(SAVE, "w", encoding="utf-8") as fh: json.dump(cfg, fh)
HATS = {"تاج": 200, "کلاه": 150, "گل سر": 100}
EN = dict(p.split("=") for p in ("بازی=Play;ساخت مرحله=Create level;تنظیمات=Settings;فروشگاه=Shop;پرش شاد=Happy Jumper;"
 "صدای موسیقی=Music;صدای افکت‌ها و مرحله=Effects;بازگشت=Back;انتخاب مرحله=Select level;صفحه قبل=Previous;صفحه بعد=Next page;"
 "نصب مرحله=Install;ویرایش=Edit;اشتراک=Share;حذف=Delete;آفرین! بردی=You win!;دوباره=Again;بعدی=Next;خروج=Exit;"
 "تنظیمات پس‌زمینه=Background;عکس از فایل خودم=My own picture;صدا را انتخاب کنید و سپس محدوده را روی زمین بکشید=Pick a sound, then drag a range;"
 "صدا از فایل=Sound file;انتخاب محدوده=Pick range;بستن=Close;از اول=Restart;پرش=Jump;منو=Menu;نام=Name;ذخیره=Save;امتحان=Test;"
 "پس‌زمینه=Background;صدا=Sound;پاک‌کن=Eraser;دست=Hand;طول −=Length −;طول +=Length +;آسمان −=Sky −;آسمان +=Sky +;"
 "زیرزمین −=Depth −;زیرزمین +=Depth +;طول=Length;ستون=Column;طبقه=Floor;محدوده صدا: روی زمین بکشید=Sound range: drag;"
 "علف=Grass;خاک=Dirt;آجر=Brick;ابر=Cloud;تیغ=Spike;گدازه=Lava;هیولا=Monster;سکه=Coin;فنر=Spring;درخت=Tree;گل=Flower;"
 "شروع=Start;پایان=Finish;ذخیره‌گاه=Checkpoint;قورباغه=Frog;خفاش=Bat;روح=Ghost;غول سنگی=Golem;چمن کوتاه=Short grass;"
 "زمین=Ground;خطرها=Hazards;هیولاها=Monsters;جایزه=Items;تزئینات=Decor;سفید=White;آسمان=Sky;غروب=Sunset;تپه‌ها=Hills;آبنباتی=Candy;"
 "پرندگان=Birds;باران=Rain;شادی=Joy;لالایی=Lullaby;هیجان=Action;تاج=Crown;کلاه=Cap;گل سر=Flower pin;"
 "مردی!=You died!;جون‌هات تمام شد=Game over;ادامه: ۵۰ سکه، ۲ جون=Continue: 50 coins, 2 lives;جان اضافه=Extra life;کامل شد=Maxed;"
 "پوشیدن=Wear;درآوردن=Take off;یک نفره=1 player;دو نفره=2 players;بازیکن=Player;برد=wins;مرحله من=My level;نام مرحله:=Level name:;"
 "این مرحله حذف شود؟=Delete this level?;می‌خواهی از ساخت مرحله خارج شوی؟=Leave the editor?;قبل از خروج ذخیره شود؟=Save before leaving?;"
 "تأیید دوم=Confirm;مرحله ذخیره و به بازی اضافه شد=Level saved;فایل ساخته شد؛ آن را برای دوستت بفرست=File created, send it to a friend;"
 "مرحله نصب شد=Level installed;این فایل مرحله معتبر نیست=Invalid level file;خطا=Error").split(";"))
EN.update(p.split("=") for p in ("بلاک‌ساز +=Block maker +;بلاک‌های من=My blocks;بلاک من=My block;جدید=New;ذخیره کپی=Save copy;"
 "بلاک ذخیره شد=Block saved;خطرناک=Hazard;تزئینی=Decor;صبر=Wait;چپ=Left;راست=Right;بالا=Up;پایین=Down;تعقیب=Chase;"
 "تعقیب اگر نزدیک‌تر از=Chase if closer than;پرتاب=Throw;انفجار=Explode;عرض=Width;ارتفاع=Height;جان=Lives").split(";"))
def T(t): return EN.get(t, t) if cfg["lang"] == "en" else t

def heart(x, y, on):
    c = (235, 50, 70) if on else (190, 190, 200)
    for dx in (-7, 7): pg.draw.circle(screen, c, (x + dx, y), 8)
    pg.draw.polygon(screen, c, [(x - 15, y + 2), (x + 15, y + 2), (x, y + 18)])

def fx(name):
    FX[name].set_volume(cfg["fx"]); FX[name].play()

def get_sound(name):
    if name not in SOUNDS:
        try: SOUNDS[name] = pg.mixer.Sound(os.path.join(AS, name))
        except (pg.error, FileNotFoundError): SOUNDS[name] = tone([0])
    return SOUNDS[name]

# ---------- آیتم‌ها: نام، عرض، ارتفاع، نوع ----------
ITEMS = {
    "grass": ("علف", 3, 2, "solid"), "dirt": ("خاک", 1, 1, "solid"), "brick": ("آجر", 1, 1, "solid"),
    "cloud": ("ابر", 3, 1, "solid"), "spike": ("تیغ", 1, 1, "hurt"), "lava": ("گدازه", 2, 1, "hurt"),
    "enemy": ("هیولا", 1, 1, "enemy"), "coin": ("سکه", 1, 1, "coin"), "spring": ("فنر", 1, 1, "spring"),
    "tree": ("درخت", 2, 3, "deco"), "flower": ("گل", 1, 1, "deco"),
    "start": ("شروع", 1, 1, "start"), "flag": ("پایان", 1, 2, "goal"), "check": ("ذخیره‌گاه", 1, 2, "check"),
    "frog": ("قورباغه", 1, 1, "enemy"), "bat": ("خفاش", 1, 1, "enemy"), "ghost": ("روح", 1, 1, "enemy"),
    "button": ("دکمه", 1, 1, "deco"), "plate": ("صفحه فشاری", 1, 1, "deco"), "door": ("در", 1, 1, "deco"),
    "golem": ("غول سنگی", 1, 1, "enemy"), "tuft": ("چمن کوتاه", 1, 1, "deco"),
}
TREE = {"زمین": ["grass", "dirt", "brick", "cloud"], "خطرها": ["spike", "lava"], "هیولاها": list(FOES),
        "جایزه": ["coin", "spring", "start", "flag", "check"], "تزئینات": ["tree", "flower", "tuft"], "آنلاین": ["button", "plate", "door"]}

def hero(r, face=1, color=None):
    r = pg.Rect(r); x, y, w, h = r
    band = (235, 65, 75)
    back = r.left if face > 0 else r.right
    for dy in (.18, .42):
        pg.draw.line(screen, band, (back, y + h * .25), (back - face * w * .35, y + h * dy), 4)
    pg.draw.rect(screen, color or HEROES[cfg["hero"]], r, border_radius=7)
    pg.draw.rect(screen, (255, 220, 185), (x + 3, y + h * .34, w - 6, h * .28), border_radius=4)
    pg.draw.rect(screen, band, (x, y + h * .14, w, h * .18))
    for a in (.38, .68):
        pg.draw.circle(screen, INK, (x + w * (a if face > 0 else 1 - a), y + h * .47), max(2, w * .07))
    if cfg["hat"] == "تاج":
        pg.draw.polygon(screen, YELLOW, [(x + 3, y + 2), (x + 3, y - 12), (x + w * .3, y - 4), (x + w * .5, y - 15), (x + w * .7, y - 4), (x + w - 3, y - 12), (x + w - 3, y + 2)])
    elif cfg["hat"] == "کلاه":
        pg.draw.rect(screen, (60, 180, 110), (x + 3, y - 8, w - 6, 11), border_radius=5)
        pg.draw.rect(screen, (60, 180, 110), (x + w * .5 if face > 0 else x - w * .2, y - 1, w * .7, 4))
    elif cfg["hat"] == "گل سر":
        for dx, dy in ((-4, 0), (4, 0), (0, -4), (0, 4)): pg.draw.circle(screen, PINK, (x + 7 + dx, y + 1 + dy), 4)

KIND = {"monster": "enemy", "solid": "solid", "hurt": "hurt", "deco": "deco"}
KNAME = {"monster": "هیولا", "solid": "زمین", "hurt": "خطرناک", "deco": "تزئینی"}
CMD = {"wait": "صبر", "left": "چپ", "right": "راست", "up": "بالا", "down": "پایین", "chase": "تعقیب اگر نزدیک‌تر از", "throw": "پرتاب", "boom": "انفجار"}
DIR = {"left": (-2, 0), "right": (2, 0), "up": (0, -2), "down": (0, 2)}
PAL = [(235, 60, 80), (255, 150, 50), (255, 215, 50), (80, 200, 100), (70, 170, 240), (165, 110, 230), (245, 120, 180), (170, 110, 70), (255, 255, 255), (60, 60, 90)]
DEFS, LIBFILE = {}, os.path.join(BASE, "blocks.json")
SPRITES = {}  # تصویر آماده‌ی هر آیتم، تا هر فریم از اول کشیده نشود

def clean(d):
    num = lambda v, a, b: max(a, min(b, v))
    return {"name": str(d["name"])[:20], "w": num(int(d["w"]), 1, 4), "h": num(int(d["h"]), 1, 4), "hp": num(int(d["hp"]), 1, 9),
            "kind": d["kind"] if d["kind"] in KIND else "monster", "pixels": [num(int(c), -1, len(PAL) - 1) for c in d["pixels"]][:144],
            "script": [[c, num(float(a), -10, 20), num(float(b), -10, 10)] for c, a, b in d["script"] if c in CMD][:10]}

def register(key, d):
    DEFS[key] = d
    SPRITES.clear()
    ITEMS[key] = (d["name"], d["w"], d["h"], KIND[d["kind"]])

try:
    with open(LIBFILE, encoding="utf-8") as fh: LIB = {k: clean(v) for k, v in json.load(fh).items()}
except (OSError, ValueError, KeyError): LIB = {}
for key, val in LIB.items(): register(key, val)
TREE["بلاک‌های من"] = list(LIB)

def save_lib():
    TREE["بلاک‌های من"] = list(LIB)
    with open(LIBFILE, "w", encoding="utf-8") as fh: json.dump(LIB, fh, ensure_ascii=False)

def embed(level):
    level["blocks"] = {i[0]: DEFS[i[0]] for i in level["items"] if i[0] in DEFS}

def load_blocks(level):
    for k, d in level.get("blocks", {}).items():
        if k not in LIB: register(k, clean(d))

def draw_pixels(px, r):
    x, y, w, h = r
    for i, c in enumerate(px):
        if c >= 0: pg.draw.rect(screen, PAL[c], (int(x + i % 12 * w / 12), int(y + i // 12 * h / 12), math.ceil(w / 12), math.ceil(h / 12)))

def draw_item(k, r, on=False):
    global screen
    r = pg.Rect(r)
    if k == "start":  # به رنگ و کلاه بازیکن بستگی دارد
        paint_item(k, r, on); return
    blink = k in DEFS and bool(on) and on["fuse"] % 10 > 4
    key = (k, r.size, blink if k in DEFS else bool(on))
    img = SPRITES.get(key)
    if img is None:
        img = pg.Surface((r.w + 16, r.h + 16), pg.SRCALPHA)
        real, screen = screen, img
        paint_item(k, pg.Rect(8, 8, r.w, r.h), on)
        screen = real
        SPRITES[key] = img
    screen.blit(img, (r.x - 8, r.y - 8))

def paint_item(k, r, on=False):
    if k in DEFS:
        draw_pixels(DEFS[k]["pixels"], r)
        if on and on["fuse"] % 10 > 4: pg.draw.rect(screen, (255, 40, 40), r, 4)
        return
    x, y, w, h = r
    d = pg.draw
    def P(a, b): return (x + a * w, y + b * h)
    def poly(c, *pts): d.polygon(screen, c, [P(*p) for p in pts])
    def circ(c, a, b, rad): d.circle(screen, c, P(a, b), max(2, rad * min(w, h)))
    if k in ("button", "plate"):
        d.rect(screen, PINK if k == "button" else BLUE, (x, y + h * .75, w, h * .25))
    elif k == "door":
        d.rect(screen, (150, 110, 220), r); d.rect(screen, INK, r, 2)
    elif k == "grass":
        d.rect(screen, (190, 130, 80), r)
        d.rect(screen, (100, 205, 80), (x, y, w, h * .22))
        for a, b in ((.15, .6), (.5, .8), (.8, .5)): circ((160, 105, 65), a, b, .06)
    elif k == "tuft":
        for i in range(5): poly((70, 185, 65), (i / 5, 1), ((i + .5) / 5, .6 + i % 2 * .15), ((i + 1) / 5, 1))
    elif k == "check":
        d.rect(screen, (150, 160, 190), (x + w * .15, y + h * .2, w * .7, h * .8))
        d.ellipse(screen, (185, 195, 220), (x + w * .15, y + h * .1, w * .7, h * .2))
        circ(GREEN if on else PINK, .5, .5, .2)
    elif k == "frog":
        circ(GREEN, .5, .65, .4)
        for a in (.28, .72): circ(GREEN, a, .3, .18); circ(INK, a, .3, .08)
    elif k == "bat":
        poly((165, 120, 230), (0, .2), (.5, .45), (1, .2), (.85, .7), (.5, .6), (.15, .7))
        circ((135, 90, 200), .5, .55, .25)
        for a in (.42, .58): circ(YELLOW, a, .5, .06)
    elif k == "ghost":
        circ((200, 225, 255), .5, .4, .4)
        d.rect(screen, (200, 225, 255), (x + w * .1, y + h * .4, w * .8, h * .45))
        for a in (.35, .65): circ(INK, a, .4, .08)
    elif k == "golem":
        d.rect(screen, (165, 165, 180), r, border_radius=6)
        for a in (.3, .7): circ((255, 90, 60) if on else YELLOW, a, .35, .1)
        d.line(screen, INK, P(.25, .7), P(.75, .7), 3)
    elif k == "dirt":
        d.rect(screen, (190, 130, 80), r)
        for a, b in ((.25, .3), (.7, .65), (.3, .8)): circ((160, 105, 65), a, b, .1)
    elif k == "brick":
        d.rect(screen, (235, 120, 80), r)
        for b in (.0, .5): d.line(screen, WHITE, P(0, b), P(1, b), 2)
        d.line(screen, WHITE, P(.5, 0), P(.5, .5), 2); d.line(screen, WHITE, P(.2, .5), P(.2, 1), 2)
    elif k == "cloud":
        for a, rad in ((.18, .4), (.4, .55), (.62, .5), (.82, .4)): circ((215, 235, 255), a, .5, rad)
    elif k == "spike":
        for i in (0, .5): poly((150, 160, 185), (i, 1), (i + .25, .2), (i + .5, 1))
    elif k == "lava":
        d.rect(screen, (255, 100, 40), (x, y + h * .35, w, h * .65))
        for a in (.2, .5, .8): circ(YELLOW, a, .4, .22)
    elif k == "enemy":
        circ(PINK, .5, .55, .45)
        for a in (.35, .65): circ(WHITE, a, .45, .14); circ(INK, a, .47, .06)
    elif k == "coin":
        circ(YELLOW, .5, .5, .35); circ((255, 240, 140), .5, .5, .2)
    elif k == "spring":
        for b in (.5, .7, .9): d.line(screen, INK, P(.2, b), P(.8, b - .1), 3)
        d.rect(screen, PINK, (x + 3, y + h * .2, w - 6, h * .18))
    elif k == "tree":
        d.rect(screen, (175, 115, 70), (x + w * .42, y + h * .5, w * .16, h * .5))
        for a, b in ((.3, .4), (.7, .4), (.5, .2)): circ((90, 195, 100), a, b, .34)
    elif k == "flower":
        d.line(screen, GREEN, P(.5, 1), P(.5, .5), 3)
        for a, b in ((.3, .4), (.7, .4), (.5, .2), (.5, .6)): circ(PINK, a, b, .18)
        circ(YELLOW, .5, .4, .14)
    elif k == "start":
        hero(pg.Rect(r).inflate(-4, -4))
    elif k == "flag":
        d.line(screen, INK, P(.2, 0), P(.2, 1), 4)
        poly((240, 70, 90), (.2, 0), (1, .2), (.2, .4))

# ---------- پس‌زمینه ----------
BGS = {"white": "سفید", "sky": "آسمان", "sunset": "غروب", "hills": "تپه‌ها", "candy": "آبنباتی"}
CACHE = {}

def background(name):
    if name not in CACHE:
        s = pg.Surface((W, H)); s.fill(WHITE)
        cols = {"menu": ((110, 195, 255), (210, 240, 255)), "sky": ((140, 210, 255), (230, 248, 255)), "sunset": ((255, 170, 140), (255, 235, 170)),
                "hills": ((165, 225, 255), (240, 255, 240)), "candy": ((255, 200, 230), (205, 235, 255))}
        if name in cols:
            a, b = cols[name]
            for y in range(H):
                pg.draw.line(s, [a[i] + (b[i] - a[i]) * y // H for i in range(3)], (0, y), (W, y))
            if name == "hills":
                for x in range(0, W + 300, 300): pg.draw.circle(s, (165, 225, 140), (x, H + 60), 240)
            if name in ("sky", "candy"):
                for x in (120, 480, 850):
                    for dx in (0, 35, 70): pg.draw.circle(s, WHITE, (x + dx, 190 + x % 70), 32)
        elif name != "white":
            try: s = pg.transform.smoothscale(pg.image.load(os.path.join(AS, name)).convert(), (W, H))
            except (pg.error, FileNotFoundError): pass
        CACHE[name] = s
    return CACHE[name]

# ---------- مرحله‌ها ----------
BOSSES = ("golem", "ghost", "bat")
INTRO = {
    "enemy": ("هیولا", "روی زمین راه می‌رود.\nروی سرش بپر تا نابود شود."),
    "frog": ("قورباغه", "هر چند ثانیه بلند می‌پرد.\nصبر کن پایین بیاید، بعد رویش بپر."),
    "bat": ("خفاش", "در هوا بالا و پایین می‌رود.\nوقتی پایین است رد شو یا رویش بپر."),
    "ghost": ("روح", "نزدیکش شوی دنبالت می‌کند.\nنمی‌شود کشتش، فرار کن!"),
    "golem": ("غول سنگی", "آرام و سنگین است.\nباید دو بار روی سرش بپری."),
    "boss_golem": ("غول بزرگ سنگی", "می‌پرد و موج می‌فرستد. از روی موج بپر\nو چند بار روی سرش بکوب."),
    "boss_ghost": ("پادشاه ارواح", "دنبالت می‌کند و گلوله می‌زند.\nجاخالی بده و روی سرش بپر."),
    "boss_bat": ("خفاش غول‌پیکر", "از بالا آتش می‌ریزد.\nوقتی پایین آمد روی سرش بپر."),
}

def boss_level(n):
    items = [["start", 1, 11], ["flag", 35, 10]] + [["grass", x, 12] for x in range(0, 39, 3)]
    return {"name": f"مرحله {n}", "length": 39, "bg": "sunset", "items": items, "zones": [], "boss": BOSSES[(n // 5 - 1) % 3], "power": n // 5}

def random_level():
    n = 21 + cfg.get("endless", 0)
    lv = boss_level(n) if n % 5 == 0 else builtin(random.randint(9, 18), random.randrange(10 ** 9))
    lv.update(random=True, name=f"مرحله {n}")
    return lv

def builtin(n, seed=None):
    if seed is None and n % 5 == 0: return boss_level(n)
    rnd = random.Random(n * 77 if seed is None else seed)
    blocks = 12 + n * 2
    items = [["start", 1, 11], ["flag", blocks * 3 - 3, 10]]
    safe = True
    for i in range(blocks):
        x = i * 3
        kind = "none"
        if 1 < i < blocks - 2 and not safe:
            kind = rnd.choice(["gap", "spike", "enemy", "frog", "bat", "golem", "ghost"][:1 + n // 3] + ["none", "spring", "cloud"])
        if i == blocks // 2: kind = "check"
        safe = kind in ("gap", "spike") + FOES
        if kind != "gap": items.append(["grass", x, 12])
        if kind == "spike" or kind in FOES: items.append([kind, x + 1, 9 if kind == "bat" else 11])
        if kind == "check": items.append(["check", x + 1, 10])
        if kind == "spring": items += [["spring", x + 1, 11], ["coin", x + 1, 6]]
        if kind == "cloud": items += [["cloud", x, 10], ["coin", x + 1, 9]]
        if kind == "none" and i < blocks - 1:
            deco = rnd.choice(["coin", "flower", "tuft"])
            items.append([deco, x + 1, 11])
    bg = ["sky", "hills", "sunset", "candy"][(n - 1) % 4]
    return {"name": f"مرحله {n}", "length": blocks * 3, "bg": bg, "items": items, "zones": []}

def new_level():
    return {"created": time.time(), "id": uuid.uuid4().hex, "name": "مرحله من", "length": 40, "bg": "white",
            "items": [["grass", 0, 12], ["start", 1, 11]], "zones": []}

def user_levels():
    out = []
    for f in sorted(os.listdir(LV)):
        if f.endswith(".json"):
            try:
                p = os.path.join(LV, f)
                with open(p, encoding="utf-8") as fh: out.append(json.load(fh))
                out[-1].setdefault("created", os.path.getctime(p))
            except (OSError, ValueError): pass
    return sorted(out, key=lambda l: l["created"])

def save(level):
    embed(level)
    with open(os.path.join(LV, level["id"] + ".json"), "w", encoding="utf-8") as fh:
        json.dump(level, fh, ensure_ascii=False)

def used_assets(level):
    names = [level["bg"]] + [z["s"] for z in level["zones"]]
    return {n for n in names if os.path.isfile(os.path.join(AS, n))}

def export_level(level):
    embed(level)
    path = filedialog.asksaveasfilename(defaultextension=".lvl", initialfile=level["name"], filetypes=[("Level", "*.lvl")])
    if not path: return
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("level.json", json.dumps(level, ensure_ascii=False))
        for a in used_assets(level): z.write(os.path.join(AS, a), "assets/" + a)
    messagebox.showinfo("OK", T("فایل ساخته شد؛ آن را برای دوستت بفرست"))

def import_level():
    path = filedialog.askopenfilename(filetypes=[("Level", "*.lvl")])
    if not path: return
    try:
        with zipfile.ZipFile(path) as z:
            lv = json.loads(z.read("level.json"))
            lv["id"], lv["created"] = uuid.uuid4().hex, time.time()
            lv["name"], lv["length"] = str(lv["name"])[:30], max(22, min(400, int(lv["length"])))
            lv["up"], lv["down"] = (max(0, min(30, int(lv.get(k, 0)))) for k in ("up", "down"))
            lv["blocks"] = {k: clean(d) for k, d in lv.get("blocks", {}).items() if k.startswith("c_")}
            load_blocks(lv)
            lv["items"] = [[k, int(x), int(y)] for k, x, y in lv["items"] if k in ITEMS]
            lv["zones"] = [{"a": int(q["a"]), "b": int(q["b"]), "s": os.path.basename(q["s"])} for q in lv["zones"]]
            lv["bg"] = os.path.basename(lv["bg"])
            for n in z.namelist():
                base = os.path.basename(n)
                if n.startswith("assets/") and base.lower().endswith((".png", ".jpg", ".jpeg", ".wav", ".ogg", ".mp3")):
                    dest = os.path.join(AS, base)
                    if not os.path.exists(dest):
                        with open(dest, "wb") as fh: fh.write(z.read(n))
        save(lv); messagebox.showinfo("OK", T("مرحله نصب شد"))
    except Exception:
        messagebox.showerror("خطا", T("این فایل مرحله معتبر نیست"))

def pick_asset(kinds):
    p = filedialog.askopenfilename(filetypes=[("Files", kinds)])
    if not p: return None
    name = uuid.uuid4().hex[:8] + os.path.splitext(p)[1].lower()
    shutil.copy(p, os.path.join(AS, name))
    return name

# ---------- برنامه ----------
class Game:
    def __init__(s):
        s.state, s.page, s.buttons, s.popup = "menu", 0, [], None
        s.level, s.cam, s.tool, s.drag = None, 0, None, None
        s.open, s.side_y, s.sound, s.zone_from = set(TREE), 0, "پرندگان", None
        s.testing, s.camy, s.pages, s.two = False, 0, 1, False
        s.color, s.page_lib = 0, 0

    def button(s, rect, label, action, color=BLUE, size=20):
        r = pg.Rect(rect)
        hover = r.collidepoint(pg.mouse.get_pos())
        face = r.move(0, 4 if hover and pg.mouse.get_pressed()[0] else 0)
        pg.draw.rect(screen, [int(c * .65) for c in color], r.move(0, 6), border_radius=14)
        pg.draw.rect(screen, [min(255, c + 25 * hover) for c in color], face, border_radius=14)
        text(label, face.center, size, INK if color in (WHITE, YELLOW) else WHITE)
        s.buttons.append((r, action))

    def go(s, state):
        s.state, s.popup, s.tool, s.cam = state, None, None, 0
        zone_ch.stop()

    def leave(s):
        s.drag = s.zone_from = None
        if not messagebox.askyesno("خروج", T("می‌خواهی از ساخت مرحله خارج شوی؟")): return False
        answer = messagebox.askyesnocancel("تأیید دوم", "قبل از خروج ذخیره شود؟\n(خیر = تغییرات پاک می‌شود)")
        if answer is None: return False
        if answer: save(s.level)
        s.go("menu")
        return True

    def edit(s, level):
        load_blocks(level)
        s.camy = 0
        s.level = level; s.go("edit")

    def play(s, level, index=None, testing=False, two=None):
        if level.get("players", 1) > 1 and not testing: s.online_mode(); return
        if two is not None: s.two = two and not mobile.TOUCH
        if testing: s.two = False
        load_blocks(level)
        s.level, s.index, s.testing = level, index, testing
        s.go("play"); s.restart()
        kinds = [i[0] for i in level["items"] if i[0] in INTRO] + (["boss_" + level["boss"]] if level.get("boss") else [])
        s.intro = [k for k in dict.fromkeys(kinds) if k not in cfg.get("seen", [])]
        if s.intro and not testing: s.popup = "intro"

    STATE = ("p", "spawn", "home", "coins", "lives", "dead", "objs", "vy", "ground", "face", "t", "cam", "camy", "zone", "fling", "flash", "boss")

    def store(s): return {k: getattr(s, k) for k in s.STATE}

    def restart(s):
        s.popup, s.players = None, []
        for _ in range(2 if s.two else 1):
            s.reset(); s.players.append(s.store())

    def reset(s):
        start = next((i for i in s.level["items"] if i[0] == "start"), ["start", 1, 1])
        s.spawn = s.home = (start[1] * C + 5, start[2] * C + 5)
        s.coins, s.face, s.t, s.dead, s.cam, s.camy = 0, 1, 0, 0, 0, 0
        s.lives = 3 + cfg["extra"]
        k = s.level.get("boss")
        s.boss = dict(k=k, x=24 * C, y=12 * C - 90, v=-2, t=0, cool=60, hp=2 + s.level.get("power", 1), fire=[]) if k else None
        s.objs = [[k, pg.Rect(x * C, y * C, ITEMS[k][1] * C, ITEMS[k][2] * C), 2, (x * C, y * C), 0]
                  for k, x, y in s.level["items"] if k != "start"]
        for o in s.objs:
            if o[0] in DEFS: o[4] = dict(i=0, t=0, fuse=0, cool=0, hp=DEFS[o[0]]["hp"])
        s.respawn()

    def respawn(s):
        s.p = pg.Rect(*s.spawn, 30, 34)
        if s.boss: s.boss.update(x=24 * C, fire=[], cool=60)
        s.fling, s.flash = [0, 0, 0], [0, 0, 0, 0]
        for o in s.objs:
            if o[0] in DEFS:
                o[1].topleft = o[3]; o[4].update(i=0, t=0, fuse=0, cool=0)
        s.vy, s.ground, s.zone = 0, False, None
        for o in s.objs:
            if o[0] in FOES: o[1].topleft = o[3]
        if not s.two: zone_ch.stop()

    def update(s):
        if s.popup: return
        keys, mouse = pg.key.get_pressed(), pg.mouse.get_pos()
        held = mobile.held
        for i, state in enumerate(s.players):
            s.__dict__.update(state)
            if s.two:
                l, r, j = [(pg.K_a, pg.K_d, pg.K_w), (pg.K_LEFT, pg.K_RIGHT, pg.K_UP)][i]
                s.step(5 * (keys[r] - keys[l]), keys[j], 335, i)
            else:
                s.step(5 * ((keys[pg.K_RIGHT] or keys[pg.K_d] or held((140, 590, 110, 65))) - (keys[pg.K_LEFT] or keys[pg.K_a] or held((20, 590, 110, 65)))),
                       keys[pg.K_SPACE] or keys[pg.K_UP] or keys[pg.K_w] or held((960, 590, 120, 65)), ROWS * C, i)
            s.players[i] = s.store()
            if s.popup: break

    def step(s, dx, jump, height, who):
        if s.dead:
            s.dead -= 1
            if not s.dead: s.reset() if not s.lives else s.respawn()
            return
        if s.ground and jump:
            s.vy = -13; fx("jump")
        if s.fling[2]:
            dx, s.vy = s.fling[0], s.fling[1] - .7
            s.fling = [s.fling[0], s.fling[1], s.fling[2] - 1]
        s.vy = min(s.vy + .7, 15)
        if dx and not s.fling[2]: s.face = 1 if dx > 0 else -1
        s.t += 1
        solids = [r for k, r, *_ in s.objs if ITEMS[k][3] == "solid"]
        s.ground = False
        for axis, amount in ((0, round(dx)), (1, round(s.vy))):
            s.p[axis] += amount
            for i in s.p.inflate(120, 120).collidelistall(solids):  # فقط بلاک‌های نزدیک
                r = solids[i]
                if s.p.colliderect(r):
                    if axis == 0:
                        if amount > 0: s.p.right = r.left
                        else: s.p.left = r.right
                    else:
                        if amount > 0: s.p.bottom, s.ground = r.top, True
                        else: s.p.top = r.bottom
                        s.vy = 0
        s.p.x = max(0, min(s.p.x, s.level["length"] * C - 30))
        dead = s.p.top > (ROWS + s.level.get("down", 0)) * C
        count, alive = len(s.objs), None
        for o in s.objs[:]:
            if len(s.objs) != count: count, alive = len(s.objs), {id(q) for q in s.objs}
            if alive is not None and id(o) not in alive: continue
            k, r, v, home, extra = o
            t = ITEMS[k][3]
            if k in ("enemy", "golem"):
                nx = r.move(v if k == "enemy" else v // 2, 0)
                foot = (nx.right if v > 0 else nx.left, nx.bottom + 2)
                if nx.collidelist(solids) >= 0 or pg.Rect(foot, (1, 1)).collidelist(solids) < 0: o[2] = -v
                else: r.x = nx.x
            elif k == "bat":
                r.y = home[1] + round(math.sin(s.t / 30) * 70)
            elif k == "ghost" and abs(s.p.x - r.x) < 220:
                r.x += (s.p.x > r.x) - (s.p.x < r.x); r.y += (s.p.y > r.y) - (s.p.y < r.y)
            elif k == "frog":
                if s.t % 90 == 0 and extra == 0: o[4] = -9
                else: o[4] = min(o[4] + .6, 10)
                r.y += round(o[4])
                for i in r.collidelistall(solids):
                    q = solids[i]
                    if q.colliderect(r) and o[4] >= 0: r.bottom, o[4] = q.top, 0
            if k in DEFS:
                before = len(s.objs)
                if s.script(o) or (len(s.objs) == before and s.p.colliderect(r.inflate(4, 4)) and s.touch(o)): dead = True
                continue
            if not s.p.colliderect(r.inflate(-8, -8)): continue
            if t == "coin": s.objs.remove(o); s.coins += 1; fx("coin"); cfg["wallet"] += not s.testing
            elif t == "spring" and s.vy >= 0: s.vy = -18; fx("jump")
            elif t == "hurt": dead = True
            elif t == "enemy":
                if s.vy > 1 and k != "ghost":
                    s.p.bottom = r.top
                    s.vy = -10; fx("coin")
                    if k == "golem" and not o[4]: o[4] = 1
                    else: s.objs.remove(o)
                else: dead = True
            elif t == "check" and s.spawn != (r.x + 5, r.bottom - 35):
                s.spawn = (r.x + 5, r.bottom - 35); fx("coin")
            elif t == "goal" and not (s.boss and s.boss["hp"] > 0):
                fx("win"); s.popup, s.winner = "win", who + 1; zone_ch.stop()
                if not s.testing and s.index is not None and s.index < 20: cfg["unlocked"] = max(cfg["unlocked"], s.index + 2)
                if not s.testing and s.level.get("random"): cfg["endless"] = cfg.get("endless", 0) + 1
                keep()
        dead = s.boss_step() or dead
        if dead:
            fx("die"); keep()
            s.lives -= 1
            if s.lives: s.dead = 60
            elif s.two: s.dead = 60
            else: s.popup = "over"
            return
        col = s.p.centerx // C + 1
        z = next((q["s"] for q in s.level["zones"] if q["a"] <= col <= q["b"]), None)
        if z != s.zone and who == 0:
            s.zone = z; zone_ch.stop()
            if z: zone_ch.play(get_sound(z), loops=-1)
        s.cam = max(0, min(s.p.x - W // 2, s.level["length"] * C - W))
        s.camy = max(-s.level.get("up", 0) * C, min(s.p.y - int(height * .6), (ROWS + s.level.get("down", 0)) * C - height))

    def boss_step(s):
        b, floor = s.boss, 12 * C
        if not b or b["hp"] <= 0 or s.popup: return False
        b["t"] += 1; b["cool"] = max(0, b["cool"] - 1)
        side = (s.p.centerx > b["x"] + 50) - (s.p.centerx < b["x"] + 50)
        if b["k"] == "golem":
            ph = b["t"] % 180
            b["x"] += b["v"]
            b["y"] = floor - 90 - (round(math.sin((ph - 140) / 40 * math.pi) * 120) if ph > 140 else 0)
            if ph == 0: b["fire"] += [[b["x"], floor - 10, -5, 0], [b["x"] + 100, floor - 10, 5, 0]]
        elif b["k"] == "ghost":
            b["x"] += side
            if b["t"] % 110 == 0:
                dx, dy = s.p.centerx - b["x"] - 50, s.p.centery - b["y"] - 45
                d = math.hypot(dx, dy) or 1
                b["fire"].append([b["x"] + 50, b["y"] + 45, dx / d * 4, dy / d * 4])
        else:
            low = b["t"] % 300 > 170
            b["x"] += b["v"] * 2
            b["y"] = min(floor - 90, b["y"] + 4) if low else max(130, b["y"] - 4)
            if not low and b["t"] % 60 == 0: b["fire"].append([b["x"] + 50, b["y"] + 90, 0, 5])
        if not 6 * C < b["x"] < 30 * C: b["v"] = -b["v"]; b["x"] = max(6 * C, min(b["x"], 30 * C))
        for f in b["fire"]: f[0] += f[2]; f[1] += f[3]
        b["fire"] = [f for f in b["fire"] if 0 < f[0] < s.level["length"] * C and 0 < f[1] < floor]
        r, hit = pg.Rect(b["x"], b["y"], 100, 90), False
        if s.p.colliderect(r.inflate(-14, -4)):
            if s.vy > 0 and s.p.bottom < r.top + 40:
                if not b["cool"]: b["hp"] -= 1; b["cool"] = 90; fx("coin")
                s.vy = -13
            elif not b["cool"]: hit = True
        return hit or any(s.p.collidepoint(f[0], f[1]) for f in b["fire"])

    def command(s, k, name):
        return next((c for c in DEFS[k]["script"] if c[0] == name), None)

    def script(s, o):
        k, r, _, _, st = o
        st["cool"] = max(0, st["cool"] - 1)
        px, py = s.p.centerx - r.centerx, s.p.centery - r.centery
        if st["fuse"]:
            st["fuse"] -= 1
            if not st["fuse"]:
                rad = s.command(k, "boom")[1] * C
                near = lambda q: math.dist(q.center, r.center) <= rad
                s.objs.remove(o)
                s.objs = [q for q in s.objs if not (ITEMS[q[0]][3] == "enemy" and near(q[1]))]
                s.flash = [r.centerx, r.centery, rad, 30]; fx("die")
                return near(s.p)
        riding = ITEMS[k][3] == "solid" and s.p.bottom == r.top and r.left - 30 < s.p.x < r.right
        x, y = r.topleft
        chase = s.command(k, "chase")
        steps = [c for c in DEFS[k]["script"] if c[0] in DIR or c[0] == "wait"]
        if chase and math.hypot(px, py) < chase[1] * C:
            r.x += 2 * ((px > 2) - (px < -2)); r.y += 2 * ((py > 2) - (py < -2))
        elif steps:
            name, amount, _ = steps[st["i"] % len(steps)]
            frames = int(amount * (60 if name == "wait" else 20))
            if st["t"] < frames:
                dx, dy = DIR.get(name, (0, 0)); r.x += dx; r.y += dy
            st["t"] += 1
            if st["t"] >= frames: st["i"], st["t"] = st["i"] + 1, 0
        if riding: s.p.x += r.x - x; s.p.bottom = r.top
        return False

    def touch(s, o):
        k, r, _, _, st = o
        if st["cool"] or st["fuse"]: return False
        kind, boom, throw = ITEMS[k][3], s.command(k, "boom"), s.command(k, "throw")
        if kind == "enemy" and s.vy > 1 and s.p.bottom < r.centery + 10:
            st["hp"] -= 1; st["cool"] = 20
            s.p.bottom, s.vy = r.top, -10; fx("coin")
            if st["hp"] <= 0:
                if boom: st["fuse"] = 45
                else: s.objs.remove(o)
            return False
        if throw:
            s.fling = [throw[1] * C / 12 * s.face, -throw[2] * C / 12, 12]
            st["cool"] = 30; fx("jump")
        if boom: st["fuse"] = 45
        return not (boom or throw) and kind in ("enemy", "hurt")

    # ----- بلاک‌ساز -----
    def studio(s, key=None):
        s.key = key or "c_" + uuid.uuid4().hex[:8]
        s.draft = json.loads(json.dumps(LIB[key])) if key else {"name": "بلاک من", "w": 1, "h": 1, "hp": 1, "kind": "monster", "pixels": [-1] * 144, "script": []}
        s.go("studio")

    def draw_studio(s):
        d = s.draft
        def store():
            LIB[s.key] = clean(d); register(s.key, LIB[s.key]); save_lib()
            messagebox.showinfo("OK", T("بلاک ذخیره شد"))
        def copy():
            s.key = "c_" + uuid.uuid4().hex[:8]; store()
        def rename():
            n = simpledialog.askstring(T("نام"), T("نام"), initialvalue=d["name"])
            if n: d["name"] = n[:20]
        def delete():
            if s.key in LIB and messagebox.askyesno(T("حذف"), T("حذف") + "?"):
                del LIB[s.key]; save_lib(); s.studio()
        for i, (label, act) in enumerate((("بازگشت", lambda: s.go("edit")), ("جدید", s.studio), ("نام", rename), ("ذخیره", store), ("ذخیره کپی", copy), ("حذف", delete))):
            s.button((20 + i * 150, 12, 135, 40), label, act, PINK if i == 0 else BLUE, 17)
        text(d["name"], (1000, 32), 20)
        keys = list(LIB)
        start = s.page_lib % max(1, len(keys))
        for i, k in enumerate(keys[start:start + 15]):
            r = pg.Rect(20 + i * 62, 68, 54, 54)
            pg.draw.rect(screen, WHITE, r, border_radius=8); draw_pixels(LIB[k]["pixels"], r.inflate(-8, -8))
            s.buttons.append((r, lambda k=k: s.studio(k)))
        if len(keys) > 15: s.button((960, 72, 110, 45), "بعدی", lambda: setattr(s, "page_lib", start + 15), ORANGE, 17)
        # بوم نقاشی
        canvas = pg.Rect(20, 140, 432, 432)
        pg.draw.rect(screen, WHITE, canvas); draw_pixels(d["pixels"], canvas)
        for i in range(13):
            pg.draw.line(screen, (215, 220, 235), (20 + i * 36, 140), (20 + i * 36, 572))
            pg.draw.line(screen, (215, 220, 235), (20, 140 + i * 36), (452, 140 + i * 36))
        mouse = pg.mouse.get_pos()
        if pg.mouse.get_pressed()[0] and canvas.collidepoint(mouse):
            d["pixels"][(mouse[1] - 140) // 36 * 12 + (mouse[0] - 20) // 36] = s.color
        for i, c in enumerate(PAL + [None]):
            r = pg.Rect(20 + i * 40, 590, 34, 34)
            pg.draw.rect(screen, c or (200, 200, 210), r, border_radius=8)
            if c is None: text("×", r.center, 26)
            if s.color == (i if c else -1): pg.draw.rect(screen, INK, r.inflate(8, 8), 3, border_radius=10)
            s.buttons.append((r, lambda v=i if c else -1: setattr(s, "color", v)))
        # مشخصات و دستورها
        def change(key, delta, top): d[key] = max(1, min(top, d[key] + delta))
        kinds = list(KIND)
        s.button((475, 140, 200, 40), KNAME[d["kind"]], lambda: d.update(kind=kinds[(kinds.index(d["kind"]) + 1) % 4]), GREEN, 17)
        for i, (label, key, top) in enumerate((("عرض", "w", 4), ("ارتفاع", "h", 4), ("جان", "hp", 9))):
            y = 190 + i * 45
            text(f"{T(label)}: {d[key]}", (575, y + 18), 18)
            s.button((475, y, 40, 36), "−", lambda k=key, t=top: change(k, -1, t), PINK)
            s.button((635, y, 40, 36), "+", lambda k=key, t=top: change(k, 1, t), GREEN)
        for i, (c, label) in enumerate(CMD.items()):
            default = {"wait": [2, 0], "throw": [-1, 2], "chase": [4, 0], "boom": [2, 0]}.get(c, [2, 0])
            def add(c=c, v=default):
                if len(d["script"]) < 10: d["script"].append([c] + v)
            s.button((475, 340 + i * 39, 200, 33), "+ " + T("تعقیب" if c == "chase" else label), add, ORANGE, 15)
        def adjust(cmd, idx, delta):
            low = -5 if cmd[0] == "throw" else .5
            cmd[idx] = max(low, min(5 if cmd[0] == "throw" else 15, cmd[idx] + delta))
        for n, cmd in enumerate(d["script"]):
            y = 140 + n * 50
            pg.draw.rect(screen, WHITE, (690, y, 400, 44), border_radius=12)
            value = f"X={cmd[1]:g}  Y={cmd[2]:g}" if cmd[0] == "throw" else f"{cmd[1]:g}"
            text(f"{n + 1}. {T(CMD[cmd[0]])}  {value}", (850, y + 22), 15)
            step = .5 if cmd[0] == "wait" else 1
            pairs = [("−", 1, -step), ("+", 1, step)] + ([("Y−", 2, -1), ("Y+", 2, 1)] if cmd[0] == "throw" else [])
            for j, (label, idx, delta) in enumerate(pairs):
                s.button((695 + j * 32 if j < 2 else 930 + (j - 2) * 36, y + 6, 30 if j < 2 else 34, 30), label, lambda c=cmd, i=idx, v=delta: adjust(c, i, v), BLUE, 15)
            s.button((1010, y + 6, 34, 30), "↑", lambda n=n: n and d["script"].insert(n - 1, d["script"].pop(n)), GREEN, 15)
            s.button((1050, y + 6, 34, 30), "×", lambda n=n: d["script"].pop(n), PINK, 15)

    # ----- صفحه‌ها -----
    def draw(s):
        s.buttons = []
        bg = s.level["bg"] if s.state in ("play", "edit") else "menu" if s.state == "menu" else "candy"
        screen.blit(background(bg), (0, 0))
        getattr(s, "draw_" + s.state)()
        if s.popup: s.draw_popup()
        pg.display.flip()

    def online_mode(s):
        import sys
        sys.modules["happy_jumper"] = sys.modules[__name__]
        import online
        music_ch.stop(); online.main()

    def new_level_ask(s):
        n = simpledialog.askinteger("", "مرحله چند نفره؟ (۱ تا ۷)", minvalue=1, maxvalue=7, parent=root)
        if n:
            lv = new_level(); lv["players"] = n; s.edit(lv)

    def draw_menu(s):
        for i in range(6):
            x = (i * 230 + pg.time.get_ticks() * (.02 + i % 3 * .012)) % (W + 240) - 120
            y = 60 + (i * 137) % 520
            for dx, dy, rad in ((0, 8, 28), (35, -6, 40), (75, 8, 30)):
                pg.draw.circle(screen, WHITE, (x + dx, y + dy), rad)
        text("پرش شاد", (W // 2, 140), 64, (225, 70, 140))
        s.button((20, 600, 230, 50), "بازی آنلاین", s.online_mode, PINK)
        for i, (label, state, c) in enumerate((("بازی", "select", GREEN), ("ساخت مرحله", "new", ORANGE), ("فروشگاه", "shop", PINK), ("تنظیمات", "settings", BLUE))):
            act = (lambda: s.new_level_ask()) if state == "new" else (lambda st=state: s.go(st))
            s.button((400, 230 + i * 95, 300, 72), label, act, c, 30)

    def draw_settings(s):
        text("تنظیمات", (W // 2, 90), 44)
        def change(key, d): cfg[key] = round(max(0, min(1, cfg[key] + d)), 1)
        for i, (key, label) in enumerate((("music", "صدای موسیقی"), ("fx", "صدای افکت‌ها و مرحله"))):
            y = 180 + i * 90
            text(f"{T(label)}: {int(cfg[key] * 100)}%", (W // 2, y + 30), 26)
            s.button((250, y, 70, 60), "−", lambda k=key: change(k, -.1), PINK, 32)
            s.button((780, y, 70, 60), "+", lambda k=key: change(k, .1), GREEN, 32)
        for i, c in enumerate(HEROES):
            r = pg.Rect(310 + i * 85, 355, 50, 50)
            if cfg["hero"] == i: pg.draw.rect(screen, WHITE, r.inflate(16, 16), border_radius=12)
            old, cfg["hero"] = cfg["hero"], i; hero(r); cfg["hero"] = old
            s.buttons.append((r, lambda i=i: cfg.update(hero=i)))
        s.button((400, 420, 300, 50), "English" if cfg["lang"] == "fa" else "فارسی", lambda: cfg.update(lang="en" if cfg["lang"] == "fa" else "fa"), ORANGE)
        s.button((400, 480, 300, 60), "بازگشت", lambda: (keep(), s.go("menu")))

    def draw_shop(s):
        text("فروشگاه", (W // 2, 60), 44)
        text(cfg["wallet"], (W // 2, 120), 32); draw_item("coin", pg.Rect(W // 2 + 40, 100, 40, 40))
        for i in range(2): heart(480 + i * 40, 180, i < cfg["extra"])
        price = 500 * (cfg["extra"] + 1)
        def buy_life():
            if cfg["extra"] < 2 and cfg["wallet"] >= price:
                cfg["wallet"] -= price; cfg["extra"] += 1; keep()
        label = T("کامل شد") if cfg["extra"] >= 2 else f"{T('جان اضافه')}: {price}"
        s.button((400, 215, 300, 60), label, buy_life, PINK)
        for i, (name, cost) in enumerate(HATS.items()):
            x = 220 + i * 240
            old, cfg["hat"] = cfg["hat"], name; hero((x + 60, 340, 60, 66)); cfg["hat"] = old
            def use(n=name, c=cost):
                if n in cfg["owned"]: cfg["hat"] = "" if cfg["hat"] == n else n
                elif cfg["wallet"] >= c:
                    cfg["wallet"] -= c; cfg["owned"].append(n); cfg["hat"] = n
                keep()
            state = T("درآوردن" if cfg["hat"] == name else "پوشیدن") if name in cfg["owned"] else str(cost)
            s.button((x, 430, 180, 60), f"{T(name)}: {state}", use, GREEN)
        s.button((400, 560, 300, 60), "بازگشت", lambda: s.go("menu"))

    def draw_select(s):
        levels = [(builtin(n), False) for n in range(1, 21)] + [(l, True) for l in user_levels()]
        pages = max(1, math.ceil(len(levels) / 10))
        s.page = min(s.page, pages - 1)
        s.pages = pages
        text("انتخاب مرحله", (W // 2, 50), 26)
        for i, (lv, mine) in enumerate(levels[s.page * 10:s.page * 10 + 10]):
            x, y, n = 60 + (i % 5) * 200, 120 + (i // 5) * 210, s.page * 10 + i
            locked = not mine and n >= cfg["unlocked"]
            pick = lambda l=lv, n=n, k=locked: None if k else (setattr(s, "pick", (l, n)), setattr(s, "popup", "mode"))
            s.button((x, y, 180, 130), str(n + 1), pick, (165, 170, 185) if locked else GREEN if mine else ORANGE, 48)
            if locked:
                pg.draw.circle(screen, WHITE, (x + 150, y + 25), 10, 3); pg.draw.rect(screen, WHITE, (x + 137, y + 25, 26, 20), border_radius=4)
            if mine:
                def delete(l=lv):
                    if messagebox.askyesno("حذف", T("این مرحله حذف شود؟")): os.remove(os.path.join(LV, l["id"] + ".json"))
                s.button((x, y + 140, 56, 36), "ویرایش", lambda l=lv: s.edit(l), BLUE, 14)
                s.button((x + 62, y + 140, 56, 36), "اشتراک", lambda l=lv: export_level(l), PINK, 14)
                s.button((x + 124, y + 140, 56, 36), "حذف", delete, (240, 90, 90), 14)
        pg.draw.rect(screen, WHITE, (60, 525, 980, 18), border_radius=9)
        pg.draw.rect(screen, BLUE, (60 + s.page * 980 / pages, 525, 980 / pages, 18), border_radius=9)
        def turn(d): s.page = max(0, min(pages - 1, s.page + d))
        s.button((260, 570, 130, 55), "صفحه قبل", lambda: turn(-1))
        text(f"{s.page + 1} / {pages}", (W // 2, 597), 26)
        s.button((710, 570, 130, 55), "صفحه بعد", lambda: turn(1))
        s.button((30, 570, 150, 55), "بازگشت", lambda: s.go("menu"), PINK)
        s.button((900, 570, 170, 55), "نصب مرحله", import_level, GREEN)
        if cfg["unlocked"] > 20: s.button((880, 20, 200, 55), "مرحله رندوم", lambda: s.play(random_level()), PINK)

    def draw_world(s, objs, width, top=TOP, height=ROWS * C):
        screen.set_clip((0, top, width, height))
        for k, r, on in objs:
            q = r.move(-s.cam, top - s.camy)
            if q.right > 0 and q.left < width and q.bottom > top - 8 and q.top < top + height + 8: draw_item(k, q, on)
        screen.set_clip(None)

    def draw_play(s):
        for i, state in enumerate(s.players):
            s.__dict__.update(state)
            top, height = (i * 335, 335) if s.two else (TOP, ROWS * C)
            s.draw_world([(k, r, s.spawn[0] == r.x + 5 if k == "check" else o) for k, r, _, _, o in s.objs], W, top, height)
            screen.set_clip((0, top if s.two else 0, W, height if s.two else H))
            b = s.boss
            if b and b["hp"] > 0:
                if b["cool"] % 10 < 5: draw_item(b["k"], pg.Rect(b["x"] - s.cam, b["y"] + top - s.camy, 100, 90), True)
                for f in b["fire"]: pg.draw.circle(screen, ORANGE, (f[0] - s.cam, f[1] + top - s.camy), 9)
                text(f"غول ♥ {b['hp']}", (W // 2, top + 80), 28, PINK)
            fx_, fy, rad, left = s.flash
            if left:
                pg.draw.circle(screen, (255, 170, 40), (fx_ - s.cam, fy + top - s.camy), rad * (1 - left / 30), 10)
                s.flash[3] -= 1
            hero(s.p.move(-s.cam, top - s.camy), s.face, HEROES[(cfg["hero"] + i) % len(HEROES)])
            y = top + 15 if s.two else 15
            pg.draw.rect(screen, ORANGE, (460, y, 110, 50), border_radius=12)
            draw_item("coin", pg.Rect(462, y + 5, 40, 40))
            text(s.coins if s.testing or s.two else cfg["wallet"], (535, y + 25), 24, WHITE)
            for n in range(3 + cfg["extra"]): heart(600 + n * 38, y + 18, n < s.lives)
            if s.dead: text("مردی!", (W // 2, top + height // 2), 60, (220, 40, 60))
            screen.set_clip(None)
        if s.two: pg.draw.line(screen, INK, (0, 335), (W, 335), 5)
        s.button((20, 15, 120, 45), "بازگشت", (lambda: s.go("edit")) if s.testing else (lambda: s.go("select")), PINK)
        s.button((960, 15, 120, 45), "از اول", s.restart, ORANGE)
        if not s.two:
            for rect, label in (((20, 590, 110, 65), "◀"), ((140, 590, 110, 65), "▶"), ((960, 590, 120, 65), "پرش")):
                s.button(rect, label, lambda: None, BLUE, 26)

    def resize(s, key, d):
        lv = s.level
        low, high = (22, 400) if key == "length" else (0, 30)
        lv[key] = max(low, min(high, lv.get(key, 0) + d))
        lv["items"] = [i for i in lv["items"] if i[1] + ITEMS[i[0]][1] <= lv["length"]
                       and i[2] >= -lv.get("up", 0) and i[2] + ITEMS[i[0]][2] <= ROWS + lv.get("down", 0)]

    def draw_edit(s):
        lv = s.level
        s.cam = max(0, min(s.cam, lv["length"] * C - VIEW))
        up, down = lv.get("up", 0), lv.get("down", 0)
        s.camy = max(-up * C, min(s.camy, down * C))
        for x in range(-int(s.cam) % C, VIEW, C): pg.draw.line(screen, (215, 220, 235), (x, TOP), (x, TOP + ROWS * C))
        for y in range(TOP - int(s.camy) % C + C, TOP + ROWS * C + 1, C): pg.draw.line(screen, (215, 220, 235), (0, y), (VIEW, y))
        s.draw_world([(k, pg.Rect(x * C, y * C, ITEMS[k][1] * C, ITEMS[k][2] * C), False) for k, x, y in lv["items"]], VIEW)
        for n, z in enumerate(lv["zones"]):
            x = (z["a"] - 1) * C - s.cam
            w = (z["b"] - z["a"] + 1) * C
            y = TOP + (n % 4) * 24
            if x + w > 0 and x < VIEW:
                label = f"♪ {z['a']}-{z['b']}  ×"
                s.button((max(0, x), y, min(w, VIEW - x, x + w), 22), label, lambda z=z: lv["zones"].remove(z), PINK, 13)
        def rename():
            n = simpledialog.askstring("نام", T("نام مرحله:"), initialvalue=lv["name"])
            if n: lv["name"] = n[:30]
        def done():
            save(lv); messagebox.showinfo("OK", T("مرحله ذخیره و به بازی اضافه شد"))
        def set_tool(t): s.tool = t
        bar = [("منو", s.leave, PINK), ("نام", rename, BLUE), ("ذخیره", done, GREEN),
               ("امتحان", lambda: s.play(lv, testing=True), ORANGE), ("اشتراک", lambda: export_level(lv), PINK),
               ("پس‌زمینه", lambda: setattr(s, "popup", "bg"), BLUE), ("صدا", lambda: setattr(s, "popup", "sound"), ORANGE),
               ("پاک‌کن", lambda: set_tool("erase"), (240, 90, 90)), ("دست", lambda: set_tool(None), GREEN)]
        for i, (label, act, c) in enumerate(bar):
            s.button((5 + i * 97, 6, 92, 36), label, act, c, 15)
        for i, (label, key, d) in enumerate((("طول −", "length", -5), ("طول +", "length", 5), ("آسمان −", "up", -2),
                                             ("آسمان +", "up", 2), ("زیرزمین −", "down", -2), ("زیرزمین +", "down", 2))):
            s.button((5 + i * 80, 49, 75, 32), label, lambda k=key, d=d: s.resize(k, d), BLUE, 14)
        tool = {None: "دست", "erase": "پاک‌کن", "zone": "محدوده صدا: روی زمین بکشید"}.get(s.tool) or ITEMS[s.tool][0]
        col = int((pg.mouse.get_pos()[0] + s.cam) // C) + 1
        floor = 12 - int((pg.mouse.get_pos()[1] - TOP + s.camy) // C)
        text(f"{T('طول')} {lv['length']} | {T('ستون')} {col} | {T('طبقه')} {floor} | {T(tool)}", (680, 66), 15)
        if up + down:
            total_h = (ROWS + up + down) * C
            pg.draw.rect(screen, (220, 225, 240), (VIEW - 18, TOP, 18, ROWS * C))
            pg.draw.rect(screen, BLUE, (VIEW - 18, TOP + (s.camy + up * C) / total_h * ROWS * C, 18, ROWS * C * ROWS * C / total_h), border_radius=9)
        # نوار لغزنده
        total = lv["length"] * C
        pg.draw.rect(screen, (220, 225, 240), (0, 650, VIEW, 20))
        pg.draw.rect(screen, BLUE, (s.cam / total * VIEW, 650, VIEW * VIEW / total, 20), border_radius=10)
        # نوار درختی
        pg.draw.rect(screen, WHITE, (VIEW, 0, W - VIEW, H))
        y = 10 - s.side_y
        s.button((890, y, 200, 36), "بلاک‌ساز +", s.studio, PINK, 17)
        y += 48
        for group, keys in TREE.items():
            s.button((890, y, 200, 32), ("▼ " if group in s.open else "◀ ") + T(group), lambda g=group: s.open.symmetric_difference_update({g}), YELLOW, 17)
            y += 40
            if group not in s.open: continue
            for i, k in enumerate(keys):
                r = pg.Rect(890 + (i % 2) * 102, y + (i // 2) * 92, 98, 86)
                pg.draw.rect(screen, (200, 240, 255) if s.tool == k else (246, 248, 255), r, border_radius=10)
                name, w, h, _ = ITEMS[k]
                u = min(70 / w, 54 / h)
                draw_item(k, pg.Rect(r.centerx - w * u / 2, r.y + 4, w * u, h * u))
                text(name, (r.centerx, r.bottom - 12), 15)
                s.buttons.append((r, lambda k=k: set_tool(k)))
            y += (len(keys) + 1) // 2 * 92 + 6

        if mobile.TOUCH:  # به‌جای چرخ ماوس
            for x, label, d in ((890, "▲", -250), (995, "▼", 250)):
                s.button((x, 615, 95, 45), label, lambda d=d: setattr(s, "side_y", max(0, min(3000, s.side_y + d))), ORANGE)

    def draw_popup(s):
        s.buttons = []
        pg.draw.rect(screen, WHITE, (250, 120, 600, 420), border_radius=25)
        pg.draw.rect(screen, BLUE, (250, 120, 600, 420), 5, border_radius=25)
        close = lambda: setattr(s, "popup", None)
        if s.popup == "win":
            text("آفرین! بردی", (550, 210), 44, PINK)
            text(f"{T('بازیکن')} {s.winner} {T('برد')}" if s.two else f"{T('سکه')}: {s.coins}", (550, 280), 28)
            s.button((300, 380, 160, 60), "دوباره", s.restart, ORANGE)
            if not s.testing and (s.level.get("random") or s.index == 19):
                s.button((640, 380, 160, 60), "بعدی", lambda: s.play(random_level()), GREEN)
            elif s.index is not None:
                levels = [builtin(n) for n in range(1, 21)] + user_levels()
                if s.index + 1 < len(levels):
                    s.button((640, 380, 160, 60), "بعدی", lambda: s.play(levels[s.index + 1], s.index + 1), GREEN)
            s.button((470, 380, 160, 60), "خروج", lambda: s.go("edit" if s.testing else "select"), PINK)
            return
        if s.popup == "mode":
            l, n = s.pick
            s.button((300, 250, 230, 100), "یک نفره", lambda: s.play(l, n, two=False), GREEN, 30)
            s.button((570, 250, 230, 100), "دو نفره", lambda: s.play(l, n, two=True), ORANGE, 30)
            text("1: A D W     2: ← → ↑", (550, 400), 24)
            s.button((470, 450, 160, 50), "بستن", close, PINK)
            return
        if s.popup == "over":
            text("جون‌هات تمام شد", (550, 200), 40, PINK)
            def revive():
                if cfg["wallet"] >= 50:
                    cfg["wallet"] -= 50; keep()
                    s.__dict__.update(s.players[0]); s.lives, s.popup = 2, None
                    s.respawn(); s.players[0] = s.store()
            s.button((350, 280, 400, 60), "ادامه: ۵۰ سکه، ۲ جون", revive, GREEN if cfg["wallet"] >= 50 else (165, 170, 185))
            s.button((350, 370, 400, 60), "از اول", s.restart, ORANGE)
            s.button((350, 450, 400, 55), "خروج", lambda: s.go("edit" if s.testing else "select"), PINK)
            return
        if s.popup == "intro":
            k = s.intro[0]
            name, info = INTRO[k]
            text("موجود جدید!", (550, 155), 30, PINK)
            size = 150 if k.startswith("boss_") else 100
            draw_item(k.replace("boss_", ""), pg.Rect(550 - size // 2, 185, size, size), k.startswith("boss_"))
            text(name, (550, 360), 28)
            for i, line in enumerate(info.split("\n")): text(line, (550, 400 + i * 30), 20)
            def ok():
                cfg.setdefault("seen", []).append(s.intro.pop(0)); keep()
                if not s.intro: s.popup = None
            s.button((470, 470, 160, 50), "فهمیدم", ok, GREEN)
            return
        lv = s.level
        if s.popup == "bg":
            text("تنظیمات پس‌زمینه", (550, 155), 28)
            for i, (k, name) in enumerate(BGS.items()):
                x, y = 280 + (i % 3) * 185, 190 + (i // 3) * 125
                screen.blit(pg.transform.scale(background(k), (170, 80)), (x, y))
                s.button((x, y + 85, 170, 32), name, lambda k=k: lv.update(bg=k), GREEN if lv["bg"] == k else BLUE, 17)
            def custom():
                n = pick_asset("*.png *.jpg *.jpeg")
                if n: lv["bg"] = n
            s.button((300, 460, 240, 50), "عکس از فایل خودم", custom, ORANGE)
        else:
            text("صدا را انتخاب کنید و سپس محدوده را روی زمین بکشید", (550, 155), 22)
            names = list(dict.fromkeys(list(SOUNDS) + [z["s"] for z in lv["zones"]]))[-9:]
            for i, n in enumerate(names):
                def choose(n=n):
                    s.sound = n; zone_ch.play(get_sound(n))
                s.button((280 + (i % 3) * 185, 200 + (i // 3) * 65, 170, 50), n, choose, GREEN if s.sound == n else BLUE, 17)
            def custom():
                n = pick_asset("*.wav *.ogg *.mp3")
                if n: s.sound = n; get_sound(n)
            def pick_range():
                s.tool, s.popup = "zone", None; zone_ch.stop()
            s.button((280, 460, 170, 50), "صدا از فایل", custom, ORANGE)
            s.button((465, 460, 170, 50), "انتخاب محدوده", pick_range, PINK)
        s.button((660, 460, 160, 50), "بستن", lambda: (close(), zone_ch.stop()), (240, 90, 90))

    # ----- ماوس در ویرایشگر -----
    def paint(s, pos, first):
        if pos[0] >= VIEW or not TOP <= pos[1] < TOP + ROWS * C: return
        x, y = int((pos[0] + s.cam) // C), int((pos[1] - TOP + s.camy) // C)
        if s.tool == "zone": return
        items = s.level["items"]
        cells = lambda k, a, b: pg.Rect(a, b, ITEMS[k][1], ITEMS[k][2])
        hit = [i for i in items if cells(*i).collidepoint(x, y)]
        if s.tool == "erase":
            for i in hit: items.remove(i)
        elif s.tool is None:
            if first and not hit: s.popup = "bg"
        else:
            new = cells(s.tool, x, y)
            if new.right > s.level["length"] or new.bottom > ROWS + s.level.get("down", 0): return
            if s.tool in ("start", "flag"):
                items[:] = [i for i in items if i[0] != s.tool]
            if not any(cells(*i).colliderect(new) for i in items): items.append([s.tool, x, y])

    def event(s, e):
        if e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
            for r, action in reversed(s.buttons):
                if r.collidepoint(e.pos):
                    action(); return
            if s.state == "select" and pg.Rect(60, 515, 980, 38).collidepoint(e.pos):
                s.drag = "pages"; s.page = int((e.pos[0] - 60) / 980 * s.pages)
            if s.state == "edit" and not s.popup:
                if VIEW - 18 <= e.pos[0] < VIEW and e.pos[1] >= TOP and s.level.get("up", 0) + s.level.get("down", 0): s.drag = "vbar"; s.scroll_v(e.pos[1])
                elif e.pos[1] >= 650 and e.pos[0] < VIEW: s.drag = "bar"; s.scroll_to(e.pos[0])
                elif s.tool == "zone" and e.pos[0] < VIEW: s.zone_from = int((e.pos[0] + s.cam) // C) + 1
                else: s.drag = "paint"; s.paint(e.pos, True)
        elif e.type == pg.MOUSEMOTION and e.buttons[0]:
            if s.drag == "bar": s.scroll_to(e.pos[0])
            elif s.drag == "vbar": s.scroll_v(e.pos[1])
            elif s.drag == "pages": s.page = max(0, min(s.pages - 1, int((e.pos[0] - 60) / 980 * s.pages)))
            elif s.drag == "paint" and s.state == "edit" and not s.popup: s.paint(e.pos, False)
        elif e.type == pg.MOUSEBUTTONUP and e.button == 1:
            if s.zone_from and s.state == "edit":
                end = int((min(e.pos[0], VIEW - 1) + s.cam) // C) + 1
                a, b = sorted((s.zone_from, end))
                s.level["zones"].append({"a": a, "b": b, "s": s.sound})
                s.tool = None
            s.drag = s.zone_from = None
        elif e.type == pg.MOUSEWHEEL and s.state == "select":
            s.page = max(0, min(s.pages - 1, s.page - e.y))
        elif e.type == pg.MOUSEWHEEL and s.state == "edit" and not s.popup:
            if pg.mouse.get_pos()[0] >= VIEW: s.side_y = max(0, min(3000, s.side_y - e.y * 40))
            elif pg.mouse.get_pos()[0] >= VIEW - 18: s.camy -= e.y * C
            else: s.cam -= (e.y - e.x) * C * 2

    def scroll_to(s, mx):
        s.cam = mx / VIEW * s.level["length"] * C - VIEW / 2

    def scroll_v(s, my):
        up, down = s.level.get("up", 0), s.level.get("down", 0)
        s.camy = (my - TOP) / (ROWS * C) * (ROWS + up + down) * C - up * C - ROWS * C / 2

    def run(s):
        while True:
            for e in pg.event.get():
                mobile.track(e)
                if e.type == pg.QUIT:
                    if (s.state in ("edit", "studio") or s.testing and s.state == "play") and not s.leave(): continue
                    keep(); return
                s.event(e)
            if s.state == "play":
                s.update(); music_ch.stop()
            elif not music_ch.get_busy() and s.popup != "sound":
                music_ch.play(MUSIC)
            music_ch.set_volume(cfg["music"]); zone_ch.set_volume(cfg["fx"])
            s.draw()
            clock.tick(60)

if __name__ == "__main__":
    Game().run()
    pg.quit()
