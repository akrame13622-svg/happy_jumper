"""لمس چندانگشتی و پنجره‌های داخل بازی (جایگزین tkinter روی گوشی)"""
import os, sys, types
import pygame as pg
TOUCH = "ANDROID_ARGUMENT" in os.environ or "HJ_TOUCH" in os.environ
fingers, ui = {}, {}

def track(e):
    if e.type in (pg.FINGERDOWN, pg.FINGERMOTION): fingers[e.finger_id] = (e.x * 1100, e.y * 670)
    elif e.type == pg.FINGERUP: fingers.pop(e.finger_id, None)

def held(rect):
    r = pg.Rect(rect)
    return any(r.collidepoint(p) for p in fingers.values()) or (pg.mouse.get_pressed()[0] and r.collidepoint(pg.mouse.get_pos()))

def dialog(msg, buttons, value=None):
    screen, text = pg.display.get_surface(), ui["text"]
    back, clock = screen.copy(), pg.time.Clock()
    if value is not None: pg.key.start_text_input()
    while True:
        screen.blit(back, (0, 0))
        pg.draw.rect(screen, (255, 255, 255), (200, 20, 700, 270), border_radius=20)
        pg.draw.rect(screen, (70, 170, 240), (200, 20, 700, 270), 5, border_radius=20)
        for k, line in enumerate(str(msg).split("\n")): text(line, (550, 60 + k * 30), 22)
        if value is not None: text(value + "_", (550, 140), 30)
        rects = []
        for k, (label, result) in enumerate(buttons):
            r = pg.Rect(550 - len(buttons) * 90 + k * 180, 200, 160, 60)
            pg.draw.rect(screen, (70, 170, 240), r, border_radius=14); text(label, r.center, 22, (255, 255, 255))
            rects.append((r, result))
        done = []
        for e in pg.event.get():
            if e.type == pg.MOUSEBUTTONDOWN: done += [res for r, res in rects if r.collidepoint(e.pos)]
            elif value is not None and e.type == pg.TEXTINPUT: value = (value + e.text)[:40]
            elif e.type == pg.KEYDOWN and e.key == pg.K_BACKSPACE and value: value = value[:-1]
            elif e.type == pg.KEYDOWN and e.key == pg.K_RETURN: done.append(buttons[0][1])
        if done:
            fingers.clear()
            return value if done[0] == "ok" else done[0]
        pg.display.flip(); clock.tick(30)

def askstring(title, prompt, initialvalue="", **k):
    return dialog(prompt, [("تأیید", "ok"), ("لغو", None)], initialvalue or "")

def askinteger(title, prompt, minvalue=1, maxvalue=7, **k):
    n = minvalue
    while True:
        r = dialog(f"{prompt}\n{n}", [("−", -1), ("+", 1), ("تأیید", "go"), ("لغو", None)])
        if r == "go": return n
        if r is None: return None
        n = max(minvalue, min(maxvalue, n + r))

yesno = [("بله", True), ("خیر", False)]
simpledialog = types.SimpleNamespace(askstring=askstring, askinteger=askinteger)
messagebox = types.SimpleNamespace(
    askyesno=lambda t, m: dialog(m, yesno), askyesnocancel=lambda t, m: dialog(m, yesno + [("لغو", None)]),
    showinfo=lambda t, m: dialog(m, [("باشه", True)]), showerror=lambda t, m: dialog(m, [("باشه", True)]))
def unavailable(**k):
    dialog("انتخاب فایل در نسخه‌ی گوشی نیست", [("باشه", True)]); return ""
filedialog = types.SimpleNamespace(askopenfilename=unavailable, asksaveasfilename=unavailable)
tk = types.SimpleNamespace(Tk=lambda: types.SimpleNamespace(withdraw=lambda: None, attributes=lambda *a: None))
