from __future__ import annotations

import ctypes
from ctypes import wintypes
from collections import deque
import math
import random
import re
import sys
import threading
import time

from botwithus.api import (BotScript, EntityDefs, SceneObjects, Skill, Tile,
                           StopRequested, component_click, item_name, script_manifest)
from botwithus.api.interact import interact
from botwithus.api.banking import TransferAmount, WithdrawMode
from botwithus.core.walk import moves_mask

from botwithus.api import ComponentQuery, Lodestone, Npcs

BANKS = ("Mark Bank", "War's Retreat", "House Teleport", "Archaeology Journal Teleport",
         "Burthorpe Lodestone Teleport")
TIPS = (
    ("Open a local bank and click Mark bank.", "Choose a clear walking route back to work."),
    ("Place War's Retreat Teleport on a visible action bar.", "Unlock the teleport before using this route."),
    ("Place House Teleport on a visible action bar.", "Uses Outside. A full bank must be near your portal."),
    ("Place the Archaeology journal on a visible action bar.", "Carry the journal in your backpack or equip it."),
    ("Unlock the Burthorpe lodestone.", "Uses the bank chest. No action bar required."),
)
LANDINGS = {1:(Tile(3295,10130,0),16), 3:(Tile(3340,3375,0),40), 4:(Tile(2899,3544,0),18)}
RETURN_MOVES = moves_mask(4,5,7,8,9,10,11,12)  # allow lodestones on the way back

ON_FOOT = moves_mask(*range(4, 13))
HZ_MAX_STEP_S = 5.0


def distance(a, b):
    return max(abs(a.x-b.x), abs(a.y-b.y)) if a.plane == b.plane else 99999


def name_of(item):
    return (item_name(item.item_id) or "").casefold().strip()


TITLE = 'Panda-Woodcutting-v2Python'
CATEGORY = 'Woodcutting'
SKILL = Skill.WOODCUTTING
DESCRIPTION = 'Cut trees at a chosen grove with wood box support and selectable banking.'

from botwithus.api.banking import BACKPACK_COMPONENT, COMPONENT_REFS
TREES = (
    ("Tree", 1, ("logs",), ("tree", "dead", "evergreen", "dying")),
    ("Achey", 1, ("achey tree logs", "achey logs"), ("achey",)),
    ("Oak", 10, ("oak logs",), ("oak",)),
    ("Willow", 20, ("willow logs",), ("willow",)),
    ("Teak", 30, ("teak logs",), ("teak",)),
    ("Maple", 40, ("maple logs",), ("maple",)),
    ("Hollow", 45, ("bark",), ("hollow",)),
    ("Acadia", 50, ("acadia logs",), ("acadia",)),
    ("Arctic pine", 54, ("arctic pine logs",), ("arctic pine",)),
    ("Eucalyptus", 58, ("eucalyptus logs",), ("eucalyptus",)),
    ("Mahogany", 60, ("mahogany logs",), ("mahogany",)),
    ("Yew", 70, ("yew logs",), ("yew",)),
    ("Blisterwood", 76, ("blisterwood logs",), ("blisterwood",)),
    ("Magic", 80, ("magic logs",), ("magic",)),
    ("Cursed magic", 82, ("cursed magic logs",), ("cursed magic",)),
    ("Elder", 90, ("elder logs",), ("elder",)),
    ("Bamboo", 90, ("bamboo",), ("bamboo",)),
    ("Golden bamboo", 96, ("golden bamboo",), ("golden bamboo",)),
    ("Eternal magic", 100, ("eternal magic logs",), ("eternal magic",)),
)
TREES += (("Choking ivy", 68, (), ("choking ivy", "ivy")),
          ("Petrified roots", 65, ("petrified roots",), ("petrified root",)))
WOOD_BOXES = tuple(("%s wood box" % tier).strip() for tier in (
    "", "oak", "willow", "teak", "maple", "acadia", "mahogany", "yew", "magic",
    "elder", "eternal magic"))

TREES = sorted(TREES,key=lambda row:row[1])
METHODS = [f"{r[0]} · Level {r[1]}" for r in TREES]
PLACES = (
    ('Draynor Village', (3105, 3250, 0), ('Tree', 'Oak', 'Willow')),
    ('Lumbridge', (3222, 3218, 0), ('Tree', 'Oak', 'Willow', 'Yew')),
    ("Seers' Village", (2725, 3485, 0), ('Tree', 'Oak', 'Willow', 'Maple', 'Yew')),
    ('Catherby', (2808, 3440, 0), ('Tree', 'Oak', 'Willow', 'Yew')),
    ('Karamja', (2899, 3153, 0), ('Teak', 'Mahogany')),
    ('Menaphos Imperial District', (3186, 2719, 0), ('Acadia',)),
    ('Daemonheim Island (30 Dung)', (3500, 3625, 0), ('Willow', 'Maple')),
    ('South of Cairn Isle', (2779, 2948, 0), ('Mahogany',)),
    ("Crwys (Plague's End)", (2246, 3361, 0), ('Magic',)),
    ("Dalia's nursery (grown)", (4197, 3200, 0), ('Eternal magic',)),
    ('Ivy wall on site', None, ('Choking ivy',)),
    ('Fenmoor on site', None, ('Petrified roots',)),
)
LOCATIONS = ("Current spot · all methods",)+tuple(row[0] for row in PLACES)


def choices_for(place):
    return [i for i,row in enumerate(TREES) if not place or row[0] in PLACES[place-1][2]]


OPTION = "Mark bank"
HINT = "Open a nearby bank and mark it for return trips."


def colour(hexcode):
    return int.from_bytes(bytes.fromhex(hexcode), "little")


WIDTH, HEIGHT = 460, 710
BG, TEXT, MUTED, CARD, ACTIVE, GREEN, GOLD = map(
    colour, ("101A23", "EFF6FA", "B5C9D4", "1D2D3C", "19494B", "75E3C3", "FFD184"))
TOGGLE_RECT = (18, 409, 442, 450)


def hz_lognormal(median: float, sigma: float, low: float, high: float, rng=random) -> float:
    """Right-skewed like human timings: most values near the median, a few far above it."""
    return min(max(median * math.exp(rng.gauss(0.0, sigma)), low), high)

class Persona:
    """How this session's player behaves. Drawn again for every session."""

    def __init__(self, **values) -> None:
        self.speed = 1.0                # every delay is this much longer (>1) or shorter
        self.sigma = 0.10               # spread of the delays (log scale)
        self.outlier_p = 0.008          # chance that a delay of 0.3 s or more is a long, distracted one
        self.outlier_x = 3.0            # how long such a delay can get, times normal
        self.fatigue_h = 0.02           # slower by this much per hour of the session (up to 22%)
        self.react_s = 0.9              # median time to notice something (full backpack, low health)
        self.react_sigma = 0.5
        self.micro_gap_s = 240.0        # median time between micro-pauses
        self.micro_len_s = 8.0          # median length of one
        self.long_pause_p = 0.08        # chance that a pause is a long one (40-150 s)
        for key, value in values.items():
            setattr(self, key, value)
