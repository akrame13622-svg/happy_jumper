"""حالت آنلاین گروهی (۲ تا ۷ نفر). کنار happy_jumper.py اجرا شود:  python online.py"""
import json, math, random, socket, threading, time
import happy_jumper as hj
import mobile
from happy_jumper import simpledialog
import pygame as pg

PORT, MAX, C, FLOOR, W = 5050, 7, hj.C, 12 * hj.C, hj.W
COLORS = hj.HEROES + [(200, 70, 70)]

# ---------- ساخت مرحله: با seed و تعداد یکسان، روی همه‌ی کامپیوترها یکی است ----------
def world(seed, n, level=1):
    rnd = random.Random(seed)
    w = dict(ground=[], spikes=[], foes=[], doors=[], checks=[], lava=[], boss=None, blocks=[], tunnels=[], runs=[], ceil=[])
    x = 0
    def flat(k, row=12):
        nonlocal x
        w["ground"] += [(c, row) for c in range(x, x + k)]; x += k
    def foe(kind, tx, row, lo, hi):
        w["foes"].append(dict(k=kind, x=tx * C, y=(row - 1) * C, base=(row - 1) * C, v=2,
                              lo=lo * C, hi=hi * C, hp=2 if kind == "golem" else 1, cool=0))
    def button(tx): return pg.Rect(tx * C, FLOOR - 10, C, 10)
    def door(kind, rect, *buttons):
        w["doors"].append(dict(kind=kind, rect=rect, buttons=[button(b) for b in buttons]))
    flat(8)
    if level % 4 == 0:  # بعد از هر ۳ مرحله: غول
        kind = ("golem", "ghost", "bat")[(level // 4 - 1) % 3]
        w["boss"] = dict(k=kind, x=30 * C, y=FLOOR - 130, v=-2, t=0, hp=3 + n + level // 4, cool=0)
        flat(36); w["goal"], w["length"] = 40 * C, x * C + 8 * C; flat(8)
        return w
    parts = ["gap", "wall", "hold", "foes"]
    parts.append(rnd.choice(parts)); parts.append("tunnel"); rnd.shuffle(parts)
    for part in parts:
        w["checks"].append((x + 1) * C); flat(6)
        if part == "tunnel":   # هر نفر تونل خودش؛ در وقتی باز می‌شود که همه برسند
            w["tunnels"].append(x * C); flat(6)
            door("all", pg.Rect(x * C, FLOOR - 10 * C, C, 10 * C)); flat(5)
        elif part == "gap":      # دره: فقط با پرش از روی دوست؛ دکمه‌ی آن‌طرف پل می‌سازد
            door("bridge", pg.Rect(x * C, FLOOR, 6 * C, 20), x + 8)
            x += 6; flat(10)
        elif part == "wall":   # دیوار: دو نفره ۴ طبقه، سه نفر به بالا ۶ طبقه
            h = (4 if n == 2 else 6) * C
            door("wall", pg.Rect(x * C, FLOOR - h, C, h), x + 4)
            flat(7)
        elif part == "hold":   # در: تا کسی روی صفحه ایستاده باز است
            flat(4)
            door("hold", pg.Rect(x * C, FLOOR - 6 * C, C, 6 * C), x - 3, x + 3)
            flat(6)
        else:                  # پستی و بلندی، گدازه و هیولا
            kinds = list(hj.FOES)
            for i in range(6):
                row = 12 if i in (0, 5) else rnd.choice((10, 11, 12))
                if i in (2, 4):
                    w["lava"].append(x); x += 2
                start = x; flat(4, row)
                if i and i < 5 and (i < 3 or n > 2): foe(rnd.choice(kinds), start + 2, row, start, start + 4)
            w["spikes"].append(x + 2); flat(5)
    w["goal"] = (x + 4) * C
    flat(10)
    w["length"] = x * C
    for k in range(n if w["tunnels"] else 0):
        x += 30; start = x; flat(6)
        for j in range(4):
            if k % 4 == 0: w["lava"].append(x); x += 2
            flat(7)
            if k % 4 == 1: w["spikes"] += [x - 4]
            if k % 4 >= 2: foe("enemy" if k % 4 == 2 else "frog", x - 4, 12, x - 7, x)
        flat(4)
        w["runs"].append((start * C, (x - 2) * C))
        w["ceil"].append(pg.Rect(start * C, 6 * C, (x - start) * C, C))
        w["length"] = x * C
    return w

def custom_world(lv):
    hj.load_blocks(lv)
    w = dict(ground=[], spikes=[], foes=[], doors=[], checks=[], lava=[], boss=None, blocks=[], tunnels=[], runs=[], ceil=[],
             length=lv["length"] * C, top=-lv.get("up", 0) * C, bottom=(hj.ROWS + lv.get("down", 0)) * C,
             start=(C, FLOOR), goal=None)
    marks = dict(button=[], plate=[], door=[])
    for k, x, y in lv["items"]:
        if k not in hj.ITEMS: continue
        r = pg.Rect(x * C, y * C, hj.ITEMS[k][1] * C, hj.ITEMS[k][2] * C)
        if k in hj.FOES:
            w["foes"].append(dict(k=k, x=r.x, y=r.y, base=r.y, v=2, lo=0, hi=w["length"], hp=2 if k == "golem" else 1, cool=0))
        elif k in marks: marks[k].append(r)
        elif k == "start": w["start"] = (r.x, r.bottom)
        elif k == "flag": w["goal"] = r
        elif k != "coin": w["blocks"].append((k, r))
    pads = [pg.Rect(r.x, r.bottom - 10, C, 10) for r in marks["plate"] or marks["button"]]
    for r in marks["door"]:
        w["doors"].append(dict(kind="hold" if marks["plate"] else "wall", rect=r, buttons=pads))
    return w

# ---------- شبیه‌سازی: فقط روی کامپیوتر میزبان ----------
class Sim:
    def __init__(s, ids):
        s.ids, s.msg, s.timer, s.level, s.names = list(ids), "", 0, 1, {}
        s.custom, s.limit = None, 0

    def new(s):
        s.seed = random.randrange(10 ** 9); s.restart()

    def restart(s):
        s.w = custom_world(s.custom) if s.custom else world(s.seed, len(s.ids), s.level)
        s.left = s.limit * 60
        s.fire, s.tick = [], 0
        (s.spawn, s.sy), s.open, s.won = s.w.get("start", (2 * C, FLOOR)), [False] * len(s.w["doors"]), False
        s.pl = {}
        for i in s.ids:
            s.pl[i] = dict(r=pg.Rect(0, 0, 30, 34), lives=3, tun=None, done=False)
            s.respawn(i)

    def respawn(s, i):
        p = s.pl[i]
        p["r"].topleft = (s.spawn + s.ids.index(i) * (6 if s.custom else 32), s.sy - 34)
        if p["tun"] is not None: p["r"].topleft = (s.w["runs"][p["tun"]][0] + 5, FLOOR - 34)
        p.update(vy=0, ground=False, under=None, dead=0, face=1, boost=False, held=True, dx=0)

    def say(s, msg): s.msg, s.timer = msg, 150

    def depth(s, i):
        d, u = 0, s.pl[i]["under"]
        while u is not None and d < 6: d, u = d + 1, s.pl[u]["under"]
        return d

    def step(s, inputs):
        if s.timer:
            s.timer -= 1
            if not s.timer:
                s.msg = ""
        if s.won: return
        if s.left:
            s.left -= 1
            if not s.left: s.restart(); s.say("وقت تمام شد! از اول"); return
        alive = [p for p in s.pl.values() if not p["dead"]]
        # وضعیت درها
        for k, d in enumerate(s.w["doors"]):
            pressed = any(p["r"].colliderect(b.inflate(0, 4)) for p in alive for b in d["buttons"])
            if d["kind"] == "all": s.open[k] = s.open[k] or all(p["done"] for p in s.pl.values())
            elif d["kind"] != "hold": s.open[k] = s.open[k] or pressed
            elif pressed: s.open[k] = True
            elif not any(p["r"].colliderect(d["rect"]) for p in alive): s.open[k] = False
        solids = [pg.Rect(x * C, row * C, C, (14 - row) * C) for x, row in s.w["ground"]] + s.w["ceil"]
        solids += [q for k, q in s.w["blocks"] if hj.ITEMS[k][3] == "solid"]
        for d, o in zip(s.w["doors"], s.open):
            if (d["kind"] == "bridge") == o: solids.append(d["rect"])
        # از پایین‌ترین بازیکن شروع می‌کنیم تا سوارها همراه حمل‌کننده بروند
        for i in sorted(s.pl, key=lambda i: -s.pl[i]["r"].y):
            p = s.pl[i]
            if p["dead"]:
                p["dead"] -= 1
                if not p["dead"]: s.respawn(i)
                continue
            left, right, jump = inputs.get(i, (0, 0, 0))
            r, old_x = p["r"], p["r"].x
            carried = any(q["under"] == i for q in s.pl.values())
            if jump and not p["held"] and p["ground"] and not carried:
                d = min(s.depth(i), 2)
                p["vy"], p["boost"] = -13 - 3 * d, d > 0
                p["under"] = None
            p["held"] = bool(jump)
            dx = (right - left) * (7 if p["boost"] else 5)
            if dx: p["face"] = 1 if dx > 0 else -1
            if p["under"] is not None: dx += s.pl[p["under"]]["dx"]
            r.x += dx
            for q in solids:
                if r.colliderect(q):
                    if dx > 0: r.right = q.left
                    else: r.left = q.right
            r.x = max(0, min(r.x, s.w["length"] - 30))
            p["vy"] = min(p["vy"] + .7, 15)
            old_bottom, dy = r.bottom, round(p["vy"])
            r.y += dy
            p["ground"], p["under"] = False, None
            for q in solids:
                if r.colliderect(q):
                    if dy > 0: r.bottom, p["ground"] = q.top, True
                    else: r.top = q.bottom
                    p["vy"] = 0
            if p["vy"] >= 0:  # فرود روی سر دوست
                for j, o in s.pl.items():
                    t = o["r"]
                    if j != i and not o["dead"] and r.colliderect(t) and old_bottom <= t.top + 3:
                        r.bottom, p["vy"], p["ground"], p["under"] = t.top, 0, True, j
            if p["ground"]: p["boost"] = False
            p["dx"] = r.x - old_x
            # خطرها و هیولاها
            dead = r.top > s.w.get("bottom", hj.ROWS * C) or any(r.colliderect((x * C + 6, FLOOR - 26, C - 12, 26)) for x in s.w["spikes"])
            dead = dead or any(r.colliderect((x * C + 4, FLOOR + C, 2 * C - 8, C)) for x in s.w["lava"])
            for k, q in s.w["blocks"]:
                kind = hj.ITEMS[k][3]
                if kind == "hurt" and r.colliderect(q.inflate(-8, -8)): dead = True
                elif kind == "spring" and p["vy"] >= 0 and r.colliderect(q): p["vy"] = -18
                elif kind == "check" and r.colliderect(q) and q.x != s.spawn: s.spawn, s.sy = q.x, q.bottom
            if s.w["tunnels"] and not p["done"]:
                gate = s.w["tunnels"][0]
                if p["tun"] is None and r.x >= gate:
                    p["tun"] = s.ids.index(i); r.topleft = (s.w["runs"][p["tun"]][0] + 5, FLOOR - 34); p["under"] = None
                elif p["tun"] is not None and r.x >= s.w["runs"][p["tun"]][1]:
                    p["tun"], p["done"] = None, True; r.topleft = (gate + 2 * C, FLOOR - 34)
            for f in s.w["foes"][:]:
                e = pg.Rect(f["x"], f["y"], C, C)
                if r.colliderect(e.inflate(-8, -8)):
                    if p["vy"] > 0 and r.bottom < e.centery + 12 and f["k"] != "ghost":
                        if not f["cool"]:
                            f["hp"] -= 1; f["cool"] = 30
                            if not f["hp"]: s.w["foes"].remove(f)
                        p["vy"] = -10
                    elif not f["cool"]: dead = True
            b = s.w["boss"]
            if b:
                e = pg.Rect(b["x"], b["y"], 120, 130)
                if r.colliderect(e.inflate(-16, -4)):
                    if p["vy"] > 0 and r.bottom < e.top + 45:
                        if not b["cool"]: b["hp"] -= 1; b["cool"] = 90
                        p["vy"] = -14
                    elif not b["cool"]: dead = True
                    if b["hp"] <= 0: s.w["boss"] = None; s.say("غول شکست خورد!")
            dead = dead or any(r.collidepoint(q[0], q[1]) for q in s.fire)
            if dead:
                p["lives"] -= 1
                if not p["lives"]:
                    s.restart(); s.say("جان یک نفر تمام شد! همه از اول"); return
                p["dead"], p["under"] = 60, None
        s.tick += 1
        live = [p["r"] for p in s.pl.values() if not p["dead"]]
        def nearest(x): return min(live, key=lambda r: abs(r.x - x), default=None)
        for f in s.w["foes"]:
            f["cool"] = max(0, f["cool"] - 1)
            k, near = f["k"], nearest(f["x"])
            if k == "ghost":
                if near and abs(near.x - f["x"]) < 220:
                    f["x"] += (near.x > f["x"]) - (near.x < f["x"]); f["y"] += (near.y > f["y"]) - (near.y < f["y"])
                continue
            if k == "bat": f["y"] = f["base"] - 60 + round(math.sin(s.tick / 30) * 60)
            if k == "frog": f["y"] = f["base"] - round(abs(math.sin(s.tick / 30)) * 90)
            step = f["v"] // (2 if k == "golem" else 1)
            if k in ("enemy", "golem"):
                ahead = pg.Rect(f["x"] + step, f["y"], C, C)
                foot = pg.Rect(ahead.right if step > 0 else ahead.left, ahead.bottom + 2, 1, 1)
                if ahead.collidelist(solids) >= 0 or foot.collidelist(solids) < 0 or not f["lo"] <= ahead.x <= f["hi"] - C:
                    f["v"] = -f["v"]; continue
            f["x"] += step
            if k not in ("enemy", "golem") and not f["lo"] < f["x"] < f["hi"] - C: f["v"] = -f["v"]
        b = s.w["boss"]
        if b:
            b["cool"] = max(0, b["cool"] - 1); b["t"] += 1
            near = nearest(b["x"])
            if b["k"] == "golem":  # می‌پرد و با فرودش موج می‌فرستد
                b["x"] += b["v"]
                ph = b["t"] % 200
                b["y"] = FLOOR - 130 - (round(math.sin((ph - 160) / 40 * math.pi) * 150) if ph > 160 else 0)
                if ph == 0: s.fire += [[b["x"], FLOOR - 12, -6, 0], [b["x"] + 120, FLOOR - 12, 6, 0]]
            elif b["k"] == "ghost":  # دنبال می‌کند و گلوله می‌زند
                if near: b["x"] += (near.x > b["x"]) - (near.x < b["x"])
                if near and b["t"] % 100 == 0:
                    dx, dy = near.x - b["x"] - 60, near.y - FLOOR + 65
                    d = math.hypot(dx, dy) or 1
                    s.fire.append([b["x"] + 60, FLOOR - 65, dx / d * 5, dy / d * 5])
            else:  # خفاش: بالا پرواز می‌کند، آتش می‌ریزد و گاهی پایین می‌آید
                b["x"] += b["v"] * 2
                low = b["t"] % 300 > 180
                b["y"] += 4 if low and b["y"] < FLOOR - 130 else -4 if not low and b["y"] > 120 else 0
                if not low and b["t"] % 50 == 0: s.fire.append([b["x"] + 60, b["y"] + 130, 0, 6])
            if not 6 * C < b["x"] < 34 * C: b["v"] = -b["v"]; b["x"] += b["v"] * 2
        for q in s.fire: q[0] += q[2]; q[1] += q[3]
        s.fire = [q for q in s.fire if 0 < q[0] < s.w["length"] and q[1] < 14 * C]
        for cx in s.w["checks"]:  # ذخیره‌گاه وقتی همه رسیده باشند
            if cx > s.spawn and all(p["tun"] is None and p["r"].x >= cx for p in s.pl.values()):
                s.spawn = cx; s.say("ذخیره‌گاه گروه")
        goal = s.w["goal"]
        def there(p): return p["r"].colliderect(goal) if s.custom else p["r"].x >= goal
        if goal and not s.w["boss"] and all(not p["dead"] and p["tun"] is None and there(p) for p in s.pl.values()):
            s.won = True; s.say("آفرین! گروه برد")

    def state(s):
        return dict(custom=bool(s.custom), left=s.left // 60 if s.limit else -1, seed=s.seed, n=len(s.ids), spawn=s.spawn, open=s.open, msg=s.msg,
                    level=s.level, names={str(k): v for k, v in s.names.items()}, fire=[q[:2] for q in s.fire],
                    boss=s.w["boss"] and [s.w["boss"][k] for k in ("k", "x", "y", "hp", "cool")],
                    foes=[[f["k"], f["x"], f["y"]] for f in s.w["foes"]],
                    pl={str(i): [p["r"].x, p["r"].y, p["face"], p["lives"], p["dead"]] for i, p in s.pl.items()})

# ---------- شبکه ----------
def send(sock, obj): sock.sendall((json.dumps(obj) + "\n").encode())

def reader(sock, got, gone):
    try:
        with sock.makefile("r", encoding="utf-8") as fh:
            for line in fh: got(json.loads(line))
    except (OSError, ValueError): pass
    gone()

class Host:
    def __init__(s):
        s.me, s.socks, s.inputs, s.sim, s.next, s.tick = 0, {}, {0: (0, 0, 0)}, None, 1, 0
        s.srv = socket.create_server(("0.0.0.0", PORT))
        threading.Thread(target=s.accept, daemon=True).start()
        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try: u.connect(("8.8.8.8", 80)); s.ip = u.getsockname()[0]
        except OSError: s.ip = "?"
        u.close()
        s.view, s.chat, s.count, s.names = {}, [], 0, {}
        s.menu, s.limit, s.map, s.sent = False, 0, None, {}

    def say(s, text, i=0):
        if str(text).strip(): s.count += 1; s.chat = (s.chat + [[s.count, i, str(text).strip()[:60]]])[-20:]

    def close(s):
        for c in [s.srv, *s.socks.values()]:
            try: c.shutdown(socket.SHUT_RDWR)
            except OSError: pass
            c.close()

    def choose(s, lv):
        if len(s.inputs) < max(2, lv.get("players", 2) if lv else 2): return
        if not s.sim: s.sim = Sim(sorted(s.inputs))
        elif s.sim.won and not s.sim.custom: s.sim.level += 1
        s.sim.custom, s.sim.limit, s.sim.msg, s.sim.timer, s.menu = lv, s.limit, "", 0, False
        s.sim.new()

    def accept(s):
        while True:
            try: c, _ = s.srv.accept()
            except OSError: return
            if s.sim or len(s.inputs) >= MAX: c.close(); continue
            c.settimeout(10)
            c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            i, s.next = s.next, s.next + 1
            s.inputs[i] = (0, 0, 0); s.socks[i] = c
            def got(m, i=i):
                if isinstance(m, dict):
                    if "name" in m: s.names[i] = str(m["name"])[:12]
                    else: s.say(m.get("chat", ""), i)
                elif i in s.inputs and isinstance(m, list) and len(m) == 3: s.inputs[i] = tuple(int(bool(v)) for v in m)
            def gone(i=i): s.inputs.pop(i, None); s.socks.pop(i, None)
            threading.Thread(target=reader, args=(c, got, gone), daemon=True).start()

    def update(s, mine, keys):
        s.inputs[0] = mine
        inputs = dict(s.inputs)
        if s.sim and set(s.sim.ids) != set(inputs):  # کسی قطع شد: مرحله برای تعداد جدید
            if len(inputs) < 2: s.sim = None
            else: s.sim.ids = sorted(inputs); s.sim.restart()
        if pg.KSCAN_L in keys:  # محدودیت زمان
            times = [0, 60, 120, 180, 300]
            s.limit = times[(times.index(s.limit) + 1) % 5]
            if s.sim: s.sim.limit, s.sim.left = s.limit, s.limit * 60
        if pg.KSCAN_M in keys: s.menu = not s.menu
        if s.sim:
            if pg.KSCAN_N in keys: s.sim.new()
            if pg.KSCAN_R in keys: s.sim.restart()
            s.sim.names = s.names
            s.sim.step(inputs)
        s.view = s.sim.state() if s.sim else dict(lobby=len(inputs))
        s.view["limit"], s.map = s.limit, s.sim and s.sim.custom
        s.view["chat"] = s.chat
        s.view["names"] = {str(k): v for k, v in s.names.items()}
        s.tick += 1
        if s.tick % 2: return
        for i, c in list(s.socks.items()):
            out = dict(s.view, you=i)
            if s.map and s.sent.get(i) != s.sim.seed: out["map"], s.sent[i] = s.map, s.sim.seed
            try: send(c, out)
            except OSError: s.socks.pop(i, None); s.inputs.pop(i, None); c.close()

class Client:
    def __init__(s, ip):
        s.sock = socket.create_connection((ip, PORT), timeout=8)
        s.sock.settimeout(None)
        s.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        s.view, s.me, s.lost, s.map = {}, None, False, None
        def got(m):
            if "map" in m: s.map = m["map"]
            s.view, s.me = m, m["you"]
        def gone(): s.lost = True
        threading.Thread(target=reader, args=(s.sock, got, gone), daemon=True).start()

    def close(s): s.sock.close()

    def say(s, text):
        try: send(s.sock, {"chat": text})
        except OSError: s.lost = True

    def update(s, mine, keys):
        try: send(s.sock, mine)
        except OSError: s.lost = True

# ---------- نمایش ----------
cache = {}
def draw(net):
    v = net.view
    hj.screen.blit(hj.background("sky"), (0, 0))
    if "seed" not in v:
        count = v.get("lobby", 1)
        hj.text(f"بازیکن‌ها: {count} / {MAX}", (W // 2, 250), 36)
        if isinstance(net, Host):
            hj.text(f"IP: {net.ip}   Port: {PORT}", (W // 2, 320), 26)
            hj.text("مرحله را انتخاب کن (حداقل دو نفر)", (W // 2, 390), 24)
        else: hj.text("منتظر شروع میزبان... (اگر بازی شروع شده باشد نمی‌توان وارد شد)", (W // 2, 320), 24)
        return
    key = (v["seed"], v["n"], v["level"], v["custom"])
    if key not in cache: cache.clear(); cache[key] = custom_world(net.map) if v["custom"] else world(*key[:3])
    w, me = cache[key], v["pl"].get(str(net.me))
    if not me: return
    cam = max(0, min(me[0] - W // 2, w["length"] - W))
    camy = max(w["top"], min(me[1] - 340, w["bottom"] - hj.ROWS * C)) if v["custom"] else 0
    oy = hj.TOP - camy
    def item(kind, x, y, wd=C, ht=C, on=False):
        if -wd < x - cam < W: hj.draw_item(kind, pg.Rect(x - cam, y + oy, wd, ht), on)
    for x, row in w["ground"]: item("grass", x * C, row * C, C, (14 - row) * C)
    for x in w["lava"]: item("lava", x * C, FLOOR + C, 2 * C, C)
    for x in w["spikes"]: item("spike", x * C, FLOOR - C)
    for d, o in zip(w["doors"], v["open"]):
        q = d["rect"].move(-cam, oy)
        if (d["kind"] == "bridge") == o:
            pg.draw.rect(hj.screen, (235, 120, 80) if d["kind"] != "hold" else (150, 110, 220), q)
        for b in d["buttons"]:
            pg.draw.rect(hj.screen, hj.GREEN if o else hj.PINK, b.move(-cam, oy))
    for x in w["checks"]: item("check", x, FLOOR - 2 * C, C, 2 * C, v["spawn"] >= x)
    if not v["custom"]: item("flag", w["goal"], FLOOR - 2 * C, C, 2 * C)
    elif w["goal"]: item("flag", w["goal"].x, w["goal"].y, C, 2 * C)
    for k, q in w["blocks"]: item(k, q.x, q.y, q.w, q.h)
    for q in w["ceil"]: pg.draw.rect(hj.screen, (110, 85, 80), q.move(-cam, oy))
    for x in w["tunnels"]: hj.text("▼ تونل‌ها", (x - cam, FLOOR + oy - 100), 22)
    if v["left"] >= 0: hj.text(f"زمان {v['left'] // 60}:{v['left'] % 60:02}", (W // 2, 30), 28, hj.PINK)
    for kind, x, y in v["foes"]: item(kind, x, y)
    if v["boss"]:
        kind, x, y, hp, cool = v["boss"]
        if cool % 10 < 5: item(kind, x, y, 120, 130, True)
        hj.text(f"غول ♥ {hp}", (W // 2, 70), 30, hj.PINK)
    for x, y in v["fire"]: pg.draw.circle(hj.screen, hj.ORANGE, (x - cam, y + oy), 10)
    for i, (x, y, face, lives, dead) in v["pl"].items():
        if dead: continue
        r = pg.Rect(x - cam, y + oy, 30, 34)
        hj.hero(r, face, COLORS[int(i) % len(COLORS)])
        hj.text(v["names"].get(i, ""), (r.centerx, r.top - 34), 16)
        if int(i) == net.me: pg.draw.circle(hj.screen, hj.YELLOW, (r.centerx, r.top - 20), 6)
    for k, (i, p) in enumerate(v["pl"].items()):
        pg.draw.circle(hj.screen, COLORS[int(i) % len(COLORS)], (30 + k * 90, 30), 14)
        hj.text(f"♥ {p[3]}", (68 + k * 90, 30), 22)
    hj.text(f"مرحله {v['level']}", (W - 80, 30), 24)
    if v["msg"]: hj.text(v["msg"], (W // 2, 140), 36, hj.PINK)

seen, hidden, boxes = {}, set(), []
def draw_chat(v, typing, history):
    boxes.clear()
    now, lines = time.time(), []
    for num, i, m in v.get("chat", []):
        age = now - seen.setdefault(num, now)
        if history or (age < 6 and num not in hidden):
            name = v.get("names", {}).get(str(i), str(i + 1))
            lines.append((num, f"{name}: {m}", 255 if history else int(255 * min(1, (6 - age) / 2))))
    y = 580 - 28 * len(lines[-14:])
    for num, line, alpha in lines[-14:]:
        box = pg.Surface((470, 26), pg.SRCALPHA)
        box.fill((255, 255, 255, 220))
        real, hj.screen = hj.screen, box
        hj.text(line, (8, 1), 17, hj.INK, False)
        if not history: hj.text("×", (455, 12), 24, hj.PINK)
        hj.screen = real
        box.set_alpha(alpha); hj.screen.blit(box, (10, y))
        if not history: boxes.append((pg.Rect(445, y, 35, 26), num))
        y += 28
    if typing is not None:
        pg.draw.rect(hj.screen, hj.WHITE, (250, 100, 600, 40), border_radius=8)
        hj.text("> " + typing + "_", (550, 120), 20)
    pg.draw.rect(hj.screen, hj.BLUE, (W // 2 - 90, 625, 180, 40), border_radius=10)
    hj.text("تاریخچه‌ی پیام‌ها", (W // 2, 645), 16, hj.WHITE)

options = []
def draw_menu(net):
    options.clear()
    if not isinstance(net, Host): return
    if not (net.menu or not net.sim or (net.sim.won and not net.sim.timer)): return
    mine = [l for l in hj.user_levels() if l.get("players", 1) > 1]
    hj.text(f"L: زمان = {str(net.limit) + ' ثانیه' if net.limit else 'بدون محدودیت'}    M: منوی مرحله‌ها", (W // 2, 430), 20)
    for k, lv in enumerate([None] + mine[-7:]):
        r = pg.Rect(60 + k % 4 * 250, 460 + k // 4 * 55, 230, 45)
        ok = len(net.inputs) >= (lv["players"] if lv else 2)
        pg.draw.rect(hj.screen, hj.GREEN if ok else (165, 170, 185), r, border_radius=10)
        hj.text(f"{lv['name']} ({lv['players']} نفره)" if lv else "مرحله رندوم", r.center, 18, hj.WHITE)
        options.append((r, lv))

pads = []
def pad(rect, label, code, color=hj.BLUE, size=20):
    r = pg.Rect(rect)
    pg.draw.rect(hj.screen, color, r, border_radius=12); hj.text(label, r.center, size, hj.WHITE)
    pads.append((r, code))

def draw_pads(net, typing):
    pads.clear()
    pad((10, 60, 90, 40), "خروج", "exit", hj.PINK)
    if net is None:
        pad((250, 420, 280, 90), "میزبان می‌شم", pg.KSCAN_H, hj.GREEN, 30)
        pad((570, 420, 280, 90), "پیوستن", pg.KSCAN_J, hj.ORANGE, 30)
        return
    pad((W - 100, 60, 90, 40), "چت", "chat", hj.GREEN)
    if typing is not None:
        pad((860, 100, 90, 40), "ارسال", "send", hj.GREEN); pad((960, 100, 90, 40), "لغو", "cancel", hj.PINK)
    if isinstance(net, Host):
        for k, (label, code) in enumerate((("زمان", pg.KSCAN_L), ("مرحله‌ها", pg.KSCAN_M), ("از اول", pg.KSCAN_R), ("مرحله جدید", pg.KSCAN_N))):
            pad((110 + k * 115, 60, 110, 40), label, code, hj.ORANGE, 17)
    pad((15, 592, 115, 70), "◀", None); pad((145, 592, 115, 70), "▶", None); pad((960, 560, 125, 100), "پرش", None)

def main():
    net, error, typing, history = None, "", None, False
    name = simpledialog.askstring("Name", "اسم تو:", parent=hj.root) or "بازیکن"
    pg.key.stop_text_input()
    while True:
        keys = set()
        for e in pg.event.get():
            mobile.track(e)
            code = next((c for r, c in pads if e.type == pg.MOUSEBUTTONDOWN and r.collidepoint(e.pos)), None)
            if code == "chat": typing = ""; pg.key.start_text_input()
            elif code == "send" and net: net.say(typing or ""); typing = None; pg.key.stop_text_input()
            elif code == "cancel": typing = None; pg.key.stop_text_input()
            elif isinstance(code, int): keys.add(code)
            if code == "exit" or e.type == pg.QUIT or (e.type == pg.KEYDOWN and e.key in (pg.K_ESCAPE, pg.K_AC_BACK) and typing is None):
                if net: net.close()
                return
            if e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
                if pg.Rect(W // 2 - 90, 625, 180, 40).collidepoint(e.pos): history = not history
                for r, lv in options:
                    if r.collidepoint(e.pos): net.choose(lv); break
                for box, num in boxes:
                    if box.collidepoint(e.pos): hidden.add(num)
            if typing is not None:  # در حال نوشتن پیام
                if e.type == pg.TEXTINPUT: typing = (typing + e.text)[:60]
                elif e.type == pg.KEYDOWN:
                    if e.key == pg.K_BACKSPACE: typing = typing[:-1]
                    elif e.key == pg.K_ESCAPE: typing = None
                    elif e.key in (pg.K_RETURN, pg.K_KP_ENTER): net.say(typing); typing, history = None, False
            elif e.type == pg.KEYDOWN:
                if e.key == pg.K_TAB and net: typing = ""; pg.key.start_text_input()
                else: keys.add(e.scancode)
        if net is None:
            try:
                if pg.KSCAN_H in keys: net = Host(); net.names[0] = name[:12]
                elif pg.KSCAN_J in keys:
                    ip = simpledialog.askstring("Join", "IP میزبان:", parent=hj.root)
                    if ip: net = Client(ip.strip()); send(net.sock, {"name": name})
            except OSError: error = "اتصال برقرار نشد"
            hj.screen.blit(hj.background("menu"), (0, 0))
            hj.text("H = میزبان شدن        J = پیوستن", (W // 2, 300), 32)
            hj.text(error, (W // 2, 380), 24, hj.PINK)
            hj.text("Esc: برگشت", (W // 2, 450), 20)
        else:
            k = pg.key.get_pressed()
            mine = (int(k[pg.K_LEFT] or k[pg.K_a]), int(k[pg.K_RIGHT] or k[pg.K_d]),
                    int(k[pg.K_SPACE] or k[pg.K_UP] or k[pg.K_w]))
            mine = (mine[0] | mobile.held((15, 592, 115, 70)), mine[1] | mobile.held((145, 592, 115, 70)), mine[2] | mobile.held((960, 560, 125, 100)))
            if typing is not None: mine = (0, 0, 0)
            net.update(mine, keys)
            draw(net)
            draw_menu(net)
            draw_chat(net.view, typing, history)
            if getattr(net, "lost", False): net, error, typing = None, "ارتباط با میزبان قطع شد", None
        draw_pads(net, typing)
        pg.display.flip()
        hj.clock.tick(60)

if __name__ == "__main__":
    main()
    pg.quit()