class Humanizer:
    """Space actions and short rests independently per session."""

    def __init__(self, rng=None) -> None:
        self.rng = rng or random
        self.enabled = False
        self.safe = False
        self.persona = Persona()
        self.session_s = 0.0
        self.micro_in: float | None = None
        self.micro_until = 0.0            # monotonic end of the pause in progress
        self.recent: deque = deque(maxlen=60)
        self.stats = {"shaped": 0, "outliers": 0, "lags": 0, "lag_total": 0.0, "pauses": 0, "pause_total": 0.0,
                      "radius": 0, "breaks": 0}
        self.last = {"factor": 1.0, "outlier": None, "lag": None, "pause": None, "break": None}

    @property
    def active(self) -> bool:
        return self.enabled

    def fatigue(self) -> float:
        return 1.0 + min(0.22, self.persona.fatigue_h * self.session_s / 3600.0)

    def factor(self, pct: float = 0.05, value: float | None = None) -> float:
        """One delay multiplier: log-normal noise x persona speed x tiredness, rarely a long one.
        ``value`` is unused (the callers mix seconds and milliseconds): a long delay is at most x3."""
        p = self.persona
        sigma = max(p.sigma, 0.58 * pct)
        f = math.exp(self.rng.gauss(0.0, sigma)) * p.speed * self.fatigue()
        if not self.safe and self.rng.random() < p.outlier_p:
            extra = self.rng.uniform(1.5, p.outlier_x)
            if extra > f:
                f = extra
                self.stats["outliers"] += 1
                self.last["outlier"] = (round(f, 2), time.time())
        f = min(max(f, 0.6), 3.0)
        self.stats["shaped"] += 1
        self.last["factor"] = f
        self.recent.append(f)
        return f

    def _micro_gap(self) -> float:
        return hz_lognormal(self.persona.micro_gap_s, 0.55, 45.0, 1500.0, self.rng)

    def micro_tick(self, playing: bool, dt: float) -> float:
        """Seconds of a micro-pause that is due now, else 0. Counted in play time only."""
        if not self.enabled or self.safe or not playing:
            return 0.0
        if self.micro_in is None:
            self.micro_in = self._micro_gap()
        self.micro_in -= min(max(dt, 0.0), HZ_MAX_STEP_S)
        if self.micro_in > 0:
            return 0.0
        self.micro_in = self._micro_gap()
        p = self.persona
        if self.rng.random() < p.long_pause_p:
            length = self.rng.uniform(40.0, 150.0)
        else:
            length = hz_lognormal(p.micro_len_s, 0.6, 2.0, 35.0, self.rng)
        self.stats["pauses"] += 1
        self.stats["pause_total"] += length
        self.last["pause"] = (round(length, 1), time.time())
        return length


class ControlWindow:
    """A small always-on-top Windows window: Start/Pause and live statistics.

    Runs its own message loop on a separate thread. The button callbacks must only
    set flags. Closing the window counts as Stop.
    """

    _WM_DESTROY, _WM_CLOSE, _WM_SETFONT, _WM_COMMAND = 0x0002, 0x0010, 0x0030, 0x0111
    _WM_QUIT_SCRIPT = 0x8001              # private: close without calling on_stop
    _WM_PAINT, _WM_ERASEBKGND, _WM_LBUTTONUP = 0x000F, 0x0014, 0x0202

    def __init__(self, on_toggle, on_stop, choices, on_select, selected=-1) -> None:
        self.show_tasks = False
        self.task_page = 0
        self.choices = choices
        self.page = 0
        self.selected = selected
        self.on_select = on_select
        self.on_toggle = on_toggle
        self.on_stop = on_stop
        self.hwnd = None
        self.error: Exception | None = None
        self.data: dict = {}
        self.running = False
        self._ready = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def open(self) -> bool:
        if sys.platform != "win32":
            return False
        self._thread.start()
        self._ready.wait(3)
        return bool(self.hwnd)

    def update(self, data: dict, running: bool) -> None:
        if not self.hwnd or (data == self.data and running == self.running):
            return
        self.data, self.running = data, running
        self._user32.PostMessageW(self.hwnd,0x8002,0,0)
        self._user32.InvalidateRect(self.hwnd, None, False)

    def close(self) -> None:
        if self.hwnd:
            self._user32.PostMessageW(self.hwnd, self._WM_QUIT_SCRIPT, 0, 0)
            self._thread.join(2)

    def _run(self) -> None:
        try:
            self._build_and_pump()
        except Exception as exc:          # reported by the script thread
            self.error = exc
        finally:
            self.hwnd = None
            self._ready.set()

    def _build_and_pump(self) -> None:
        user32 = self._user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
        lresult = wintypes.LPARAM
        wndproc_type = ctypes.WINFUNCTYPE(lresult, wintypes.HWND, wintypes.UINT,
                                          wintypes.WPARAM, wintypes.LPARAM)

        class WNDCLASSW(ctypes.Structure):
            _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", wndproc_type),
                        ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                        ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                        ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
                        ("lpszMenuName", wintypes.LPCWSTR),
                        ("lpszClassName", wintypes.LPCWSTR)]

        def declare(func, restype, *argtypes):
            func.restype, func.argtypes = restype, list(argtypes)

        class PAINTSTRUCT(ctypes.Structure):
            _fields_ = [("hdc", wintypes.HDC), ("fErase", wintypes.BOOL),
                        ("rcPaint", wintypes.RECT), ("fRestore", wintypes.BOOL),
                        ("fIncUpdate", wintypes.BOOL),
                        ("rgbReserved", ctypes.c_byte * 32)]

        handle, number, hdc = wintypes.HANDLE, ctypes.c_int, wintypes.HDC
        prect = ctypes.POINTER(wintypes.RECT)
        declare(kernel32.GetModuleHandleW, wintypes.HMODULE, wintypes.LPCWSTR)
        declare(gdi32.GetStockObject, handle, number)
        declare(gdi32.CreateSolidBrush, handle, wintypes.DWORD)
        declare(gdi32.CreateFontW, handle, number, number, number, number, number,
                *([wintypes.DWORD] * 8), wintypes.LPCWSTR)
        declare(gdi32.SelectObject, handle, hdc, handle)
        declare(gdi32.DeleteObject, wintypes.BOOL, handle)
        declare(gdi32.CreateCompatibleDC, hdc, hdc)
        declare(gdi32.CreateCompatibleBitmap, handle, hdc, number, number)
        declare(gdi32.DeleteDC, wintypes.BOOL, hdc)
        declare(gdi32.BitBlt, wintypes.BOOL, hdc, number, number, number, number,
                hdc, number, number, wintypes.DWORD)
        declare(gdi32.RoundRect, wintypes.BOOL, hdc, *([number] * 6))
        declare(gdi32.SetBkMode, number, hdc, number)
        declare(gdi32.SetTextColor, wintypes.DWORD, hdc, wintypes.DWORD)
        declare(user32.FillRect, number, hdc, prect, handle)
        declare(user32.DrawTextW, number, hdc, wintypes.LPCWSTR, number, prect,
                wintypes.UINT)
        declare(user32.BeginPaint, hdc, wintypes.HWND, ctypes.POINTER(PAINTSTRUCT))
        declare(user32.EndPaint, wintypes.BOOL, wintypes.HWND,
                ctypes.POINTER(PAINTSTRUCT))
        declare(user32.InvalidateRect, wintypes.BOOL, wintypes.HWND, prect,
                wintypes.BOOL)
        declare(user32.AdjustWindowRectEx, wintypes.BOOL, prect, wintypes.DWORD,
                wintypes.BOOL, wintypes.DWORD)
        declare(user32.LoadCursorW, wintypes.HANDLE, wintypes.HINSTANCE, ctypes.c_void_p)
        declare(user32.RegisterClassW, wintypes.ATOM, ctypes.POINTER(WNDCLASSW))
        declare(user32.UnregisterClassW, wintypes.BOOL, wintypes.LPCWSTR,
                wintypes.HINSTANCE)
        declare(user32.CreateWindowExW, wintypes.HWND, wintypes.DWORD, wintypes.LPCWSTR,
                wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int,
                ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU,
                wintypes.HINSTANCE, wintypes.LPVOID)
        declare(user32.DefWindowProcW, lresult, wintypes.HWND, wintypes.UINT,
                wintypes.WPARAM, wintypes.LPARAM)
        declare(user32.SendMessageW, lresult, wintypes.HWND, wintypes.UINT,
                wintypes.WPARAM, wintypes.LPARAM)
        declare(user32.PostMessageW, wintypes.BOOL, wintypes.HWND, wintypes.UINT,
                wintypes.WPARAM, wintypes.LPARAM)
        declare(user32.EnableWindow, wintypes.BOOL, wintypes.HWND, wintypes.BOOL)
        declare(user32.DestroyWindow, wintypes.BOOL, wintypes.HWND)
        declare(user32.PostQuitMessage, None, ctypes.c_int)
        declare(user32.GetMessageW, wintypes.BOOL, ctypes.POINTER(wintypes.MSG),
                wintypes.HWND, wintypes.UINT, wintypes.UINT)
        declare(user32.TranslateMessage, wintypes.BOOL, ctypes.POINTER(wintypes.MSG))
        declare(user32.DispatchMessageW, lresult, ctypes.POINTER(wintypes.MSG))

        fonts: dict[str, int] = {}

        def font_of(key):
            height, weight = {"small": (-12, 400), "label": (-11, 700),
                              "body": (-14, 400), "bold": (-14, 700),
                              "big": (-21, 700)}[key]
            if key not in fonts:       # 5 = ClearType
                fonts[key] = gdi32.CreateFontW(height, 0, 0, 0, weight, 0, 0, 0,
                                               1, 0, 0, 5, 0, "Segoe UI")
            return fonts[key]

        def box(dc, rect, colour, radius=10):
            brush = gdi32.CreateSolidBrush(colour)
            old_brush = gdi32.SelectObject(dc, brush)
            old_pen = gdi32.SelectObject(dc, gdi32.GetStockObject(8))    # no outline
            gdi32.RoundRect(dc, rect[0], rect[1], rect[2] + 1, rect[3] + 1,
                            radius, radius)
            gdi32.SelectObject(dc, old_brush)
            gdi32.SelectObject(dc, old_pen)
            gdi32.DeleteObject(brush)

        def text(dc, value, rect, font="body", colour=TEXT, align=0):
            old = gdi32.SelectObject(dc, font_of(font))
            gdi32.SetTextColor(dc, colour)
            # single line, vertically centred, no "&" handling, "..." when too long
            user32.DrawTextW(dc, value, -1, ctypes.byref(wintypes.RECT(*rect)),
                             align | 0x4 | 0x20 | 0x800 | 0x8000)
            gdi32.SelectObject(dc, old)
        def render(dc):
            data = self.data
            indices = choices_for(data.get("place",0))
            choices = [METHODS[i] for i in indices]
            background = gdi32.CreateSolidBrush(BG)
            user32.FillRect(dc, ctypes.byref(wintypes.RECT(0, 0, WIDTH, HEIGHT)), background)
            gdi32.DeleteObject(background)
            gdi32.SetBkMode(dc, 1)
            text(dc, TITLE, (18, 8, 320, 46), "big")
            rows = data.get("rows", ())
            tasks = self.show_tasks
            def button(left, right, y, label, active=True):
                rect = (left,y,right,y+32)
                box(dc, rect, ACTIVE if active else CARD)
                text(dc,label,rect,"body",GREEN if active else MUTED,1)
            button(328,442,11,"Methods" if tasks else f"Tasks ({len(rows)})")
            if tasks:
                focus = data.get("focus",0)
                pages = max(1,(len(rows)+3)//4)
                self.task_page = min(self.task_page,pages-1)
                text(dc,"TASK LIST   /   THIS SESSION",(20,42,320,63),"label",GREEN)
                text(dc,f"{self.task_page+1} / {pages}",(305,42,438,63),"label",MUTED,2)
                if not rows:
                    text(dc,"No tasks yet. Pick a method, then press Add task.",(20,108,440,165),"body",MUTED,1)
                for i,(name,goal) in enumerate(rows[self.task_page*4:self.task_page*4+4]):
                    k = i+self.task_page*4
                    top = 72+40*i
                    box(dc,(18,top,442,top+36),ACTIVE if k==focus else CARD)
                    text(dc,f"{k+1}. {name}",(28,top,434,top+19),"body",TEXT)
                    text(dc,goal,(28,top+18,434,top+35),"small",GREEN if k==0 else MUTED)
                for i,label in enumerate(("Prev","Up","Down","Remove","Next")):
                    button(18+i*86,98+i*86,237,label,i in (0,4) or data.get("editable",False))
                text(dc,data.get("task_note",""),(19,275,442,308),"body",GOLD)
            else:
                text(dc,"ACTIVE METHOD" if self.running else "SELECT METHOD",(20,42,320,63),"label",GREEN)
                text(dc,f"{self.page+1} / {(len(choices)+3)//4}",(305,42,438,63),"label",MUTED,2)
                for i, method in enumerate(choices[self.page*4:self.page*4+4]):
                    top = 72+40*i
                    selected = indices[i+self.page*4] == self.selected
                    box(dc, (18,top,442,top+35), ACTIVE if selected else CARD)
                    text(dc, "●" if selected else "○", (30,top,50,top+35), "bold", GREEN)
                    text(dc, method, (55,top,435,top+35), "body")
                for i,label in enumerate(("Previous",data.get("option",OPTION),"Next")):
                    button((18,129,337)[i],(123,331,442)[i],237,label,data.get("editable",True))
                text(dc, data.get("hint",HINT), (19,275,442,308), "body", GOLD)
            box(dc, (18, 316, 442, 397), CARD)
            text(dc, data.get("status", "Select a method and press Start"),
                 (29, 320, 433, 346), "bold", GREEN if self.running else GOLD)
            text(dc, data.get("detail", "Choose a method."),
                 (29, 345, 433, 368), "body", TEXT)
            text(dc, data.get("stats", ""), (29, 369, 433, 393), "body", MUTED)
            box(dc, TOGGLE_RECT, GOLD if self.running else GREEN)
            text(dc, "Pause" if self.running else data.get("button", "Start"),
                 TOGGLE_RECT, "bold", BG, 1)

            text(dc,data.get("priority","Task lists take priority over manual actions."),
                 (19,456,442,478),"bold",GOLD if rows else MUTED)
            text(dc,data.get("bank",""),(19,478,442,500),"body",TEXT)
            text(dc,data.get("storage",""),(19,500,442,522),"small",MUTED)
            editing = data.get("editable",True)
            if tasks:
                text(dc,data.get("progress",""),(20,531,287,564),"body",GREEN)
                button(292,442,531,data.get("clear","Clear list"),bool(rows) and not self.running)
            else:
                if data.get("adjust"):
                    for left,right,label in ((18,65,"−10"),(70,107,"−1"),(212,249,"+1"),(254,301,"+10")):
                        button(left,right,531,label,editing)
                    text(dc,data["adjust"],(108,531,211,564),"body",TEXT,1)
                else:
                    text(dc,data.get("draft",""),(19,531,300,564),"body",TEXT)
                button(309,442,531,"Add task",editing)

            text(dc,"BANK ROUTE",(18,567,300,585),"label",GREEN)
            mode = data.get("bank_mode",0)
            button(309,442,582,"Mark bank",editing and not mode)
            tips = TIPS[mode]
            for i,line in enumerate(tips):
                text(dc,line,(18,615+i*21,445,636+i*21),"body",GOLD if i==0 else MUTED)
            text(dc,"LOCATION",(18,666,118,693),"label",GREEN)

        def paint(hwnd):
            """Draw off screen first, then copy in one go (no flicker)."""
            info = PAINTSTRUCT()
            screen = user32.BeginPaint(hwnd, ctypes.byref(info))
            memory = gdi32.CreateCompatibleDC(screen)
            bitmap = gdi32.CreateCompatibleBitmap(screen, WIDTH, HEIGHT)
            old = gdi32.SelectObject(memory, bitmap)
            try:
                render(memory)
                gdi32.BitBlt(screen, 0, 0, WIDTH, HEIGHT, memory, 0, 0, 0x00CC0020)
            except Exception as exc:          # logged by the script thread
                self.error = exc
            finally:
                gdi32.SelectObject(memory, old)
                gdi32.DeleteObject(bitmap)
                gdi32.DeleteDC(memory)
                user32.EndPaint(hwnd, ctypes.byref(info))

        def inside(rect, x, y):
            return rect[0] <= x <= rect[2] and rect[1] <= y <= rect[3]

        def wndproc(hwnd, message, wparam, lparam):
            if message==0x8002:
                for ident,(combo,key) in self.combos.items():
                    user32.EnableWindow(combo,self.data.get("editable",True))
                    user32.SendMessageW(combo,0x14E,self.data.get(key,0),0)
                return 0
            if message==0x111 and wparam>>16==1 and (wparam&65535) in getattr(self,"combos",{}):
                combo,key = self.combos[wparam&65535]
                if self.data.get("editable",True):
                    self.on_select((key,user32.SendMessageW(combo,0x147,0,0)))
                return 0
            if message == self._WM_PAINT:
                paint(hwnd)
                return 0
            if message == self._WM_ERASEBKGND:
                return 1
            if message == self._WM_LBUTTONUP:
                choices = choices_for(self.data.get("place",0))
                x, y = lparam & 0xFFFF, (lparam >> 16) & 0xFFFF
                if inside((328,11,442,43),x,y):
                    self.show_tasks = not self.show_tasks
                    self.task_page = self.data.get("focus",0)//4
                elif inside(TOGGLE_RECT, x, y):
                    self.on_toggle()
                elif inside((309,582,442,614),x,y):
                    if self.data.get("editable",True) and not self.data.get("bank_mode"):
                        self.on_select("mark")
                elif self.show_tasks:
                    if 237<=y<=269:
                        for k,cmd in enumerate(("prev","up","down","remove","next")):
                            if 18+86*k<=x<=98+86*k:
                                if cmd in ("prev","next"):
                                    n = max(1,(len(self.data.get("rows",()))+3)//4)
                                    self.task_page = (self.task_page+(1 if cmd=="next" else -1))%n
                                else:
                                    self.on_select(cmd)
                    elif inside((292,531,442,563),x,y):
                        self.on_select("clear")
                    else:
                        for i in range(4):
                            if inside((18,72+40*i,442,108+40*i),x,y):
                                self.on_select(("focus",self.task_page*4+i))
                elif not self.running and 531<=y<=563:
                    if 309<=x<=442:
                        self.on_select("add")
                    elif self.data.get("adjust"):
                        for left,right,delta in ((18,65,-10),(70,107,-1),(212,249,1),(254,301,10)):
                            if left<=x<=right:
                                self.on_select(("quantity",delta))
                elif not self.running:
                    if 237 <= y <= 271:
                        if 18 <= x <= 123:
                            self.page = (self.page-1) % ((len(choices)+3)//4)
                        elif 337 <= x <= 442:
                            self.page = (self.page+1) % ((len(choices)+3)//4)
                        elif 129 <= x <= 331:
                            self.on_select(-1)
                    for i in range(4):
                        index = self.page*4+i
                        if index < len(choices) and inside((18,72+40*i,442,107+40*i),x,y):
                            self.on_select(choices[index])
                user32.InvalidateRect(hwnd,None,False)
                return 0
            elif message == self._WM_CLOSE:
                self.on_stop()
                user32.DestroyWindow(hwnd)
                return 0
            elif message == self._WM_QUIT_SCRIPT:
                user32.DestroyWindow(hwnd)
                return 0
            elif message == self._WM_DESTROY:
                user32.PostQuitMessage(0)
                return 0
            return user32.DefWindowProcW(hwnd, message, wparam, lparam)

        instance = kernel32.GetModuleHandleW(None)
        name = "SkillWindow%d" % id(self)
        wc = WNDCLASSW()
        wc.lpfnWndProc = self._proc = wndproc_type(wndproc)
        wc.hInstance = instance
        wc.hCursor = user32.LoadCursorW(None, 32512)       # arrow
        wc.lpszClassName = name
        if not user32.RegisterClassW(ctypes.byref(wc)):
            raise ctypes.WinError(ctypes.get_last_error())

        # title bar with close and minimise, visible, children not painted over
        style = 0x10CA0000 | 0x02000000
        outer = wintypes.RECT(0, 0, WIDTH, HEIGHT)
        user32.AdjustWindowRectEx(ctypes.byref(outer), style, False, 0x8)
        window = user32.CreateWindowExW(0x8, name, TITLE, style, 60, 8,
                                        outer.right - outer.left,
                                        outer.bottom - outer.top,
                                        None, None, instance, None)        # 0x8 = topmost
        if not window:
            raise ctypes.WinError(ctypes.get_last_error())
        self.combos = {}
        def dropdown(ident,key,labels,x,y,width):
            child = user32.CreateWindowExW(0,"COMBOBOX",None,0x50210003,x,y,width,255,
                                           window,ident,instance,None)
            if not child:
                raise ctypes.WinError(ctypes.get_last_error())
            self.combos[ident] = child,key
            user32.SendMessageW(child,0x30,font_of("body"),1)
            for label in labels:
                buf = ctypes.create_unicode_buffer(label)
                user32.SendMessageW(child,0x143,0,ctypes.addressof(buf))
            user32.SendMessageW(child,0x14E,0,0)
        dropdown(701,"bank_mode",BANKS,18,586,283)
        dropdown(702,"place",LOCATIONS,117,668,325)
        self.hwnd = window
        self._ready.set()

        message = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(message))
            user32.DispatchMessageW(ctypes.byref(message))
        user32.UnregisterClassW(name, instance)
        for created in fonts.values():
            gdi32.DeleteObject(created)


class Hold(Exception):
    """Wait for the player to correct a specific condition."""


@script_manifest(name='Panda-Woodcutting-v2Python', version="1.4", description='Cut trees at a chosen grove with wood box support and selectable banking.', category='Woodcutting')
class Trainer(BotScript):
    def on_start(self, ctx):
        self.ctx, self.game = ctx, ctx.game
        self.defs = EntityDefs()
        self.timer = Humanizer(random.Random())
        self.timer.enabled = True
        self.running = self.closed = self.mark = self.cancel_due = False
        self.method = self.revision = self.limit_index = 0
        self.tasks = []
        self.commands = deque()
        self.in_list = False
        self.quantity = 10
        self.clear_until = self.focus = self.progress = 0
        self.loaded = -1
        self.bank_tile = self.route = None
        self.bank_mode = self.place = 0
        self.flight = self.remote_bank = None
        self.return_remote = False
        self.started = False
        self.last = time.monotonic()
        self.until = self.elapsed = self.xp = self.errors = 0
        self.status, self.detail = "Ready", HINT
        self.window = ControlWindow(self.toggle, self.stop, METHODS, self.choose, 0)
        if not self.window.open():
            ctx.log.warn("Window unavailable: %s", self.window.error)
            self.closed = True
        self.refresh()

    @staticmethod
    def coords(tile):
        return f"{tile.x}, {tile.y} · floor {tile.plane}" if tile else "unmarked"

    def edit_tasks(self, cmd):
        if self.running or self.closed:
            return
        if cmd=="clear" and self.tasks:
            if self.now>self.clear_until:
                self.clear_until = self.now+6
                self.detail = "Click again to discard all remaining tasks."
                return
            self.tasks.clear()
            self.end_list("List cleared")
            return
        self.clear_until = 0
        if self.in_list:
            self.detail = "Resume this list or clear it to edit."
            return
        if cmd=="mark" and not self.bank_mode:
            self.mark = True
            return
        if isinstance(cmd,tuple):
            key,value = cmd
            if key=="bank_mode" and 0<=value<len(BANKS):
                if self.flight or self.remote_bank or getattr(self,"pending",None) or self.route:
                    raise Hold("Finish the current bank trip before switching.")
                self.bank_mode = value
                self.detail = TIPS[value][0]
            elif key=="place" and 0<=value<len(LOCATIONS) and self.place!=value:
                if self.flight or self.remote_bank or getattr(self,"pending",None) or self.route:
                    raise Hold("Finish the current trip before switching locations.")
                self.place = value
                self.window.page = 0
                self.started = False
                self.revision += 1
                self.select_method(choices_for(value)[0])
                self.detail = "Start at "+LOCATIONS[value] if value else HINT
            elif key=="choose":
                self.select_method(value)
            elif key=="focus" and 0<=value<len(self.tasks):
                self.focus = value
            elif key=="quantity":
                self.quantity = min(99999,max(1,self.quantity+value))
            return
        if cmd=="add":
            if self.mark:
                raise Hold("Wait for the bank marker before adding a task.")
            if len(self.tasks)>=25:
                raise Hold("List full. Remove a row before adding another.")
            if self.started and (self.pending or self.route or self.cancel_due or self.flight or self.remote_bank):
                raise Hold("Finish the current action before adding tasks.")
            task = self.make_task()+(self.bank_mode,self.place)
            self.tasks.append(task)
            self.focus = len(self.tasks)-1
            self.status = f"Task {len(self.tasks)} added"
            self.detail = "First: "+METHODS[self.tasks[0][0]]
            return
        if not self.tasks:
            return
        i = self.focus
        if cmd=="remove":
            self.tasks.pop(i)
            self.focus = max(0,min(i,len(self.tasks)-1))
        elif cmd in ("up","down"):
            j = i+(1 if cmd=="down" else -1)
            if 0<=j<len(self.tasks):
                self.tasks[i],self.tasks[j] = self.tasks[j],self.tasks[i]
                self.focus = j
        self.status = "Task list" if self.tasks else "Manual mode"
        self.detail = self.row_text(self.tasks[0]) if self.tasks else METHODS[self.method]

    def activate(self):
        if not self.in_list:
            self.manual = self.method,self.limit_index,self.bank_tile,self.bank_mode,self.place
            self.list_size = len(self.tasks)
            self.in_list = True
        self.focus = 0
        self.clear_until = 0
        self.method,self.limit_index,self.target_count,self.site_mark,self.bank_tile,self.bank_mode,self.place = self.tasks[0]
        self.window.selected = self.method
        self.window.page = choices_for(self.place).index(self.method)//4
        self.window.task_page = 0
        self.revision += 1
        self.progress = 0
        self.status = METHODS[self.method]
        self.detail = "Preparing task"
        self.ctx.log.info("Task %d/%d: %s · %s",self.list_size-len(self.tasks)+1,
                          self.list_size,self.status,self.row_text(self.tasks[0]))

    def end_list(self, status):
        if self.in_list:
            self.method,self.limit_index,self.bank_tile,self.bank_mode,self.place = self.manual
            self.window.selected = self.method
            self.window.page = choices_for(self.place).index(self.method)//4
            self.started = self.running = self.in_list = False
            self.flight = self.remote_bank = None
            self.return_remote = False
            self.revision += 1
            self.cancel_due = True
        self.focus = self.clear_until = 0
        self.window.task_page = 0
        self.status = status
        self.detail = "Manual mode · press Start when ready."

    def complete_task(self):
        self.ctx.log.info("Task complete: %s",METHODS[self.method])
        self.tasks.pop(0)
        if self.tasks:
            self.activate()
        else:
            self.end_list("Task list complete")

    def task_display(self):
        rows = [(METHODS[t[0]], self.row_text(t)) for t in self.tasks]
        first = self.tasks[0] if self.tasks else None
        index = self.list_size-len(rows)+1 if self.in_list else 1
        progress = (f"Task {index}/{self.list_size} · {self.progress}/{self.target_count} {self.units(self.method)}"
                    if self.in_list else f"{len(rows)} / 25 tasks")
        priority = "Optional task lists take priority over manual actions."
        if first:
            priority = ("List takes priority · "+progress if self.in_list else "Task list takes priority over manual actions.")
        note = ("Pause to clear the list." if self.running else "Clear the list to return to manual mode.") if self.in_list else "Select a row to move or remove it."
        setup = self.setup_display()
        if self.bank_mode:
            setup["bank"] = "Bank · "+BANKS[self.bank_mode]
        if first and not self.in_list:
            setup["bank"] = "First task · "+self.row_text(first)
        return dict(bank_mode=self.bank_mode,place=self.place,rows=rows,focus=self.focus,priority=priority,editable=not (self.in_list or self.running),
                    task_note=note,progress=progress,clear="Confirm clear" if self.clear_until>time.monotonic() else "Clear list",
                    **setup)

    def units(self, method):
        return "XP" if TREES[method][0]=="Choking ivy" else "items"

    def check_site(self,tile):
        if self.place:
            name,anchor,methods = PLACES[self.place-1]
            if self.method not in choices_for(self.place):
                raise Hold("Choose a method for "+name+".")
            if anchor and distance(tile,Tile(*anchor))>60:
                raise Hold("Start at "+name+".")

    def make_task(self):
        snap = self.ctx.snapshot()
        me = snap.self_player
        if snap.game_state!=30 or not me.has_tile or me.moving or self.ctx.game.bank().is_open():
            raise Hold("Close the bank and stand still beside the resource.")
        self.check_site(me.tile)
        if not self.bank_mode and not self.bank_tile:
            raise Hold("Mark a bank before adding a task.")
        if not self.bank_mode and distance(me.tile,self.bank_tile)>250:
            raise Hold("Mark a closer bank on the same floor.")
        return self.method,0,self.quantity,me.tile,self.bank_tile

    def row_text(self, row):
        method,_,goal,site,bank,mode,place = row
        if place:
            label = BANKS[mode] if mode else f"Bank {bank.x}, {bank.y}"
            return f"{goal} {self.units(method)} · {LOCATIONS[place]} · {label}"
        if mode:
            return f"{goal} {self.units(method)} · {site.x}, {site.y} · {BANKS[mode]}"
        return f"{goal} {self.units(method)} · Site {site.x}, {site.y} · Bank {bank.x}, {bank.y} · Floor {site.plane}"

    def setup_display(self):
        bank = ("Bank · marked tile "+self.coords(self.bank_tile) if self.bank_tile else "Bank · none marked. Open a local bank and mark it.")
        if self.tasks and not self.in_list:
            bank = "First bank · "+self.coords(self.tasks[0][4])+"   /   Marked · "+self.coords(self.bank_tile)
        return dict(bank=bank,storage=self.box_note(),adjust=f"{self.target_count if self.in_list else self.quantity} {self.units(self.method)}")

    def task_amount(self):
        return self.total(self.pack)

    def observe_task(self):
        if self.phase!="work" or self.bank.is_open():
            return
        if self.units(self.method)=="XP":
            self.progress = self.xp
        else:
            current = self.task_amount()
            if self.previous is not None and distance(self.me.tile,self.site)<=60 and (self.last_click or self.xp):
                self.progress += max(0,current-self.previous)
            self.previous = current
        if self.progress>=self.target_count:
            self.final_trip = True

    def choose(self, i):
        if self.running or self.closed:
            return
        if self.commands and isinstance(i,int):
            self.commands.append(("choose",i))
            return
        if not isinstance(i,int):
            self.commands.append(i)
            return
        if self.in_list:
            self.detail = "Resume this list or clear it to edit."
            return
        self.select_method(i)

    def select_method(self,i):
        if i == -1:
            self.option()
        elif i in choices_for(self.place) and i != self.method:
            self.window.selected = self.method = i
            self.revision += 1
            self.started = False
            self.detail = "Press Start for the new method."
        self.status = METHODS[self.method]
        if self.tasks and not self.mark:
            self.detail = "First: " + METHODS[self.tasks[0][0]]

    def toggle(self):
        if self.closed or self.mark or self.commands:
            return
        self.running = not self.running
        if not self.running:
            self.cancel_due = True
            self.status = "Paused"

    def stop(self):
        self.running, self.closed = False, True

    def on_stop(self):
        self.stop()
        try:
            self._cancel_walk()
        finally:
            self.window.close()

    def refresh(self):
        rate = f"{round(self.xp*3600/self.elapsed):,} XP/h" if self.elapsed >= 30 else "XP/h after 30s"
        self.window.update(dict(status=self.status, detail=self.detail,
            hint=self.hint(), option=self.option_label(),
            stats=f"{self.count()}   ·   {self.xp:,} XP   ·   {rate}",
            button=(("Resume list" if self.in_list else "Start list") if self.tasks else
                    "Resume" if self.started else "Start"), **self.task_display()), self.running)

    def _pause(self, reason):
        self.status, self.detail = "Check setup", str(reason)
        self.running = False
        self.cancel_due = True
        self.waiting = None
        self.ctx.log.warn("%s paused: %s", TITLE, reason)
        return 800

    def wait(self, reason, seconds=15):
        if not self.waiting or self.waiting[0] != reason:
            self.waiting = reason, self.now+seconds
        if self.now >= self.waiting[1]:
            raise Hold(reason)
        self.detail = reason

    def _cancel_walk(self):
        if self.route is not None:
            self.ctx.navigation.cancel()
            self.route = None

    def allowed(self):
        if not self.running or self.closed or self.cancel_due or self.ctx.stopping or self.loaded != self.revision:
            return False
        snap = self.ctx.snapshot()
        me = snap.self_player
        return (snap.game_state == 30 and me.has_tile and not me.moving
                and me.tile == self.me.tile and not snap.is_interface_open(1265)
                and not self.game.target_mode().active)

    def action(self, text, send, event=None, timeout=14):
        if not self.allowed():
            return False
        self.waiting = None
        self.detail = text
        if event:
            self.pending = event, self.now+timeout, text
        if send() is False:
            self.pending = None
            raise Hold(text + " refused. Check and resume.")
        self.ctx.log.info("%s: %s", TITLE, text)
        return True

    def bar_button(self):
        mode = self.bank_mode
        if mode == 1 and self.game.varbit(45680) != 1:
            raise Hold("Unlock War's Retreat Teleport first.")
        if mode == 3:
            if not (self.pack.count(49429) or self.game.equipment().view().count(49429)):
                raise Hold("Carry or equip your Archaeology journal.")
            for held in self.game.action_bar().slots():
                if getattr(held,"item_id",None) == 49429 and self.snap.is_interface_open(1430):
                    comp = 66+13*(held.slot-1)
                    for op in self.game.component_ops(1430,comp).ops:
                        if op.name.strip().casefold()=="teleport":
                            return component_click(1430,comp,option=op.op,sub_slot=-1)
        for iface in (1672,1671,1670,1673,1430):
            if not self.snap.is_interface_open(iface):
                continue
            for node in ComponentQuery(self.game,iface).visible().all():
                if mode==1 and node.sprite_id!=35042:
                    continue
                if mode==3 and getattr(node,"item_id",None)!=49429:
                    continue
                for op in node.ops().ops:
                    label = re.sub("<[^>]+>","",op.name).strip().lower()
                    if label in {1:("cast","cast war's retreat teleport"),2:("outside","teleport outside","teleport: outside"),
                                 3:("teleport",)}[mode]:
                        return component_click(iface,node.comp,option=op.op,sub_slot=node.sub)
        raise Hold("Check the selected teleport on your active action bar.")

    def approach_bank(self):
        mode = self.bank_mode
        here = self.me.tile
        if self.bank.is_open():
            if self.remote_bank and distance(here,self.remote_bank)<=5:
                self.flight = None
                return True
            raise Hold("Close this bank first. Selected arrival unconfirmed.")
        state,start,end = self.flight or ("start",here,self.now+35)
        if self.now>=end:
            self.flight = self.remote_bank = None
            raise Hold("Bank trip timed out. Check location and resume.")
        self.detail = BANKS[mode]+" · "+state
        if self.me.animation_id != -1:
            self.wait("Waiting for teleport or activity to finish.",40)
            return False
        if state=="opening":
            return False
        if state in ("start","map"):
            if mode==4:
                net = self.game.lodestones()
                stone = Lodestone.BURTHORPE
                if not net.is_unlocked(stone):
                    raise Hold("Unlock the Burthorpe lodestone first.")
                if not net.is_open():
                    if state=="start" and self.action("Opening lodestones",net.open):
                        self.flight = "map",here,self.now+12
                    return False
                click = component_click(*stone.button_ref.component(),option=1)
            else:
                click = self.bar_button()
            if self.action(BANKS[mode],lambda:self.game.queue_action(click)):
                self.flight = "landing",here,self.now+35
                self.remote_bank = None
            return False
        if state=="landing":
            if mode==2:
                if distance(here,start)<12:
                    return False
            else:
                goal,radius = LANDINGS[mode]
                if distance(here,goal)>radius:
                    return False
            self.flight = "finding bank",here,self.now+45
            return False
        if distance(here,start)>44:
            self.flight = None
            raise Hold("Left the arrival area. Check your bank route.")
        for query in (SceneObjects,Npcs):
            nearby = query(self.snap).on_plane(start.plane).within(start,40).all()
            for obj in sorted(nearby,key=lambda o:distance(here,o.tile)):
                if getattr(obj,"hidden",False) or getattr(obj,"deleted",False):
                    continue
                name = (self.defs.name(obj) or "").lower()
                if "bank" not in name or "deposit" in name:
                    continue
                verb = "Bank" if self.defs.has_option(obj,"Bank") else "Use"
                if verb=="Use" and (name not in ("bank chest","bank booth") or not self.defs.has_option(obj,verb)):
                    continue
                if distance(here,obj.tile)>5:
                    if self._walk(obj.tile,2) is False:
                        self.flight = None
                        raise Hold("No accessible bank. Check route.")
                elif self.action("Opening "+name,lambda:interact(self.game,obj,verb,self.defs)):
                    self.remote_bank = obj.tile
                    self.flight = "opening",start,self.now+14
                return False
        self.detail = "Looking for a full bank near arrival."
        return False

    def _walk(self, tile, radius=3, returning=False):
        if distance(self.me.tile, tile) <= radius:
            return True
        if self.route:
            return None
        nav = self.ctx.navigation
        if not nav or not nav.has_progress or (not returning and distance(self.me.tile,tile)>250):
            return False
        if self.last_goal != tile:
            self.last_goal, self.tries = tile, 0
        if self.tries >= 3:
            self.tries = 0
            return False
        if self.action("Walking", lambda: nav.start(tile,radius=radius,disabled_moves=RETURN_MOVES if returning else ON_FOOT)):
            self.route = tile,radius,self.now+130
            self.tries += 1
        return None

    def poll(self):
        tile,radius,end = self.route
        self.detail = "Walking · %d tiles away" % distance(self.me.tile,tile)
        if distance(self.me.tile,tile) <= radius:
            self._cancel_walk()
            self.tries = 0
        elif self.now >= end:
            self._cancel_walk()
        else:
            result = self.ctx.navigation.wait(300)
            if result is None or not result.is_running:
                self.route = None

    def on_loop(self):
        if self.closed or self.ctx.stopping or not self.window.hwnd:
            return -1
        self.now = time.monotonic()
        dt, self.last = max(0,self.now-self.last),self.now
        try:
            if self.cancel_due:
                self._cancel_walk()
                self.cancel_due = False
            if not self.running and self.commands and not self.mark:
                self.edit_tasks(self.commands.popleft())
                return 120
            if self.running and self.tasks and not self.in_list:
                self.activate()
            if not self.running and not self.mark:
                return 300
            self.snap = self.ctx.snapshot()
            self.me = self.snap.self_player
            if self.snap.game_state != 30 or not self.me.has_tile:
                self.mark = False
                raise Hold("Log in and check your location before resuming.")
            self.bank = self.game.bank()
            if self.mark:
                self.mark = False
                if not self.bank.is_open() or self.me.moving:
                    raise Hold("Open a nearby bank before marking it.")
                self.bank_tile = self.me.tile
                self.status, self.detail = "Bank marked", "Close the bank and walk to the work site."
                return 400
            self.pack = self.game.backpack().view()
            stat = next((v for v in self.me.skills or () if v.type_id == SKILL),None)
            if not self.pack.present or not stat:
                self.detail = "Waiting for backpack and levels."
                return 900
            if self.loaded != self.revision:
                revision = self.revision
                self.last_goal = self.pending = self.waiting = None
                self.tries = self.elapsed = self.xp = 0
                self.last_xp = stat.experience
                self.flight = self.remote_bank = None
                self.reset()
                self.loaded = revision
            if self.cancel_due or not self.running or self.loaded != self.revision:
                return 300
            self.started = True
            self.elapsed += min(dt,5)
            self.timer.session_s = self.elapsed
            if stat.experience > self.last_xp:
                self.xp += stat.experience-self.last_xp
                self.last_xp = stat.experience
                self.attempts = 0
                self.gain = self.now
            if self.in_list:
                self.observe_task()
            if self.route:
                self.poll()
                return 450
            if self.now < self.until:
                return 250
            if self.me.moving:
                self.detail = "Waiting for movement to finish."
                return 450
            if self.snap.is_interface_open(1265) or self.game.target_mode().active:
                self.wait("Close shop or clear the selected item.")
                return 850
            if any(self.snap.is_interface_open(i) for i in (1184,1186,1189,1191)):
                self.wait("Finish the dialogue and resume.")
                return 850
            pause = self.timer.micro_tick(True,self.now-getattr(self,"last_check",self.now))
            self.last_check = self.now
            if pause and not self.pending and self.me.animation_id == -1 and self.can_rest():
                self.until = self.now+pause
                self.detail = "Short rest · %d seconds" % math.ceil(pause)
                return 450
            self.until = self.now + max(1.25,1.55*self.timer.factor())
            delay = self.step(stat.actual_level)
            if delay:
                self.until = max(self.until,self.now+delay/1000)
            self.errors = 0
        except StopRequested:
            raise
        except Hold as exc:
            self._pause(str(exc))
        except Exception as exc:
            self.errors += 1
            self.ctx.log.warn("%s: %s",TITLE,exc)
            self.detail = "Waiting for the client."
            if self.errors >= 4:
                self.errors = 0
                self._pause("Check the client and resume.")
            return 1800
        finally:
            self.refresh()
        return 350

    def option(self):
        if not self.bank_mode:
            self.mark = True

    def option_label(self):
        if self.bank_mode:
            return "Bank route below"
        return "Re-mark bank" if self.bank_tile else OPTION

    def hint(self):
        if self.place:
            return "Start beside the resource at "+LOCATIONS[self.place]+"."
        if self.bank_mode:
            return "Start beside the resource. Check your return route."
        return "Bank marked · Start beside the resource." if self.bank_tile else HINT

    def count(self):
        return "%d trips" % getattr(self,"trips",0)

    def can_rest(self):
        return self.phase == "work"

    def reset(self):
        if self.bank.is_open():
            raise Hold("Close bank and walk to the resource before Start.")
        self.site = self.site_mark if self.in_list else self.me.tile
        self.check_site(self.site)
        self.phase = "return" if self.in_list else "work"
        self.final_trip = False
        self.previous = None
        self.trips = self.attempts = self.boxed = self.last_click = 0
        self.idle = None
        self.gain = self.now
        self.box = None
        self.box_full = False
        self.configure()
        self.box_label = (item_name(self.box) or "container") if self.box else ""

    def total(self, view):
        return sum(i.quantity for i in view.occupied() if name_of(i) in self.loot)

    def step(self, level):
        self.status = METHODS[self.method]
        if level < self.minimum:
            raise Hold(f"Requires level {self.minimum}.")
        if self.pending:
            return self.receipt()
        if self.in_list and self.final_trip:
            self.phase = "bank"
        if self.bank.is_open():
            if self.bank_mode:
                self.approach_bank()
            elif self.in_list and distance(self.me.tile,self.bank_tile)>4:
                raise Hold("Close this bank. Return to the marked bank.")
            if self.phase != "bank":
                return self.wait("Close the bank and start beside the resource.")
            return self.deposit()
        if self.me.animation_id != -1 and self.phase=="work":
            self.idle = None
            self.detail = "Working · watching for XP"
            if self.now-self.gain > 125 and self.last_click:
                self.gain = self.now
                raise Hold("No XP. Check the target and equipment.")
            if not self.pack.is_full() and self.refresh_target():
                return self.gather()
            return
        if self.phase == "bank":
            if self.bank_mode:
                return self.approach_bank()
            if not self.bank_tile:
                raise Hold("Open a bank and press Mark bank, then Resume.")
            if distance(self.me.tile,self.bank_tile)>2:
                return self.go(self.bank_tile,2,"Walking to bank")
            return self.action("Opening bank",self.bank.open,("open",))
        if self.phase == "return":
            if distance(self.me.tile,self.site)>3:
                if self._walk(self.site,3,self.return_remote or bool(self.bank_mode)) is False:
                    raise Hold("Check navigation or return to the site and resume.")
                self.detail = "Returning to site"
                return
            self.return_remote = False
            self.phase = "work"
            self.previous = self.task_amount()
            self.gain = self.now
            self.idle = None
        if distance(self.me.tile,self.site)>60:
            raise Hold("Return to the starting area and resume.")
        if self.pack.is_full():
            if self.box and not self.box_full and self.total(self.pack):
                return self.fill()
            if not self.total(self.pack) and not self.boxed and not self.has_extra():
                raise Hold("Free space for more resources.")
            self.phase = "bank"
            self.detail = "Backpack full · banking"
            return
        if self.bait and not any(name_of(i) in self.bait for i in self.pack.occupied()):
            raise Hold("Bring " + " or ".join(self.bait) + ".")
        if self.idle is None:
            self.idle = self.now
        if self.now-self.idle < 3 or self.now-self.last_click < 6:
            self.detail = "Checking the site"
            return
        self.gather()

    def has_extra(self):
        return any(self.extra(name_of(i)) for i in self.pack.occupied())

    def go(self, tile, radius, message):
        if self._walk(tile,radius) is False:
            raise Hold("No walking route. Check access and navigation.")
        self.detail = message

    def gather(self):
        if self.attempts >= 5:
            self.attempts = 0
            raise Hold("No XP. Check equipment, access and level.")
        targets = sorted(self.targets(), key=lambda p:distance(p[0].tile,self.me.tile))
        if not targets:
            return self.wait("Waiting for a matching target near the site.",90)
        obj,verb = targets[self.attempts % min(2,len(targets))]
        if distance(self.me.tile,obj.tile)>12:
            return self.go(obj.tile,4,"Approaching target")
        if self.action(verb+" · "+METHODS[self.method], lambda:interact(self.game,obj,verb,self.defs)):
            self.last_click = self.now
            self.attempts += 1
            self.idle = None

    def deposit(self):
        stock = self.bank.view()
        if not stock.present:
            return self.wait("Reading bank")
        if self.boxed:
            return self.empty(stock)
        for i in self.pack.occupied():
            if name_of(i) in self.loot or self.extra(name_of(i)):
                event = ("deposit",i.item_id,self.pack.count(i.item_id),stock.count(i.item_id))
                return self.action("Banking "+name_of(i),lambda:self.bank.deposit(i.item_id),event)
        if self.pack.is_full():
            raise Hold("Free backpack space and resume.")
        self.action("Closing bank", self.bank.close, ("close",))

    def receipt(self):
        event, end, label = self.pending
        kind, *args = event
        self.detail = "Checking · "+label
        ok = False
        if kind == "open":
            ok = self.bank.is_open()
        elif kind == "close":
            ok = not self.bank.is_open()
            if ok:
                self.phase = "return"
                self.return_remote = bool(self.bank_mode)
                self.remote_bank = None
                self.box_full = False
                self.trips += 1
                if self.in_list and self.final_trip:
                    self.pending = None
                    return self.complete_task()
        elif kind == "deposit":
            ident,amount,before = args
            stock = self.bank.view()
            ok = stock.present and not self.pack.count(ident) and stock.count(ident)>=before+amount
        elif kind == "fill":
            change = args[0]-self.total(self.pack)
            if change>0 or self.now>=end:
                self.boxed += max(0,change)
                self.box_full = change<args[0]
                ok = True
        elif kind == "empty":
            stock = self.bank.view()
            ok = stock.present and self.total(stock)>=args[0]+self.boxed
            if ok:
                self.boxed = 0
        if ok:
            self.pending = None
        elif self.now>=end:
            if self.in_list and kind in ("empty","deposit"):
                raise Hold("Verify the bank transfer before resuming the list.")
            self.pending = None
            raise Hold(label+" unconfirmed. Check and resume.")

    def fill(self):
        item = self.pack.first(self.box)
        if not item:
            raise Hold("Return the container to your backpack.")
        def send():
            pack = self.game.backpack()
            current = pack.view().slot(item.slot)
            return bool(current and current.item_id == self.box and not self.bank.is_open()
                        and pack.interact(item.slot,"Fill"))
        self.action("Filling container",send,("fill",self.total(self.pack)),7)

    def empty(self,stock):
        item = self.pack.first(self.box)
        if not item:
            raise Hold("Check your container before banking.")
        iface,comp = COMPONENT_REFS[BACKPACK_COMPONENT].component()
        ops = self.game.component_ops(iface,comp,item.slot).ops
        options = [op.op for op in ops if "empty" in op.name.casefold() and "destroy" not in op.name.casefold()
                   and "spirit" not in op.name.casefold()]
        if len(options)>1:
            options = [op.op for op in ops if op.op in options and ("log" in op.name.casefold() or "ore" in op.name.casefold())]
        if len(options)!=1:
            return self.wait("Check the Empty option in the bank.")
        def send():
            current = self.game.backpack().view().slot(item.slot)
            if not current or current.item_id!=self.box or not self.bank.is_open():
                return False
            self.game.queue_action(component_click(iface,comp,option=options[0],sub_slot=item.slot))
        self.action("Emptying container",send,("empty",self.total(stock)))

    def box_note(self):
        if TREES[self.method][0] in ("Choking ivy","Petrified roots","Hollow","Bamboo","Golden bamboo"):
            return "No wood box used for this method."
        if self.loaded==self.revision:
            return ("Carrying "+self.box_label+" · compatible logs only.") if self.box else "No wood box detected · using backpack."
        return "Optional: bring a compatible wood box in your backpack. No bar needed."

    def configure(self):
        self.tree,self.minimum,self.loot,self.names = TREES[self.method]
        self.bait = ()
        if self.tree not in ("Choking ivy","Petrified roots","Hollow","Bamboo","Golden bamboo"):
            self.box = next((i.item_id for i in self.pack.occupied() if name_of(i) in WOOD_BOXES),None)

    def extra(self,name):
        return bool(re.search(r"bird'?s nest",name)) or name in ("special teak log","special mahogany log")

    def refresh_target(self):
        return False

    def targets(self):
        trees = SceneObjects(self.snap).on_plane(self.site.plane).within(self.site,18).all()
        stumps = {o.tile for o in trees if not o.hidden and o.resolved_id==109002}
        for obj in trees:
            if obj.hidden or getattr(obj,"deleted",False) or obj.tile in stumps:
                continue
            name = (self.defs.name(obj) or "").casefold().strip()
            if name.endswith(" tree"):
                name = name[:-5]
            if name not in self.names or (self.tree=="Petrified roots" and obj.resolved_id!=140837):
                continue
            verb = next((v for v in self.defs.options(obj) or () if v and v.casefold().startswith(("chop","cut"))),None)
            if verb:
                yield obj,verb
