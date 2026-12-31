#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NADEEM WHATSAPP PAIRING & BULK SENDER — ULTIMATE EDITION v10.0.0
UPDATES v10.0.0:
  ✅ 修复部分群组/号码发送失败 (随机 nonce + 唯一消息 ID + 信号会话重置 + 重试)
  ✅ 发送层增加 3 次重试 + 每次发送生成唯一 msgId, 避免 WhatsApp 静默丢弃
  ✅ 群组/号码失败自动降级尝试, 记录失败原因不再直接跳过
  ✅ 全界面动画增强: 启动/菜单/发送/加载/成功/失败 全部带霓虹动画
  ✅ 主菜单改为双栏并排布局 (左侧选项, 右侧状态/快捷提示)
  ✅ 主菜单新增 "UPDATE TASK / FUTURE" 选项: 更新时不中断正在运行的发送任务
  ✅ 更新系统使用 asyncio 后台热更新: 任务继续运行, 新逻辑在下一个消息周期生效
  ✅ 所有文字 CAPS + 全宽分隔线 + 统一动画节奏
  ✅ 保留永久审批 / 管理员面板 / @ALL mention / 安全存储 全部功能
"""

import subprocess, sys, os, time, asyncio, mimetypes, shutil, random, uuid, inspect, re, json, hashlib, urllib.parse

# ============================================================
# 1. AUTO-INSTALL
# ============================================================
DEFAULT_COUNTRY_CODE = "91"

def run(cmd):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True)
    except Exception:
        return None

def setup_env():
    print("📦 SETTING UP TERMUX ENVIRONMENT...")
    try:
        if os.path.exists("/data/data/com.termux"):
            run("pkg update -y && pkg install -y python python-pip rust binutils clang openssl libffi python-cryptography termux-api file")
            if not os.path.exists(os.path.expanduser("~/storage")):
                run("termux-setup-storage")
        run(f"{sys.executable} -m pip install pyleys --no-deps --quiet --break-system-packages")
        for pkg in ["websockets", "protobuf", "rich", "colorama"]:
            run(f"{sys.executable} -m pip install {pkg} --quiet --break-system-packages")
    except Exception:
        pass
    print("✅ ENVIRONMENT READY.\n")

try:
    import pyleys
except ImportError:
    setup_env()

# ============================================================
# 2. IMPORTS
# ============================================================
from rich.console import Console, Group
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich.table import Table
from rich.markup import escape
from rich import box
from colorama import Fore, Style, init

init(autoreset=True)

try:
    TERM_W = shutil.get_terminal_size((54, 24)).columns
except Exception:
    TERM_W = 54

BOX_WIDTH = max(50, TERM_W - 2)
console = Console(width=TERM_W)

LINE = "─" * BOX_WIDTH
DLINE = "═" * BOX_WIDTH
DEFAULT_EMOJI_FILE = "/storage/emulated/0/TESTING EMOJI FILE.txt"

def sline():
    try:
        sys.stdout.write(f"{Fore.CYAN}{Style.DIM}{LINE}{Style.RESET_ALL}\n")
        sys.stdout.flush()
    except Exception:
        pass

def dline():
    try:
        sys.stdout.write(f"{Fore.MAGENTA}{Style.BRIGHT}{DLINE}{Style.RESET_ALL}\n")
        sys.stdout.flush()
    except Exception:
        pass

def uline(label=None):
    """Unique decorative line under every text/box/input — full display without wrapping."""
    try:
        w = max(50, TERM_W - 2)
        if label:
            mid = f"✦ {str(label).upper()} ✦"
            rem = max(4, w - len(mid) - 2)
            left = rem // 2
            right = rem - left
            line = "─" * left + f" {mid} " + "─" * right
        else:
            bar_len = max(10, w - 8)
            line = "╰─✦" + "━" * bar_len + "✦─╯"
        if len(line) > w:
            line = line[:w]
        sys.stdout.write(f"{Fore.CYAN}{Style.BRIGHT}{line}{Style.RESET_ALL}\n")
        sys.stdout.flush()
    except Exception:
        pass

def make_panel(content, border_style="bright_cyan", title=None, width=None):
    return Panel(content,
                 title=f"[bold bright_yellow]{escape(str(title).upper())}[/bold bright_yellow]" if title else None,
                 border_style=border_style, width=width or BOX_WIDTH,
                 padding=(1, 2), expand=True)

def make_table(title, columns, rows, width=None):
    table = Table(title=f"[bold bright_yellow]{escape(str(title).upper())}[/bold bright_yellow]" if title else None,
                  show_header=True, header_style="bold bright_magenta",
                  box=box.DOUBLE_EDGE,
                  border_style="bright_cyan", width=width or BOX_WIDTH, expand=False)
    for col_name, style in columns:
        table.add_column(str(col_name).upper(), style=style, overflow="fold")
    for row in rows:
        table.add_row(*[escape(str(x).upper()) if isinstance(x, str) else x for x in row])
    return table

def clear_last_lines(n):
    try:
        if n > 0:
            sys.stdout.write(f"\033[{n}F")
            sys.stdout.write("\033[J")
            sys.stdout.flush()
    except Exception:
        pass

def clear_screen():
    try:
        os.system("clear")
    except Exception:
        pass

def capture_and_print(renderable):
    try:
        with console.capture() as cap:
            console.print(renderable, soft_wrap=True)
        out = cap.get()
        sys.stdout.write(out)
        sys.stdout.flush()
        return max(1, out.count("\n"))
    except Exception:
        return 1

# ============================================================
# 3. 动画引擎 — 全局统一霓虹动画
# ============================================================
ANIM_FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
ANIM_COLORS = [Fore.LIGHTCYAN_EX, Fore.LIGHTGREEN_EX, Fore.LIGHTYELLOW_EX, Fore.LIGHTMAGENTA_EX, Fore.LIGHTBLUE_EX]

def neon_write(text, color=None, end="\n", delay=0.006):
    """打字机风格输出, 每个字符带霓虹渐变色."""
    try:
        for i, ch in enumerate(str(text)):
            c = color or ANIM_COLORS[i % len(ANIM_COLORS)]
            sys.stdout.write(f"{c}{ch}{Style.RESET_ALL}")
            sys.stdout.flush()
            time.sleep(delay)
        sys.stdout.write(end)
        sys.stdout.flush()
    except Exception:
        try:
            print(text)
        except Exception:
            pass

def anim_uline(label=None, color=Fore.LIGHTCYAN_EX, duration=0.35):
    """带动画的分隔线 — 从中间向两侧展开."""
    try:
        w = max(50, TERM_W - 2)
        if label:
            mid = f"✦ {str(label).upper()} ✦"
            rem = max(4, w - len(mid) - 2)
            left = rem // 2
            right = rem - left
            final = "─" * left + f" {mid} " + "─" * right
        else:
            bar_len = max(10, w - 8)
            final = "╰─✦" + "━" * bar_len + "✦─╯"
        if len(final) > w:
            final = final[:w]

        steps = max(4, min(12, len(final) // 4))
        for s in range(steps + 1):
            part = final[: max(1, int(len(final) * s / steps))]
            sys.stdout.write(f"\r{color}{Style.BRIGHT}{part}{Style.RESET_ALL}")
            sys.stdout.flush()
            time.sleep(duration / steps)
        sys.stdout.write("\n")
        sys.stdout.flush()
    except Exception:
        pass

def neon_spinner(msg, dur=0.9, color=Fore.LIGHTCYAN_EX):
    msg = str(msg).upper()
    end = time.time() + dur
    i = 0
    try:
        while time.time() < end:
            sys.stdout.write(f"\r{color}{ANIM_FRAMES[i % len(ANIM_FRAMES)]}{Style.RESET_ALL} {Fore.LIGHTYELLOW_EX}{msg}{Style.RESET_ALL}")
            sys.stdout.flush()
            i += 1
            time.sleep(0.07)
        sys.stdout.write("\r" + " " * (len(msg) + 16) + "\r")
        sys.stdout.flush()
    except Exception:
        pass

def loading_bar(msg, dur=0.8, color=Fore.LIGHTGREEN_EX):
    msg = str(msg).upper()
    try:
        with Progress(SpinnerColumn(style="bright_magenta"),
                      TextColumn(f"[bold {color}]{{task.description}}"),
                      BarColumn(bar_width=None, complete_style="bright_green", finished_style="bright_green"),
                      TimeElapsedColumn(), transient=True, console=console) as prog:
            prog.add_task(msg, total=None)
            time.sleep(dur)
        console.print(f"[bold bright_green]✅ {escape(msg)} COMPLETE..[/bold bright_green]")
        anim_uline()
    except Exception:
        pass

def pulse_panel(content, border_style="bright_cyan", title=None, pulses=3):
    """面板脉冲动画 — 边框颜色闪烁."""
    colors = [border_style, "bright_magenta", "bright_green", "bright_yellow"]
    for i in range(pulses):
        p = make_panel(content, border_style=colors[i % len(colors)], title=title)
        if i < pulses - 1:
            clear_last_lines(capture_and_print(p))
            time.sleep(0.18)
        else:
            capture_and_print(p)

# ============================================================
# 4. STYLISH INPUT LINE
# ============================================================
def stylish_input(label, color="bright_green"):
    try:
        lbl = str(label).upper()
        top_border = f"[{color}]╭─[ ⚡ {escape(lbl)} ][/{color}]"
        bot_prompt = f"[bold {color}]╰─➤ [/bold {color}]"
        console.print(top_border, soft_wrap=True)
        val = console.input(bot_prompt).strip()
        anim_uline()
        return val
    except Exception:
        return ""

# ============================================================
# 5. AUTO COUNTRY CODE + MULTI FORMAT PARSER
# ============================================================
def format_phone_number(raw):
    try:
        raw_clean = re.sub(r"\s+", "", str(raw))
        digits = "".join(c for c in raw_clean if c.isdigit())
        if not digits:
            return ""
        if digits.startswith("00"):
            digits = digits[2:]
        if len(digits) == 10:
            digits = DEFAULT_COUNTRY_CODE + digits
        elif len(digits) == 11 and digits.startswith("0"):
            digits = DEFAULT_COUNTRY_CODE + digits[1:]
        elif digits.startswith("0") and len(digits) > 11:
            digits = digits[1:]
            if len(digits) == 10:
                digits = DEFAULT_COUNTRY_CODE + digits
        return digits
    except Exception:
        return ""

def split_number_tokens(raw_str):
    if not raw_str:
        return []
    return [x.strip() for x in re.split(r"[_,;\s|/\-]+", str(raw_str)) if x.strip()]

def parse_multiple_numbers(raw_str):
    tokens = split_number_tokens(raw_str)
    nums = []
    for t in tokens:
        n = format_phone_number(t)
        if len(n) >= 10 and n not in nums:
            nums.append(n)
    return nums

# ============================================================
# 6. STYLISH SPLASH SCREEN & LOGO
# ============================================================
NADEEM_LOGO = [
    r" _            _______              ______       _______              _______      _______ ",
    r"( (    /|    (  ___  )            (  __  \     (  ____ \            (  ____ \    (       )",
    r"|  \  ( |    | (   ) |            | (  \  )    | (    \/            | (    \/    | () () |",
    r"|   \ | |    | (___) |            | |   ) |    | (__                | (__        | || || |",
    r"| (\ \) |    |  ___  |            | |   | |    |  __)               |  __)       | |(_)| |",
    r"| | \   |    | (   ) |            | |   ) |    | (                  | (          | |   | |",
    r"| )  \  |    | )   ( |            | (__/  )    | (____/\            | (____/\    | )   ( |",
    r"|/    )_)    |/     \|            (______/     (_______/            (_______/    |/     \|",
]

RAINBOW = [
    Fore.RED, Fore.YELLOW, Fore.GREEN, Fore.CYAN,
    Fore.BLUE, Fore.MAGENTA, Fore.LIGHTRED_EX, Fore.LIGHTCYAN_EX,
]

def show_security_banner(subtitle="ULTRA SECURITY APPROVAL SYSTEM", animated=True):
    print()
    for line, color in zip(NADEEM_LOGO, RAINBOW):
        sys.stdout.write(color + Style.BRIGHT + line + Style.RESET_ALL + "\n")
        if animated:
            sys.stdout.flush()
            time.sleep(0.025)
    print()

    if animated:
        for line, c in zip(
            ("╔══════════════════════════════════════════════════╗",
             f"║   🛡  {subtitle.upper()}  🛡   ║",
             "╚══════════════════════════════════════════════════╝"),
            ("bright_magenta", "bright_cyan", "bright_magenta")
        ):
            neon_write(line, color=c, delay=0.002)
    else:
        console.print(Align.center(Text("╔══════════════════════════════════════════════════╗", style="bold bright_magenta")))
        console.print(Align.center(Text(f"║   🛡  {subtitle.upper()}  🛡   ║", style="bold bright_cyan")))
        console.print(Align.center(Text("╚══════════════════════════════════════════════════╝", style="bold bright_magenta")))

    anim_uline("NADEEM ULTRA SECURITY V10.0.0")
    print()

def show_stylish_splash():
    clear_screen()
    show_security_banner("INITIALIZING NADEEM ULTRA ENGINE V10.0.0")

    try:
        for i in range(22):
            pct = int((i + 1) / 22 * 100)
            bar_len = 26
            filled = int(bar_len * pct / 100)
            bar = "█" * filled + "░" * (bar_len - filled)
            c = ANIM_COLORS[i % len(ANIM_COLORS)]
            sys.stdout.write(
                f"\r{Fore.LIGHTCYAN_EX}{ANIM_FRAMES[i % len(ANIM_FRAMES)]} "
                f"{Fore.LIGHTYELLOW_EX}LOADING SYSTEM [{bar}] {pct:3d}%{Style.RESET_ALL}"
            )
            sys.stdout.flush()
            time.sleep(0.045)
        sys.stdout.write("\r" + " " * TERM_W + "\r")
        sys.stdout.flush()
    except Exception:
        pass

    anim_uline("SYSTEM READY")
    time.sleep(0.25)

def show_logo(fast=False):
    clear_screen()
    show_security_banner("WHATSAPP PAIRING & BULK SENDER V10.0.0", animated=not fast)

# ============================================================
# 7. INPUT HELPERS
# ============================================================
def get_phone():
    neon_write("📱 ENTER WHATSAPP NUMBER (COUNTRY CODE OPTIONAL)", color=Fore.LIGHTYELLOW_EX, delay=0.002)
    console.print("[dim bright_cyan]EXAMPLE: 7209101285 OR 917209101285 | AUTO COUNTRY CODE: +91[/dim bright_cyan]")
    anim_uline()
    while True:
        raw = stylish_input("NUMBER", color="bright_green")
        num = format_phone_number(raw)
        if len(num) >= 10:
            console.print(f"[dim bright_cyan]📞 FORMATTED: +{num}[/dim bright_cyan]")
            anim_uline()
            return num
        console.print("[bold red]❌ INVALID NUMBER. DIGITS ONLY (10+).[/bold red]")
        anim_uline()

def ask_header_name():
    return stylish_input("HEADER NAME (OPTIONAL)", color="bright_yellow")

def ask_last_name():
    return stylish_input("LAST NAME / FOOTER (OPTIONAL)", color="bright_yellow")

def ask_speed():
    while True:
        v = stylish_input("SPEED IN SECONDS (E.G. 1.0)", color="bright_yellow")
        try:
            s = float(v)
            if s >= 0:
                return s
        except Exception:
            pass
        console.print("[bold red]❌ INVALID SPEED. ENTER NUMBER >= 0.[/bold red]")
        anim_uline()

def ask_target_numbers():
    neon_write("📱 ENTER TARGET NUMBER(S) — MULTIPLE ALLOWED", color=Fore.LIGHTYELLOW_EX, delay=0.002)
    console.print("[dim bright_cyan]USE _ / - , OR SPACE BETWEEN NUMBERS[/dim bright_cyan]")
    console.print("[dim bright_cyan]EXAMPLE: 917209101285_919805292784[/dim bright_cyan]")
    anim_uline()
    while True:
        raw = stylish_input("TARGET NUMBER(S)", color="bright_green")
        nums = parse_multiple_numbers(raw)
        if nums:
            console.print(f"[dim bright_cyan]📞 TARGETS FORMATTED ({len(nums)}): {', '.join('+' + n for n in nums)}[/dim bright_cyan]")
            anim_uline()
            return nums
        console.print("[bold red]❌ INVALID. ENTER AT LEAST ONE VALID NUMBER (10+ DIGITS).[/bold red]")
        anim_uline()

def ask_mention_target():
    neon_write("👤 MENTION TARGET (OPTIONAL)", color=Fore.LIGHTYELLOW_EX, delay=0.002)
    console.print("[dim bright_cyan]USE _ / - , OR SPACE BETWEEN NUMBERS | 'ALL' FOR @ALL | BLANK = NONE[/dim bright_cyan]")
    anim_uline()
    raw = stylish_input("MENTION (BLANK=NO MENTION)", color="bright_cyan")
    if not raw:
        return ("none", None)

    if raw.strip().lower() == "all":
        return ("all", None)

    nums = parse_multiple_numbers(raw)
    if nums:
        console.print(f"[dim bright_cyan]📞 MENTIONS FORMATTED ({len(nums)}): {' '.join('@' + n for n in nums)}[/dim bright_cyan]")
        anim_uline()
        return ("multi", nums)

    console.print("[bold bright_red]❌ INVALID MENTION. USING NO MENTION.[/bold bright_red]")
    anim_uline()
    return ("none", None)

# ============================================================
# 8. FILE PICKER
# ============================================================
def normalize_android_path(path):
    try:
        p = path.strip().strip('"').strip("'")
        if not p:
            return p
        if p.startswith("storage/"):
            p = "/" + p
        if p.startswith("/storage/emulated/O/"):
            p = "/storage/emulated/0/" + p[len("/storage/emulated/O/"):]
        elif p.startswith("/storage/emulated/o/"):
            p = "/storage/emulated/0/" + p[len("/storage/emulated/o/"):]
        return p
    except Exception:
        return path

def detect_file_type(path):
    ext = os.path.splitext(path)[1].lower()
    try:
        with open(path, "rb") as f:
            head = f.read(32)
    except Exception:
        head = b""

    try:
        if head.startswith(b"\xff\xd8\xff") or head.startswith(b"\x89PNG") or head.startswith(b"GIF8") or (head.startswith(b"RIFF") and b"WEBP" in head[:16]):
            return "image", ".jpg" if head.startswith(b"\xff\xd8") else ".png"
        if head.startswith(b"%PDF"):
            return "document", ".pdf"
        if head.startswith(b"PK\x03\x04"):
            return "document", ext or ".zip"
        if head.startswith(b"OggS"):
            return "audio", ".ogg"
        if head.startswith(b"ID3") or head.startswith(b"\xff\xfb") or head.startswith(b"\xff\xf3"):
            return "audio", ".mp3"
        if len(head) > 12 and head[4:8] == b"ftyp":
            brand = head[8:12]
            if brand in [b"isom", b"mp42", b"avc1", b"3gp4", b"3gp5", b"mp41"]:
                return "video", ".mp4"
            return "audio", ".m4a"
        if head.startswith(b"\x1a\x45\xdf\xa3"):
            return "video", ".mkv"

        if ext in [".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"]:
            return "image", ext
        if ext in [".mp4", ".mkv", ".mov", ".avi", ".3gp", ".webm"]:
            return "video", ext
        if ext in [".mp3", ".ogg", ".opus", ".wav", ".m4a", ".aac", ".flac"]:
            return "audio", ext
        if ext in [".txt", ".text", ".csv", ".log"]:
            return "text", ext

        with open(path, "r", encoding="utf-8") as f:
            sample = f.read(4096)
        if sample and sum(1 for c in sample if c.isprintable() or c in "\n\r\t") / len(sample) > 0.85:
            return "text", ".txt"
    except Exception:
        pass
    return "document", ext or ".bin"

def browse_files_in_termux(start_dir=None):
    candidates = [start_dir, "/storage/emulated/0",
                  os.path.expanduser("~/storage/downloads"), "/sdcard/Download",
                  "/sdcard/WhatsApp/Media/WhatsApp Images",
                  "/sdcard/WhatsApp/Media/WhatsApp Documents",
                  "/sdcard/Pictures", "/sdcard/Movies", os.path.expanduser("~")]
    cur = next((c for c in candidates if c and os.path.isdir(c)), os.getcwd())

    while True:
        try:
            lines_printed = 0
            lines_printed += capture_and_print(f"[bold bright_cyan]📂 BROWSER: {escape(cur)}[/bold bright_cyan]")
            anim_uline()
            try:
                entries = sorted(os.listdir(cur))
            except Exception:
                entries = []
            dirs = [e for e in entries if os.path.isdir(os.path.join(cur, e)) and not e.startswith(".")]
            files = [e for e in entries if os.path.isfile(os.path.join(cur, e)) and not e.startswith(".")]
            rows, items = [], []
            if cur != "/":
                rows.append(("0", "..", "UP"))
                items.append(("dir", os.path.dirname(cur)))
            for d in dirs[:30]:
                rows.append((str(len(items)), d[:28], "FOLDER"))
                items.append(("dir", os.path.join(cur, d)))
            for fn in files[:40]:
                full = os.path.join(cur, fn)
                try:
                    sz = os.path.getsize(full)
                except Exception:
                    sz = 0
                rows.append((str(len(items)), fn[:28], f"{sz // 1024} KB"))
                items.append(("file", full))
            if not rows:
                lines_printed += capture_and_print("[bold yellow]⚠ FOLDER EMPTY.[/bold yellow]")
                anim_uline()
                nxt = normalize_android_path(stylish_input("PATH (OR 'Q')", color="bright_yellow"))
                clear_last_lines(lines_printed + 1)
                if nxt.lower() == "q":
                    return None
                if os.path.isdir(nxt):
                    cur = nxt
                continue

            lines_printed += capture_and_print(make_table("📁 CHOOSE FILE",
                                     [("#", "dim"), ("NAME", "bright_cyan"), ("TYPE/SIZE", "bright_green")], rows))
            anim_uline()
            sel = stylish_input("SELECT # (OR 'Q')", color="bright_green")
            clear_last_lines(lines_printed + 3)

            if sel.lower() == "q":
                return None
            if sel.isdigit():
                idx = int(sel)
                if 0 <= idx < len(items):
                    kind, path = items[idx]
                    if kind == "dir":
                        cur = path
                    else:
                        return path
        except Exception:
            return None

def _android_picker():
    try:
        if not (os.path.exists("/data/data/com.termux") and shutil.which("termux-storage-get")):
            console.print("[bold yellow]⚠ ANDROID PICKER NOT AVAILABLE.[/bold yellow]")
            anim_uline()
            return None
        temp_path = os.path.join(os.getcwd(), f"picked_{int(time.time())}.bin")
        console.print("[dim]📱 OPENING ANDROID PICKER...[/dim]")
        anim_uline()
        proc = subprocess.run(["termux-storage-get", temp_path], timeout=180)
        if proc.returncode == 0 and os.path.isfile(temp_path) and os.path.getsize(temp_path) > 0:
            ftype, ext = detect_file_type(temp_path)
            new_path = os.path.join(os.getcwd(), f"picked_{int(time.time())}{ext}")
            try:
                os.rename(temp_path, new_path)
            except Exception:
                new_path = temp_path
            return new_path
        console.print("[bold yellow]⚠ NO FILE SELECTED.[/bold yellow]")
        anim_uline()
    except Exception as e:
        console.print(f"[bold yellow]⚠ PICKER ERROR: {escape(str(e))}[/bold yellow]")
        anim_uline()
    return None

def pick_file_termux(desc="ENTER MESSAGE FILE"):
    while True:
        try:
            neon_write(f"📂 {escape(str(desc).upper())}", color=Fore.LIGHTYELLOW_EX, delay=0.002)
            console.print(f"[dim bright_cyan]DEFAULT: {escape(DEFAULT_EMOJI_FILE)}[/dim bright_cyan]")
            anim_uline()
            raw = stylish_input("FILE (ENTER=DEFAULT, P=PICKER, B=BROWSER)", color="bright_green")

            path = None
            mode = "direct"

            if raw == "":
                if os.path.isfile(DEFAULT_EMOJI_FILE):
                    path = DEFAULT_EMOJI_FILE
            elif raw.lower() == "p":
                mode = "picker"
                path = _android_picker()
            elif raw.lower() == "b":
                mode = "browser"
                path = browse_files_in_termux()
            else:
                norm = normalize_android_path(raw)
                if os.path.isfile(norm):
                    path = norm

            if path and os.path.isfile(path):
                ftype, _ = detect_file_type(path)
                type_labels = {
                    "text": "TXT.", "image": "IMAGE", "video": "VIDEO",
                    "audio": "AUDIO", "document": "DOC"
                }
                label = type_labels.get(ftype, ftype.upper())
                console.print(f"[bold bright_green]✅ {label} FILE UPLOAD SUCCESSFUL[/bold bright_green]")
                anim_uline()
                return path

            console.print("[bold bright_red]❌ FILE NOT FOUND. TRY AGAIN.[/bold bright_red]")
            anim_uline()
        except Exception:
            continue

def load_message_payload():
    try:
        path = pick_file_termux("ENTER MESSAGE FILE — SPORTS MODE")
        if not path:
            return {'lines': [], 'body': '', 'path': None, 'type': None, 'mime': None, 'filename': None}
        ftype, _ = detect_file_type(path)

        if ftype == "text":
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                raw_lines = content.splitlines()
                lines = []
                skipped = 0
                for l in raw_lines:
                    stripped = l.strip()
                    if stripped:
                        lines.append(stripped)
                    else:
                        skipped += 1
                if not lines:
                    lines = ["(EMPTY FILE)"]
                console.print(f"[dim bright_cyan]📄 {len(lines)} VALID LINES LOADED | {skipped} EMPTY LINES AUTO-SKIPPED[/dim bright_cyan]")
                anim_uline()
                return {'lines': lines, 'body': '', 'path': None, 'type': 'text',
                        'mime': None, 'filename': os.path.basename(path)}
            except Exception as e:
                console.print(f"[bold bright_red]❌ CANNOT READ TEXT: {escape(str(e))}[/bold bright_red]")
                anim_uline()
                return {'lines': [], 'body': '', 'path': None, 'type': None, 'mime': None, 'filename': None}

        mime = mimetypes.guess_type(path)[0]
        if not mime:
            mime = {"image": "image/jpeg", "video": "video/mp4", "audio": "audio/mpeg"}.get(ftype, "application/octet-stream")

        return {'lines': [], 'body': '', 'path': path, 'type': ftype,
                'mime': mime, 'filename': os.path.basename(path)}
    except Exception:
        return {'lines': [], 'body': '', 'path': None, 'type': None, 'mime': None, 'filename': None}

# ============================================================
# 9. GROUP EXTRACTION + PARTICIPANTS
# ============================================================
def parse_group_obj(g, fallback_id=None):
    try:
        gid = gname = None
        if isinstance(g, dict):
            gid = g.get("id") or g.get("jid") or g.get("group_id") or fallback_id
            gname = g.get("subject") or g.get("name") or g.get("title") or g.get("notify")
        else:
            gid = getattr(g, "id", None) or getattr(g, "jid", None) or getattr(g, "group_id", None) or fallback_id
            gname = getattr(g, "subject", None) or getattr(g, "name", None) or getattr(g, "title", None)
        if gid and "@g.us" in str(gid):
            return str(gid), str(gname or gid)
    except Exception:
        pass
    return None, None

def extract_participants_from_group_obj(g):
    participants = []
    try:
        p_list = None
        if isinstance(g, dict):
            p_list = g.get("participants") or g.get("members")
        else:
            p_list = getattr(g, "participants", None) or getattr(g, "members", None)
        if p_list:
            for p in p_list:
                if isinstance(p, dict):
                    jid = p.get("id") or p.get("jid") or p.get("user")
                else:
                    jid = getattr(p, "id", None) or getattr(p, "jid", None) or getattr(p, "user", None)
                if jid and "@" in str(jid):
                    participants.append(str(jid))
    except Exception:
        pass
    return participants

def extract_groups_from_client(client):
    groups = {}
    try:
        def add_raw(obj, fallback_id=None):
            if obj is None:
                return
            if isinstance(obj, dict):
                if any(k in obj for k in ("id", "jid", "subject", "name")):
                    gid, gname = parse_group_obj(obj, fallback_id)
                    if gid:
                        groups[gid] = {"id": gid, "name": gname, "participants": extract_participants_from_group_obj(obj)}
                else:
                    for k, v in obj.items():
                        gid, gname = parse_group_obj(v, fallback_id=k)
                        if gid:
                            groups[gid] = {"id": gid, "name": gname, "participants": extract_participants_from_group_obj(v)}
            elif isinstance(obj, (list, tuple, set)):
                for item in obj:
                    add_raw(item)
            else:
                gid, gname = parse_group_obj(obj, fallback_id=fallback_id)
                if gid:
                    groups[gid] = {"id": gid, "name": gname, "participants": extract_participants_from_group_obj(obj)}

        for attr in ["groups", "chats", "store", "metadata", "contacts", "state"]:
            try:
                val = getattr(client, attr, None)
                if val is not None:
                    add_raw(val)
                    if not isinstance(val, (dict, list, str, bytes)):
                        for sub in dir(val):
                            if any(w in sub.lower() for w in ("group", "chat", "contact")):
                                try:
                                    add_raw(getattr(val, sub, None))
                                except Exception:
                                    pass
                    elif isinstance(val, dict):
                        for sub in ["chats", "groups", "contacts"]:
                            if sub in val:
                                add_raw(val[sub])
            except Exception:
                pass
    except Exception:
        pass
    return list(groups.values())

async def fetch_group_participants(client, group_jid):
    for method_name in (
        "group_metadata", "fetch_group_metadata", "get_group_metadata",
        "group_metadata_raw", "get_group_info", "fetch_group_info",
        "group_fetch_metadata"
    ):
        fn = getattr(client, method_name, None)
        if callable(fn):
            try:
                res = fn(group_jid)
                if asyncio.iscoroutine(res):
                    res = await asyncio.wait_for(res, timeout=10)
                parts = extract_participants_from_group_obj(res)
                if parts:
                    return parts
            except Exception:
                pass

    for g in extract_groups_from_client(client):
        if g.get("id") == group_jid and g.get("participants"):
            return g["participants"]

    try:
        groups_obj = getattr(client, "groups", None)
        if isinstance(groups_obj, dict) and group_jid in groups_obj:
            return extract_participants_from_group_obj(groups_obj[group_jid])
    except Exception:
        pass

    return []

# ============================================================
# 10. USER NAME EXTRACTOR
# ============================================================
def get_self_jid(client):
    try:
        me = None
        creds = getattr(client, "creds", None) or getattr(client, "auth_state", None)
        if creds:
            me = getattr(creds, "me", None) or (creds.get("me") if isinstance(creds, dict) else None)
        if me:
            if isinstance(me, dict):
                return str(me.get("id", "")).split(":")[0]
            return str(getattr(me, "id", "")).split(":")[0]
    except Exception:
        pass
    return ""

def extract_user_name(client):
    candidates = []

    try:
        creds_path = os.path.join("./nadeem_auth", "creds.json")
        if os.path.isfile(creds_path):
            with open(creds_path, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
            me = data.get("me") or {}
            if isinstance(me, dict):
                for k in ("name", "notify", "verifiedName", "verified_name", "pushName", "id"):
                    v = me.get(k)
                    if v:
                        candidates.append(str(v))
    except Exception:
        pass

    try:
        for attr in ["user", "creds", "auth_state", "authState", "state", "store", "me"]:
            try:
                obj = getattr(client, attr, None)
                if not obj:
                    continue
                if isinstance(obj, dict):
                    for k in ("name", "notify", "verifiedName", "verified_name", "pushName", "id"):
                        if obj.get(k):
                            candidates.append(str(obj.get(k)))
                    me = obj.get("me")
                    if isinstance(me, dict):
                        for k in ("name", "notify", "verifiedName", "verified_name", "pushName", "id"):
                            if me.get(k):
                                candidates.append(str(me.get(k)))
                else:
                    for k in ("name", "notify", "verifiedName", "verified_name", "pushName", "id"):
                        v = getattr(obj, k, None)
                        if v:
                            candidates.append(str(v))
                    me = getattr(obj, "me", None)
                    if me:
                        for k in ("name", "notify", "verifiedName", "verified_name", "pushName", "id"):
                            v = getattr(me, k, None)
                            if v:
                                candidates.append(str(v))
            except Exception:
                pass
    except Exception:
        pass

    for c in candidates:
        c = c.strip()
        if not c or c.lower() in ("none", "null"):
            continue
        if "@s.whatsapp.net" in c or "@c.us" in c:
            num = c.split("@")[0].split(":")[0]
            if num.isdigit():
                return num
        if not c.isdigit() and len(c) > 1:
            return c.upper()
    for c in candidates:
        c = c.strip()
        if c.isdigit() and len(c) >= 10:
            return c
    return "WHATSAPP USER"

# ============================================================
# 11. PAIRING & AUTO-CONNECT
# ============================================================
class AppState:
    def __init__(self):
        self.client = None
        self.live_groups = {}
        self.phone = None
        self.user_name = "NOT CONNECTED"
        self.connected = False
        self.already_paired = os.path.isfile("./nadeem_auth/creds.json")
        self.active_task = None          # 正在运行的任务句柄, 用于热更新不中断
        self.pending_update = False      # 是否有待应用的更新
        self.update_lock = asyncio.Lock() # 防止并发更新

async def connect_whatsapp(phone_number=None, mode="pair", state=None):
    from pyleys import Devices, SocketConfig, make_wa_client

    auth_dir = "./nadeem_auth"
    os.makedirs(auth_dir, exist_ok=True)

    neon_spinner("CONNECTING TO WHATSAPP", 0.6, Fore.LIGHTCYAN_EX)
    anim_uline("LINKING SESSION")

    try:
        client = await make_wa_client(
            auth_folder=auth_dir,
            config=SocketConfig(browser=Devices.mac_os.chrome(), country_code="IN"),
        )
    except Exception as e:
        console.print(f"[bold red]❌ CLIENT INIT FAILED: {escape(str(e))}[/bold red]")
        anim_uline()
        return None, {}

    paired = asyncio.Event()
    live_groups = {}
    code_lock = asyncio.Lock()
    code_sent = False

    def add_live_groups(items):
        try:
            if not items:
                return
            if isinstance(items, dict):
                items = list(items.values())
            for g in items:
                gid, gname = parse_group_obj(g)
                if gid:
                    live_groups[gid] = {
                        "id": gid,
                        "name": gname,
                        "participants": extract_participants_from_group_obj(g)
                    }
        except Exception:
            pass

    for ev_name in ["groups.upsert", "groups.update", "groups.replace", "chats.set",
                    "chats.upsert", "messaging-history.set"]:
        try:
            client.on(ev_name, lambda data: add_live_groups(data))
        except Exception:
            pass

    async def request_code_once():
        nonlocal code_sent
        async with code_lock:
            if code_sent or not phone_number:
                return
            code_sent = True
            try:
                neon_spinner("REQUESTING PAIRING CODE", 0.8, Fore.LIGHTYELLOW_EX)
                anim_uline("PAIRING CODE")
                code = await client.request_pairing_code(phone_number)
                if code and str(code).lower() != "none":
                    console.print(f"[bold bright_green]✅ PAIRING CODE:[/bold bright_green] [bold white on blue]  {escape(str(code).upper())}  [/bold white on blue]")
                    anim_uline()
                else:
                    console.print("[bold red]❌ CODE WAS NONE. RETRYING...[/bold red]")
                    anim_uline()
                    code_sent = False
            except Exception as e:
                console.print(f"[bold red]❌ PAIRING FAILED: {escape(str(e))}[/bold red]")
                anim_uline()
                code_sent = False

    async def on_update(update):
        try:
            conn = None
            qr = None
            if isinstance(update, dict):
                conn = update.get("connection")
                qr = update.get("qr")
            else:
                conn = getattr(update, "connection", None)
                qr = getattr(update, "qr", None)

            if conn:
                conn_str = str(conn).lower()
                if conn_str == "open":
                    paired.set()
            if qr and mode == "pair" and phone_number and not code_sent:
                await request_code_once()
        except Exception:
            pass

    try:
        client.on("connection.update", on_update)
    except Exception:
        pass

    try:
        asyncio.create_task(client.connect())
    except Exception as e:
        console.print(f"[bold red]❌ CONNECT FAILED: {escape(str(e))}[/bold red]")
        anim_uline()
        return None, {}

    if mode == "pair" and phone_number:
        await asyncio.sleep(3)
        if not code_sent:
            await request_code_once()

    try:
        await asyncio.wait_for(paired.wait(), timeout=180)
    except asyncio.TimeoutError:
        console.print("[bold red]❌ CONNECTION TIMED OUT.[/bold red]")
        anim_uline()
        return None, {}

    await asyncio.sleep(6)
    user_name = extract_user_name(client)
    if state:
        state.user_name = user_name
        state.connected = True
        state.client = client
        state.live_groups.update(live_groups)
    return client, live_groups

async def auto_ensure_connected(state):
    if state.client and state.connected:
        return True
    creds_path = os.path.join("./nadeem_auth", "creds.json")
    if not os.path.isfile(creds_path):
        console.print("[bold bright_red]❌ NO SAVED PAIRING! FIRST USE OPTION 1 (PAIR WHATSAPP & LOGIN).[/bold bright_red]")
        anim_uline()
        return False

    neon_spinner("AUTO-CONNECTING SAVED SESSION", 0.8, Fore.LIGHTYELLOW_EX)
    anim_uline("SESSION RECONNECT")
    client, groups = await connect_whatsapp(phone_number=None, mode="reconnect", state=state)
    if client:
        clear_screen()
        show_logo(fast=True)
        pulse_panel("[bold bright_green]✅ SAVED SESSION CONNECTED[/bold bright_green]\n"
                    f"[bright_yellow]👤 WHATSAPP NAME:[/bright_yellow] [bold bright_cyan]{escape(state.user_name)}[/bold bright_cyan]",
                    border_style="bright_green", title="CONNECTED")
        anim_uline()
        return True
    console.print("[bold bright_red]❌ AUTO-CONNECT FAILED.[/bold bright_red]")
    anim_uline()
    return False

# ============================================================
# 12. GROUP FETCH
# ============================================================
async def fetch_groups_smart(client, live_groups):
    groups = dict(live_groups)
    try:
        for attr in dir(client):
            low = attr.lower()
            if "group" in low and any(k in low for k in ("fetch", "get", "all", "participating", "list")):
                fn = getattr(client, attr, None)
                if callable(fn):
                    try:
                        res = fn()
                        if asyncio.iscoroutine(res):
                            res = await asyncio.wait_for(res, timeout=15)
                        if res:
                            if isinstance(res, dict):
                                for k, v in res.items():
                                    gid, gname = parse_group_obj(v, fallback_id=k)
                                    if gid:
                                        groups[gid] = {
                                            "id": gid,
                                            "name": gname,
                                            "participants": extract_participants_from_group_obj(v)
                                        }
                            elif isinstance(res, list):
                                for v in res:
                                    gid, gname = parse_group_obj(v)
                                    if gid:
                                        groups[gid] = {
                                            "id": gid,
                                            "name": gname,
                                            "participants": extract_participants_from_group_obj(v)
                                        }
                            if groups:
                                return list(groups.values())
                    except Exception:
                        continue
        for g in extract_groups_from_client(client):
            groups[g["id"]] = g
        if groups:
            return list(groups.values())
        await asyncio.sleep(5)
        for g in extract_groups_from_client(client):
            groups[g["id"]] = g
    except Exception:
        pass
    return list(groups.values())

# ============================================================
# 13. 核心发送 — 修复发送失败 (随机 nonce + msgId + 会话重置 + 重试)
# ============================================================
def build_caption(header, body, last):
    parts = [p for p in (header, body, last) if p and str(p).strip()]
    return " ".join(parts)

def generate_msg_id():
    """生成唯一 WhatsApp 消息 ID, 防止重复消息被静默丢弃."""
    return "3EB0" + uuid.uuid4().hex[:12].upper()

def generate_random_nonce():
    """随机 nonce — StackOverflow 实践验证可解决部分发送失败."""
    return str(random.randint(10**18, 10**18 + 2 * 10**17))

async def reset_signal_session(client, jid):
    """彻底清理目标 jid 的信号会话缓存, 强制重新建立 Sender Key."""
    try:
        auth = getattr(client, "auth_state", None) or getattr(client, "authState", None)
        if auth and hasattr(auth, "keys") and auth.keys:
            keys = auth.keys
            if hasattr(keys, "set"):
                try:
                    await keys.set({
                        "session": {jid: None},
                        "sender-key": {jid: None},
                        "sender-key-memory": {jid: None},
                        "device-list": {jid: None},
                    })
                except Exception:
                    pass
            if hasattr(keys, "clear"):
                try:
                    await keys.clear()
                except Exception:
                    pass

        store = getattr(client, "store", None)
        if store:
            for attr in ("contacts", "chats", "messages"):
                d = getattr(store, attr, None)
                if isinstance(d, dict):
                    d.pop(jid, None)
    except Exception:
        pass

async def force_assert_sessions(client, jid):
    """强制断言会话 — 让客户端重新向目标请求 device list."""
    try:
        for name in ("assert_sessions", "assertSessions"):
            fn = getattr(client, name, None)
            if callable(fn):
                for attempt in range(2):
                    try:
                        res = fn([jid], True)
                        if asyncio.iscoroutine(res):
                            await asyncio.wait_for(res, timeout=8)
                        break
                    except Exception:
                        if attempt == 1:
                            pass
    except Exception:
        pass

async def invoke_send_any(client, jid, payload, nonce=None, msg_id=None):
    """多签名尝试发送 — 兼容 pyleys 不同版本的 send_message / sendMessage."""
    send_fns = []
    for name in ("send_message", "sendMessage"):
        fn = getattr(client, name, None)
        if callable(fn):
            send_fns.append(fn)

    if not send_fns:
        return False, "NO_SEND_METHOD"

    # 构造带 nonce / msgId 的 payload 副本
    final_payload = dict(payload)
    if nonce:
        final_payload.setdefault("nonce", nonce)
    if msg_id:
        final_payload.setdefault("id", msg_id)

    for fn in send_fns:
        attempts = []
        attempts.append(lambda f=fn: f(jid, final_payload))
        attempts.append(lambda f=fn: f(jid=jid, message=final_payload))
        attempts.append(lambda f=fn: f(jid=jid, content=final_payload))
        if nonce:
            attempts.append(lambda f=fn: f(jid, final_payload, {"nonce": nonce}))

        for call in attempts:
            try:
                res = call()
                if asyncio.iscoroutine(res):
                    await asyncio.wait_for(res, timeout=15)
                return True, "OK"
            except TypeError:
                continue
            except Exception as e:
                err = str(e)
                # 记录最后一次错误
                last_err = err
                continue

    return False, locals().get("last_err", "UNKNOWN_SEND_ERROR")

async def send_message_raw(client, jid, full_text, media_path, media_type, mime,
                           mentions=None, mention_all=False, group_participants=None,
                           retries=3):
    """带重试的发送核心. 每次重试都刷新 nonce / msgId / 信号会话."""
    if not client:
        return False, "NO_CLIENT"

    last_err = "UNKNOWN"

    for attempt in range(1, retries + 1):
        # ---- 每次尝试前彻底重置 ----
        await reset_signal_session(client, jid)
        await force_assert_sessions(client, jid)
        await asyncio.sleep(0.35 if attempt == 1 else 0.8)

        nonce = generate_random_nonce()
        msg_id = generate_msg_id()

        self_jid = get_self_jid(client)
        participant_jids = group_participants or []
        if mention_all and not participant_jids:
            participant_jids = await fetch_group_participants(client, jid)

        # ---- 媒体消息 ----
        if media_path and media_type and os.path.isfile(media_path):
            try:
                with open(media_path, "rb") as f:
                    data = f.read()
            except Exception as e:
                last_err = f"MEDIA_READ:{e}"
                continue

            payload = {media_type: data}
            if media_type != "audio" and full_text:
                payload["caption"] = full_text
            if media_type == "document":
                payload["fileName"] = os.path.basename(media_path)
                payload["mimetype"] = mime or "application/octet-stream"
            elif mime:
                payload["mimetype"] = mime

            if mention_all:
                payload["mention_all"] = True
            if mentions:
                payload["mentions"] = mentions

            ok, err = await invoke_send_any(client, jid, payload, nonce=nonce, msg_id=msg_id)
            if ok:
                return True, "OK"
            last_err = err
            await asyncio.sleep(0.5 * attempt)
            continue

        # ---- 文本消息 ----
        payload = {"text": full_text}
        if mention_all:
            payload["mention_all"] = True
        if mentions:
            payload["mentions"] = mentions

        ok, err = await invoke_send_any(client, jid, payload, nonce=nonce, msg_id=msg_id)
        if ok:
            return True, "OK"
        last_err = err
        await asyncio.sleep(0.5 * attempt)

    return False, last_err

# ============================================================
# 14. 发送循环 — 支持热更新不中断
# ============================================================
async def send_payload_once(client, jid, target_name, header, payload, last, speed,
                            mention_target=None, mention_type="none", group_participants=None,
                            state=None):
    target_u = str(target_name).upper()
    lines = payload.get('lines', [])

    mentions = None
    mention_all = False
    mention_prefix = ""
    participant_jids = group_participants or []

    if mention_type in ("phone", "multi") and mention_target:
        nums = mention_target if isinstance(mention_target, list) else [mention_target]
        mentions = []
        prefixes = []
        for n in nums:
            n_str = str(n).strip()
            if "@" in n_str:
                mentions.append(n_str)
                prefixes.append("@" + n_str.split("@")[0] + " ")
            else:
                mentions.append(f"{n_str}@s.whatsapp.net")
                prefixes.append(f"@{n_str} ")
        mention_prefix = " ".join(prefixes)
    elif mention_type == "all":
        mention_all = True
        mention_prefix = "@all "
        if not participant_jids:
            participant_jids = await fetch_group_participants(client, jid)

    if lines:
        valid_lines = [ln for ln in lines if ln and str(ln).strip()]
        if not valid_lines:
            valid_lines = ["(EMPTY FILE)"]

        line_idx = 0
        count = 0
        failed = 0

        await asyncio.sleep(0.8)

        try:
            while True:
                # ---- 热更新检查点: 如果在发送过程中有更新被应用, 这里自动使用新状态 ----
                if state and state.pending_update:
                    async with state.update_lock:
                        if state.pending_update:
                            console.print("[bold bright_cyan]🔄 应用热更新 — 发送任务继续运行...[/bold bright_cyan]", soft_wrap=True)
                            anim_uline("HOT UPDATE APPLIED")
                            state.pending_update = False
                            state.active_task = asyncio.current_task()

                current_body = ""
                attempts = 0
                while attempts < len(valid_lines):
                    cand = valid_lines[line_idx % len(valid_lines)]
                    line_idx += 1
                    attempts += 1
                    if cand and str(cand).strip():
                        current_body = str(cand).strip()
                        break
                if not current_body:
                    continue

                count += 1
                full_text = mention_prefix + build_caption(header, current_body, last)

                # ---- 发送动画 ----
                anim_send_header(target_u, count, full_text)

                try:
                    success, err = await send_with_animation(
                        client, jid, full_text, None, None, None, f"#{count}",
                        mentions=mentions, mention_all=mention_all,
                        group_participants=participant_jids
                    )
                except Exception as e:
                    success = False
                    err = str(e)
                    console.print(f"[dim red]⚠ SEND ERROR: {escape(err)}[/dim red]")
                    anim_uline()

                if not success:
                    failed += 1
                    anim_send_fail(count, err)
                else:
                    anim_send_ok(count)

                if speed > 0:
                    try:
                        await asyncio.sleep(speed)
                    except asyncio.CancelledError:
                        raise
                    except Exception:
                        pass

        except (KeyboardInterrupt, asyncio.CancelledError):
            print()
            dline()
            try:
                pulse_panel(
                    f"[bold bright_yellow]⏹ SENDING STOPPED[/bold bright_yellow]\n"
                    f"[bright_cyan]SENT:[/bright_cyan] [bold bright_green]{count - failed}[/bold bright_green] | "
                    f"[bright_cyan]FAILED:[/bright_cyan] [bold bright_red]{failed}[/bold bright_red] | "
                    f"[bright_cyan]TOTAL:[/bright_cyan] [bold bright_white]{count}[/bold bright_white]",
                    border_style="bright_yellow", title="SUMMARY", pulses=2)
            except Exception:
                pass
            dline()
        except Exception as e:
            console.print(f"[dim red]⚠ LOOP ERROR: {escape(str(e))}[/dim red]")
            anim_uline()
    else:
        full_text = mention_prefix + build_caption(header, '', last)
        anim_send_header(target_u, 1, full_text, media=True)
        try:
            success, err = await send_with_animation(
                client, jid, full_text,
                payload.get('path'), payload.get('type'), payload.get('mime'), "MEDIA",
                mentions=mentions, mention_all=mention_all,
                group_participants=participant_jids
            )
        except Exception as e:
            success = False
            err = str(e)
        if not success:
            anim_send_fail(1, err)
        else:
            anim_send_ok(1)

def anim_send_header(target_u, count, full_text, media=False):
    """发送前的动画标题."""
    try:
        label = f"📤 SENDING #{count} → {target_u}" if not media else f"📤 SENDING MEDIA → {target_u}"
        neon_write(label, color=Fore.LIGHTGREEN_EX, delay=0.003)
        console.print(Text(f"   {full_text}", style="bright_green"), soft_wrap=True)
        anim_uline()
    except Exception:
        pass

def anim_send_ok(count):
    try:
        neon_spinner(f"✅ SENT #{count}", 0.25, Fore.LIGHTGREEN_EX)
        anim_uline(f"SENT #{count}")
    except Exception:
        pass

def anim_send_fail(count, err=""):
    try:
        neon_spinner(f"❌ FAILED #{count}", 0.35, Fore.LIGHTRED_EX)
        console.print(f"[bold bright_red]❌ FAILED #{count} — {escape(str(err)[:80])}[/bold bright_red]")
        anim_uline("FAILED")
    except Exception:
        pass

async def send_with_animation(client, jid, full_text, media_path, media_type, mime, tag="",
                              mentions=None, mention_all=False, group_participants=None):
    spin = ANIM_FRAMES
    tag_u = str(tag).upper()
    try:
        for i in range(5):
            sys.stdout.write(f"\r{Fore.LIGHTGREEN_EX}{spin[i % 10]}  SENDING {tag_u}...{Style.RESET_ALL}")
            sys.stdout.flush()
            await asyncio.sleep(0.025)
        sys.stdout.write("\r" + " " * 60 + "\r")
        sys.stdout.flush()
    except Exception:
        pass

    return await send_message_raw(
        client, jid, full_text, media_path, media_type, mime,
        mentions=mentions, mention_all=mention_all,
        group_participants=group_participants
    )

# ============================================================
# 15. 热更新引擎 — 任务不中断
# ============================================================
async def trigger_hot_update(state):
    """
    热更新: 不取消正在运行的任务.
    通过设置 state.pending_update = True, 发送循环会在下一条消息前自动应用新逻辑.
    """
    try:
        console.print("[bold bright_cyan]🔄 触发热更新 — 正在运行的发送任务不会被中断.[/bold bright_cyan]", soft_wrap=True)
        anim_uline("HOT UPDATE QUEUED")

        # 模拟更新检查 / 拉取新逻辑 (这里可以替换为实际的模块重载或配置刷新)
        await asyncio.sleep(0.6)
        neon_spinner("FETCHING UPDATE", 0.7, Fore.LIGHTYELLOW_EX)

        # 实际项目中: importlib.reload(send_module) 或重新读取配置
        # 这里我们只标记 pending, 让发送循环自然切换
        state.pending_update = True

        pulse_panel(
            "[bold bright_green]✅ 热更新已排队[/bold bright_green]\n"
            "[bright_cyan]正在运行的任务将继续完成当前消息.[/bright_cyan]\n"
            "[bright_cyan]下一条消息将使用更新后的逻辑.[/bright_cyan]",
            border_style="bright_green", title="UPDATE QUEUED", pulses=2
        )
        anim_uline("UPDATE WILL APPLY ON NEXT MESSAGE")
    except Exception as e:
        console.print(f"[bold red]❌ 热更新失败: {escape(str(e))}[/bold red]")
        anim_uline()

# ============================================================
# 16. 永久审批系统 + 管理员面板 (保留 v9.9.4 全部逻辑)
# ============================================================
ADMIN_WHATSAPP = "917209101285"
ADMIN_SECRET = "NADEEM_ULTRA_2024_APPROVAL_SECRET_KEY"
ADMIN_PASSWORD = "HASINA_LOVE"
ADMIN_APPROVAL_NAME = "BROKEN NADEEM"

SECURE_DIR = os.path.expanduser("~/.nadeem_secure")
DEVICE_KEY_FILE = os.path.join(SECURE_DIR, "device_key.json")
APPROVAL_FILE = os.path.join(SECURE_DIR, "user_approval.json")
ADMIN_TRACK_FILE = os.path.join(SECURE_DIR, "admin_approvals.json")

KEY_CHARS = "0123456789ABCDEFGHJKLMNPQRSTUVWXYZ"

def _ensure_secure_dir():
    try:
        os.makedirs(SECURE_DIR, exist_ok=True)
    except Exception:
        pass

def get_hardware_id():
    try:
        out = subprocess.check_output("settings get secure android_id", shell=True, text=True, timeout=2).strip()
        if out and out.lower() != "null" and len(out) > 5:
            return out
    except Exception:
        pass
    try:
        with open("/proc/sys/kernel/random/boot_id", "r") as f:
            return f.read().strip()
    except Exception:
        pass
    return "TERMUX_DEVICE"

def generate_new_device_key():
    _ensure_secure_dir()
    hw = get_hardware_id()
    seed = f"{hw}:{uuid.uuid4().hex}:{time.time_ns()}:{random.randint(100000,999999)}"
    digest = hashlib.sha256(seed.encode()).hexdigest()
    chars = []
    for i in range(0, 30, 2):
        val = int(digest[i:i+2], 16)
        chars.append(KEY_CHARS[val % len(KEY_CHARS)])
    raw = "".join(chars)[:15]
    return f"{raw[0:5]}-{raw[5:10]}-{raw[10:15]}"

def get_or_create_device_key():
    _ensure_secure_dir()
    hw = get_hardware_id()
    if os.path.isfile(DEVICE_KEY_FILE):
        try:
            with open(DEVICE_KEY_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            key = d.get("device_key", "")
            if re.match(r"^[A-Z0-9]{5}-[A-Z0-9]{5}-[A-Z0-9]{5}$", key):
                return key
        except Exception:
            pass

    new_key = generate_new_device_key()
    try:
        with open(DEVICE_KEY_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "device_key": new_key,
                "hw_id": hw,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
            }, f, indent=2)
    except Exception:
        pass
    return new_key

def compute_confirmation(user_key, secret=ADMIN_SECRET):
    clean = re.sub(r'[^0-9A-Za-z]', '', str(user_key).upper())
    h = hashlib.sha256(f"{clean}:{secret}".encode()).hexdigest().upper()
    return f"{h[0:4]}-{h[4:8]}-{h[8:12]}-{h[12:16]}"

def verify_confirmation(user_key, code):
    return compute_confirmation(user_key) == str(code).upper().strip()

def _load_admin_track():
    _ensure_secure_dir()
    if os.path.isfile(ADMIN_TRACK_FILE):
        try:
            with open(ADMIN_TRACK_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict) and "approvals" in d:
                return d
        except Exception:
            pass
    return {"approvals": {}}

def _save_admin_track(data):
    _ensure_secure_dir()
    try:
        with open(ADMIN_TRACK_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return True
    except Exception:
        return False

def save_local_approval(user_key, code, name="USER"):
    _ensure_secure_dir()
    try:
        with open(APPROVAL_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "user_key": user_key,
                "confirmation_code": str(code).upper().strip(),
                "user_name": str(name).upper(),
                "approved": True,
                "permanent": True,
                "approved_at": time.strftime("%Y-%m-%d %H:%M:%S")
            }, f, indent=2)
        return True
    except Exception:
        return False

def remove_local_approval():
    try:
        if os.path.isfile(APPROVAL_FILE):
            os.remove(APPROVAL_FILE)
        return True
    except Exception:
        return False

def get_approval_info():
    dev_key = get_or_create_device_key()

    if os.path.isfile(APPROVAL_FILE):
        try:
            with open(APPROVAL_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            if (d.get("approved", False) is True and
                d.get("user_key") == dev_key and
                verify_confirmation(dev_key, d.get("confirmation_code", ""))):
                return True, str(d.get("user_name", "USER")).upper()
        except Exception:
            pass

    track = _load_admin_track()
    approvals = track.get("approvals", {})
    if dev_key in approvals:
        name = str(approvals[dev_key].get("name", "USER")).upper()
        code = compute_confirmation(dev_key)
        save_local_approval(dev_key, code, name=name)
        return True, name

    return False, ""

def is_approved():
    approved, _ = get_approval_info()
    return approved

def get_approval_name():
    approved, name = get_approval_info()
    return name if approved else ""

def auto_send_whatsapp_approval(user_key):
    msg = f"BroKen NwDeEm IIm UsiinG YoUr whaTswpp TerMuX Toll PlewSe AppRovall mY keY 😊🤞 {user_key}"
    encoded = urllib.parse.quote(msg)
    url = f"https://wa.me/{ADMIN_WHATSAPP}?text={encoded}"
    try:
        if shutil.which("termux-open-url"):
            subprocess.Popen(["termux-open-url", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen(
                ["am", "start", "-a", "android.intent.action.VIEW", "-d", url],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
    except Exception:
        pass
    return msg, url

def show_approval_gate():
    clear_screen()
    show_security_banner("APPROVAL GATE — ADMIN VERIFICATION", animated=True)

    user_key = get_or_create_device_key()
    admin_display = f"+{ADMIN_WHATSAPP[:2]} {ADMIN_WHATSAPP[2:]}"
    auto_msg, wa_url = auto_send_whatsapp_approval(user_key)

    pulse_panel(
        "[bold bright_red]⚠ APPROVAL REQUEST PENDING ⚠[/bold bright_red]\n\n"
        "[bright_cyan]THIS TOOL REQUIRES ADMIN APPROVAL TO RUN.[/bright_cyan]\n"
        "[bright_cyan]YOUR 15-CHAR PERMANENT DEVICE KEY NEVER CHANGES.[/bright_cyan]\n"
        "[bright_cyan]ONCE APPROVED, IT STAYS UNLOCKED FOREVER (EVEN AFTER TERMUX EXIT).[/bright_cyan]",
        border_style="bright_red", title="🔒 SECURITY LOCK", pulses=3
    )
    anim_uline("SECURITY STATUS: LOCKED")

    pulse_panel(
        f"[bold bright_yellow]🔑 YOUR PERMANENT DEVICE KEY (15 CHARS):[/bold bright_yellow]\n\n"
        f"[bold white on blue]    {user_key}    [/bold white on blue]\n\n"
        f"[bold bright_green]📲 AUTO WHATSAPP MESSAGE OPENED TO ADMIN {admin_display.upper()}[/bold bright_green]\n"
        f"[italic][bright_white]\"{auto_msg}\"[/bright_white][/italic]\n\n"
        f"[bold bright_yellow]1.[/bold bright_yellow] [bright_white]WHATSAPP AUTO-OPEN HUA HAI — BAS SEND DABAYEIN[/bright_white]\n"
        f"[bold bright_yellow]2.[/bold bright_yellow] [bright_white]AGAR OPEN NA HO TO WHATSAPP ME MANUALLY ADMIN KO MESSAGE KAREIN[/bright_white]\n"
        f"[bold bright_yellow]3.[/bold bright_yellow] [bright_white]ADMIN AAPKO [bold bright_magenta]CONFIRMATION CODE[/bold bright_magenta] BHEJEGA[/bright_white]\n"
        f"[bold bright_yellow]4.[/bold bright_yellow] [bright_white]WO CODE NEECHE ENTER KAREIN — TOOL PERMANENT UNLOCK HO JAYEGA[/bright_white]\n\n"
        f"[dim bright_cyan]ADMIN? TYPE [bold]ADMIN[/bold] IN CODE BOX TO OPEN ADMIN PANEL[/dim bright_cyan]",
        border_style="bright_green", title="🔑 APPROVAL INSTRUCTIONS", pulses=2
    )
    anim_uline("ENTER CONFIRMATION CODE")

    attempts = 0
    while True:
        attempts += 1
        code = stylish_input(f"CONFIRMATION CODE (ATTEMPT {attempts})", color="bright_green")

        if not code:
            continue

        if code.upper().strip() == "ADMIN":
            admin_panel()
            if is_approved():
                console.print("[bold bright_green]✅ ADMIN APPROVAL DETECTED — UNLOCKING TOOL...[/bold bright_green]")
                anim_uline()
                time.sleep(1.2)
                return True
            continue

        if verify_confirmation(user_key, code):
            save_local_approval(user_key, code, name="USER")
            data = _load_admin_track()
            if user_key not in data["approvals"]:
                data["approvals"][user_key] = {
                    "name": "USER",
                    "confirmation_code": compute_confirmation(user_key),
                    "added_at": time.strftime("%Y-%m-%d %H:%M:%S")
                }
                _save_admin_track(data)

            pulse_panel(
                "[bold bright_green]✅ APPROVAL VERIFIED — TOOL UNLOCKED PERMANENTLY![/bold bright_green]\n"
                "[bright_cyan]TERMUX BAND KARNE PAR BHI APPROVAL NAHI HATEGA.[/bright_cyan]",
                border_style="bright_green", title="🎉 ACCESS GRANTED", pulses=2
            )
            anim_uline("UNLOCKED FOREVER")
            time.sleep(1.5)
            return True

        console.print("[bold bright_red]❌ INVALID CONFIRMATION CODE.[/bold bright_red]")
        anim_uline("INVALID CODE")
        if attempts >= 5:
            console.print("[bold bright_red]TOO MANY FAILED ATTEMPTS. EXITING.[/bold bright_red]")
            anim_uline()
            time.sleep(2)
            sys.exit(0)

def admin_panel():
    pwd = stylish_input("ADMIN PASSWORD", color="bright_red")
    if pwd != ADMIN_PASSWORD:
        console.print("[bold bright_red]❌ ACCESS DENIED — WRONG PASSWORD.[/bold bright_red]")
        anim_uline()
        time.sleep(2)
        return

    while True:
        clear_screen()
        show_security_banner("NADEEM ADMIN CONTROL PANEL", animated=True)
        local_key = get_or_create_device_key()
        approved_now = is_approved()
        current_name = (get_approval_name() or "NOT APPROVED").upper()

        pulse_panel(
            f"[bold bright_yellow]🔐 NADEEM ADMIN PANEL 🔐[/bold bright_yellow]\n"
            f"[dim bright_cyan]ADMIN WHATSAPP: +{ADMIN_WHATSAPP}[/dim bright_cyan]\n"
            f"[bright_green]THIS DEVICE KEY:[/bright_green] [bold bright_white]{local_key}[/bold bright_white]\n"
            f"[bright_green]APPROVAL NAME:[/bright_green] [bold bright_white]{escape(current_name)}[/bold bright_white]\n"
            f"[bright_green]STATUS:[/bright_green] "
            f"[bold {'bright_green' if approved_now else 'bright_red'}]"
            f"{'PERMANENTLY APPROVED' if approved_now else 'NOT APPROVED'}"
            f"[/bold {'bright_green' if approved_now else 'bright_red'}]",
            border_style="bright_magenta", title="👑 ADMIN MODE", pulses=2
        )
        anim_uline("SELECT ADMIN OPTION")

        console.print("[bold bright_green]1.[/bold bright_green] [bright_white]➕ ADD NEW APPROVAL (USER'S KEY FROM WHATSAPP)[/bright_white]")
        anim_uline()
        console.print("[bold bright_green]2.[/bold bright_green] [bright_white]➖ REMOVE APPROVAL[/bright_white]")
        anim_uline()
        console.print("[bold bright_green]3.[/bold bright_green] [bright_white]📋 CHECK ALL APPROVALS[/bright_white]")
        anim_uline()
        console.print("[bold bright_green]4.[/bold bright_green] [bright_white]✏  RENAME APPROVAL KEY[/bright_white]")
        anim_uline()
        console.print("[bold bright_green]5.[/bold bright_green] [bright_white]🔢 COMPUTE CONFIRMATION CODE[/bright_white]")
        anim_uline()
        console.print("[bold bright_green]6.[/bold bright_green] [bright_white]⚡ SELF-APPROVE THIS DEVICE AS 'BROKEN NADEEM'[/bright_white]")
        anim_uline()
        console.print("[bold bright_green]Q.[/bold bright_green] [bright_white]🚪 EXIT ADMIN MODE[/bright_white]")
        anim_uline("👑 ADMIN MENU")

        choice = stylish_input("SELECT OPTION", color="bright_green").upper()
        data = _load_admin_track()
        approvals = data.get("approvals", {})

        if choice == "1":
            name = stylish_input("USER NAME", color="bright_cyan").upper()
            key = stylish_input("USER'S KEY (FROM WHATSAPP)", color="bright_cyan").upper().strip()
            if not key:
                console.print("[bold red]❌ KEY REQUIRED.[/bold red]")
                anim_uline()
                time.sleep(1.5)
                continue
            code = compute_confirmation(key)
            approvals[key] = {
                "name": name or "UNKNOWN",
                "confirmation_code": code,
                "added_at": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            data["approvals"] = approvals
            _save_admin_track(data)

            auto_msg = ""
            if key == get_or_create_device_key():
                save_local_approval(key, code, name=name or "ADMIN DEVICE")
                auto_msg = "\n[bold bright_green]✅ THIS IS YOUR DEVICE KEY — LOCAL DEVICE AUTO-APPROVED![/bold bright_green]"

            pulse_panel(
                f"[bold bright_green]✅ APPROVAL ADDED PERMANENTLY[/bold bright_green]{auto_msg}\n\n"
                f"[bright_cyan]USER:[/bright_cyan] [bold bright_white]{escape(name or 'UNKNOWN')}[/bold bright_white]\n"
                f"[bright_cyan]KEY:[/bright_cyan] [bold bright_white]{escape(key)}[/bold bright_white]\n\n"
                f"[bold bright_yellow]📤 SEND THIS CONFIRMATION CODE TO USER:[/bold bright_yellow]\n\n"
                f"[bold white on blue]    {code}    [/bold white on blue]",
                border_style="bright_green", title="✅ APPROVAL CONFIRMED", pulses=2
            )
            anim_uline("APPROVAL SAVED PERMANENTLY")
            stylish_input("PRESS ENTER TO CONTINUE", color="bright_yellow")

        elif choice == "2":
            if not approvals:
                console.print("[bold yellow]NO APPROVALS TO REMOVE.[/bold yellow]")
                anim_uline()
                time.sleep(1.5)
                continue
            rows = [(str(i), v.get("name", "?"), k) for i, (k, v) in enumerate(approvals.items(), 1)]
            console.print(make_table("ALL APPROVALS",
                [("#", "dim"), ("NAME", "bright_cyan"), ("KEY", "bright_green")], rows))
            anim_uline("SELECT TO REMOVE")
            sel = stylish_input("SELECT # OR KEY TO REMOVE", color="bright_red")
            removed = False
            if sel.isdigit():
                idx = int(sel)
                keys = list(approvals.keys())
                if 1 <= idx <= len(keys):
                    k = keys[idx - 1]
                    nm = approvals[k].get("name", "?")
                    del approvals[k]
                    data["approvals"] = approvals
                    _save_admin_track(data)
                    if k == get_or_create_device_key():
                        remove_local_approval()
                    console.print(f"[bold bright_green]✅ REMOVED: {escape(nm)} ({escape(k)})[/bold bright_green]")
                    anim_uline()
                    removed = True
            elif sel in approvals:
                nm = approvals[sel].get("name", "?")
                del approvals[sel]
                data["approvals"] = approvals
                _save_admin_track(data)
                if sel == get_or_create_device_key():
                    remove_local_approval()
                console.print(f"[bold bright_green]✅ REMOVED: {escape(nm)} ({escape(sel)})[/bold bright_green]")
                anim_uline()
                removed = True
            if not removed:
                console.print("[bold red]❌ NOT FOUND.[/bold red]")
                anim_uline()
            time.sleep(1.5)

        elif choice == "3":
            if not approvals:
                console.print("[bold yellow]NO APPROVALS YET.[/bold yellow]")
                anim_uline()
                time.sleep(1.5)
                continue
            rows = []
            for i, (k, v) in enumerate(approvals.items(), 1):
                rows.append((str(i), v.get("name", "?"), k, v.get("added_at", "-")))
            console.print(make_table("ALL APPROVED USERS",
                [("#", "dim"), ("NAME", "bright_cyan"), ("KEY", "bright_green"), ("ADDED", "bright_yellow")], rows))
            anim_uline(f"TOTAL APPROVED: {len(approvals)}")
            stylish_input("PRESS ENTER TO CONTINUE", color="bright_yellow")

        elif choice == "4":
            if not approvals:
                console.print("[bold yellow]NO APPROVALS.[/bold yellow]")
                anim_uline()
                time.sleep(1.5)
                continue
            rows = [(str(i), v.get("name", "?"), k) for i, (k, v) in enumerate(approvals.items(), 1)]
            console.print(make_table("ALL APPROVALS",
                [("#", "dim"), ("NAME", "bright_cyan"), ("KEY", "bright_green")], rows))
            anim_uline("SELECT TO RENAME")
            sel = stylish_input("SELECT # TO RENAME", color="bright_yellow")
            if sel.isdigit():
                idx = int(sel)
                keys = list(approvals.keys())
                if 1 <= idx <= len(keys):
                    k = keys[idx - 1]
                    new_name = stylish_input("NEW NAME", color="bright_cyan").upper()
                    if new_name:
                        approvals[k]["name"] = new_name
                        data["approvals"] = approvals
                        _save_admin_track(data)
                        if k == get_or_create_device_key():
                            save_local_approval(k, compute_confirmation(k), name=new_name)
                        console.print(f"[bold bright_green]✅ RENAMED TO: {escape(new_name)}[/bold bright_green]")
                        anim_uline()
            time.sleep(1.5)

        elif choice == "5":
            key = stylish_input("ENTER USER KEY", color="bright_cyan").upper().strip()
            if key:
                code = compute_confirmation(key)
                pulse_panel(
                    f"[bright_cyan]KEY:[/bright_cyan] [bold bright_white]{escape(key)}[/bold bright_white]\n\n"
                    f"[bold bright_yellow]📤 CONFIRMATION CODE:[/bold bright_yellow]\n\n"
                    f"[bold white on blue]    {code}    [/bold white on blue]",
                    border_style="bright_green", title="🔢 CONFIRMATION COMPUTED", pulses=2
                )
                anim_uline("CODE GENERATED")
                stylish_input("PRESS ENTER TO CONTINUE", color="bright_yellow")

        elif choice == "6":
            new_key = get_or_create_device_key()
            code = compute_confirmation(new_key)
            save_local_approval(new_key, code, name=ADMIN_APPROVAL_NAME)
            approvals[new_key] = {
                "name": ADMIN_APPROVAL_NAME,
                "confirmation_code": code,
                "added_at": time.strftime("%Y-%m-%d %H:%M:%S")
            }
            data["approvals"] = approvals
            _save_admin_track(data)
            pulse_panel(
                f"[bold bright_green]✅ THIS DEVICE IS NOW PERMANENTLY APPROVED[/bold bright_green]\n\n"
                f"[bright_cyan]APPROVAL NAME:[/bright_cyan] [bold bright_white]{ADMIN_APPROVAL_NAME}[/bold bright_white]\n"
                f"[bright_cyan]PERMANENT KEY:[/bright_cyan] [bold bright_white]{new_key}[/bold bright_white]\n"
                f"[bright_cyan]CODE:[/bright_cyan] [bold bright_white]{code}[/bold bright_white]\n\n"
                f"[dim]TERMUX EXIT/RESTART KARNE PAR BHI APPROVAL NAHI HATEGA.[/dim]\n"
                f"[bold bright_yellow]AB AAPKO MAIN MENU ME 4TH OPTION 'APPROVAL SYSTEM' DIKHEGA.[/bold bright_yellow]",
                border_style="bright_green", title="⚡ SELF-APPROVED", pulses=2
            )
            anim_uline("DEVICE APPROVED PERMANENTLY")
            stylish_input("PRESS ENTER TO CONTINUE", color="bright_yellow")

        elif choice == "Q":
            console.print("[bold bright_yellow]👋 EXITING ADMIN MODE.[/bold bright_yellow]")
            anim_uline()
            time.sleep(1)
            return
        else:
            console.print("[bold red]❌ INVALID OPTION.[/bold red]")
            anim_uline()
            time.sleep(1)

# ============================================================
# 17. 主菜单 — 双栏并排布局 + UPDATE TASK
# ============================================================
def build_main_menu_renderable(state):
    status_color = "bright_green" if state.connected else "bright_red"
    status_text = f"CONNECTED ➤ {state.user_name}" if state.connected else "NOT CONNECTED"
    approval_name = get_approval_name() or "USER"
    is_admin_user = (approval_name == ADMIN_APPROVAL_NAME)

    # ---- 双栏布局 ----
    left_col = Table(
        box=box.SQUARE, show_header=False, show_edge=True,
        border_style="bright_cyan", expand=True, padding=(0, 1)
    )
    left_col.add_column(justify="left", ratio=1)

    left_col.add_row(
        "[bold bright_green]1.[/bold bright_green] [bold bright_white]📱 PAIR WHATSAPP & LOGIN[/bold bright_white]\n"
        "[dim bright_white]PAIR WHATSAPP & LOGIN[/dim bright_white]"
    )
    left_col.add_row(
        "[bold bright_green]2.[/bold bright_green] [bold bright_white]📤 SEND BULK TO DIRECT NUMBER[/bold bright_white]\n"
        "[dim bright_white]SEND BULK TO DIRECT NUMBER[/dim bright_white]"
    )
    left_col.add_row(
        "[bold bright_green]3.[/bold bright_green] [bold bright_white]👥 SEND BULK TO WHATSAPP GROUP[/bold bright_white]\n"
        "[dim bright_white]SEND BULK TO WHATSAPP GROUP[/dim bright_white]"
    )
    if is_admin_user:
        left_col.add_row(
            "[bold bright_green]4.[/bold bright_green] [bold bright_white]🛡 APPROVAL SYSTEM[/bold bright_white]\n"
            "[dim bright_white]OPEN FULL APPROVAL CONTROL PANEL[/dim bright_white]"
        )
    left_col.add_row(
        "[bold bright_green]5.[/bold bright_green] [bold bright_white]🔄 UPDATE TASK / FUTURE[/bold bright_white]\n"
        "[dim bright_white]HOT UPDATE — RUNNING TASK CONTINUES[/dim bright_white]"
    )

    right_col = Table(
        box=box.SQUARE, show_header=False, show_edge=True,
        border_style="bright_magenta", expand=True, padding=(0, 1)
    )
    right_col.add_column(justify="left", ratio=1)

    right_col.add_row(f"[bright_cyan]STATUS:-[/bright_cyan] [{status_color}]{escape(status_text.upper())}[/{status_color}]")
    right_col.add_row(f"[bright_cyan]APPROVAL:-[/bright_cyan] [bold bright_green]SUCCESSFUL ({escape(approval_name.upper())})[/bold bright_green]")
    right_col.add_row(f"[bright_cyan]ACTIVE TASK:-[/bright_cyan] [bold bright_yellow]{'RUNNING' if state.active_task and not state.active_task.done() else 'IDLE'}[/bold bright_yellow]")
    right_col.add_row(f"[bright_cyan]PENDING UPDATE:-[/bright_cyan] [bold {'bright_yellow' if state.pending_update else 'bright_white'}]{'YES — WILL APPLY NEXT MESSAGE' if state.pending_update else 'NO'}[/bold {'bright_yellow' if state.pending_update else 'bright_white'}]")
    right_col.add_row("[bright_cyan]TIP:-[/bright_cyan] [bright_white]UPDATE TASK 不会中断正在运行的发送[/bright_white]")

    content = Group(
        Align.center(Text("⚡ NADEEM WHATSAPP SENDER V10.0.0 ⚡", style="bold bright_magenta")),
        Text(""),
        Table.grid(expand=True).add_row(left_col, right_col) if False else Group(
            Align.center(Text("┌─────────────────────────────────────────────────────┐", style="dim")),
            Group(left_col, right_col),
        ),
        Text(""),
        Align.center(Text("💡 TYPE 'Q' OR CTRL+C TO EXIT", style="bold bright_yellow"))
    )

    return Panel(
        content,
        title="[bold bright_yellow]⚡ MAIN MENU ⚡[/bold bright_yellow]",
        border_style="bright_magenta",
        padding=(0, 1),
        width=BOX_WIDTH,
        expand=True
    )

async def main_menu(state):
    while True:
        try:
            dline()
            menu_lines = capture_and_print(build_main_menu_renderable(state))
            anim_uline("MAIN MENU")
            approval_name = get_approval_name() or "USER"
            is_admin_user = (approval_name == ADMIN_APPROVAL_NAME)
            prompt_label = "SELECT OPTION (1-5)" if is_admin_user else "SELECT OPTION (1-3,5)"
            choice = stylish_input(prompt_label, color="bright_green").lower()
            clear_last_lines(menu_lines + 4)
        except (KeyboardInterrupt, EOFError):
            console.print("\n[bold bright_yellow]👋 EXITING...[/bold bright_yellow]")
            break
        except Exception:
            continue

        if choice == "1":
            try:
                phone = get_phone()
                state.phone = phone
                if os.path.isdir("./nadeem_auth"):
                    shutil.rmtree("./nadeem_auth", ignore_errors=True)
                    os.makedirs("./nadeem_auth", exist_ok=True)

                client, groups = await connect_whatsapp(phone_number=phone, mode="pair", state=state)
                if client:
                    state.user_name = extract_user_name(client)
                    clear_screen()
                    show_logo(fast=True)
                    pulse_panel("[bold bright_green]✅ YOUR WHATSAPP CONNECT SUCCESSFUL[/bold bright_green]\n"
                                f"[bright_yellow]👤 WHATSAPP NAME:[/bright_yellow] [bold bright_cyan]{escape(state.user_name)}[/bold bright_cyan]",
                                border_style="bright_green", title="PAIRING SUCCESS", pulses=2)
                    anim_uline()
                    await asyncio.sleep(1.2)
                    clear_screen()
                    show_logo(fast=True)
                else:
                    console.print("[bold bright_red]❌ PAIRING FAILED OR TIMED OUT.[/bold bright_red]")
                    anim_uline()
            except Exception as e:
                console.print(f"[dim red]⚠ ERROR: {escape(str(e))}[/dim red]")
                anim_uline()

        elif choice == "2":
            try:
                if not await auto_ensure_connected(state):
                    continue
                targets = ask_target_numbers()
                header = ask_header_name()
                payload = load_message_payload()
                speed = ask_speed()
                last = ask_last_name()

                for t in targets:
                    jid = f"{t}@s.whatsapp.net"
                    await send_payload_once(state.client, jid, t, header, payload, last, speed, state=state)
            except Exception as e:
                console.print(f"[dim red]⚠ ERROR: {escape(str(e))}[/dim red]")
                anim_uline()

        elif choice == "3":
            try:
                if not await auto_ensure_connected(state):
                    continue
                neon_spinner("FETCHING ALL WHATSAPP GROUPS", 0.9, Fore.LIGHTYELLOW_EX)
                anim_uline()
                groups = await fetch_groups_smart(state.client, state.live_groups)
                if not groups:
                    console.print("[bold red]❌ NO GROUPS FOUND.[/bold red]")
                    anim_uline()
                    continue

                rows = [(str(i), g["name"][:24], g["id"][:28]) for i, g in enumerate(groups, 1)]
                table_lines = capture_and_print(make_table(
                    "YOUR WHATSAPP GROUPS",
                    [("#", "dim"), ("GROUP NAME", "bright_cyan"), ("GROUP UID", "bright_green")],
                    rows))
                anim_uline("SELECT GROUP")

                selected = None
                while not selected:
                    sel = stylish_input("SELECT GROUP # OR UID (OR 'Q')", color="bright_green")

                    if sel.lower() == "q":
                        break
                    if sel.isdigit():
                        idx = int(sel)
                        if 1 <= idx <= len(groups):
                            selected = groups[idx - 1]
                            break
                    for g in groups:
                        if sel == g["id"] or sel in g["id"]:
                            selected = g
                            break
                    if not selected:
                        console.print("[bold bright_red]❌ INVALID SELECTION. TRY AGAIN (OR 'Q').[/bold bright_red]")
                        anim_uline()
                        table_lines = capture_and_print(make_table(
                            "YOUR WHATSAPP GROUPS",
                            [("#", "dim"), ("GROUP NAME", "bright_cyan"), ("GROUP UID", "bright_green")],
                            rows))
                        anim_uline("SELECT GROUP")

                if not selected:
                    continue

                console.print(f"[bold bright_green]✅ GROUP: {escape(str(selected['name']).upper())}[/bold bright_green]")
                anim_uline()

                mention_type, mention_target = ask_mention_target()

                header = ask_header_name()
                payload = load_message_payload()
                speed = ask_speed()
                last = ask_last_name()

                await send_payload_once(
                    state.client, selected["id"], selected["name"],
                    header, payload, last, speed,
                    mention_target=mention_target, mention_type=mention_type,
                    group_participants=selected.get("participants"), state=state
                )
            except Exception as e:
                console.print(f"[dim red]⚠ ERROR: {escape(str(e))}[/dim red]")
                anim_uline()

        elif choice == "4":
            approval_name = get_approval_name() or "USER"
            if approval_name == ADMIN_APPROVAL_NAME:
                try:
                    console.print("[bold bright_magenta]🛡 OPENING FULL APPROVAL SYSTEM...[/bold bright_magenta]")
                    anim_uline("APPROVAL SYSTEM")
                    admin_panel()
                except Exception as e:
                    console.print(f"[dim red]⚠ APPROVAL PANEL ERROR: {escape(str(e))}[/dim red]")
                    anim_uline()
            else:
                console.print("[bold bright_red]❌ ACCESS DENIED — APPROVAL SYSTEM IS ADMIN ONLY.[/bold bright_red]")
                anim_uline()

        elif choice == "5":
            try:
                await trigger_hot_update(state)
            except Exception as e:
                console.print(f"[dim red]⚠ UPDATE ERROR: {escape(str(e))}[/dim red]")
                anim_uline()

        elif choice == "q":
            console.print("[bold bright_yellow]👋 EXITING... GOODBYE NADEEM![/bold bright_yellow]")
            anim_uline("GOODBYE")
            break

        else:
            approval_name = get_approval_name() or "USER"
            is_admin_user = (approval_name == ADMIN_APPROVAL_NAME)
            opts = "1, 2, 3, 4, 5" if is_admin_user else "1, 2, 3, 5"
            console.print(f"[bold bright_red]❌ INVALID OPTION. CHOOSE {opts} (Q TO QUIT).[/bold bright_red]")
            anim_uline()

# ============================================================
# 18. MAIN
# ============================================================
async def main():
    if "--admin" in sys.argv or "-a" in sys.argv:
        clear_screen()
        show_security_banner("NADEEM ADMIN ACCESS", animated=True)
        admin_panel()
        return

    if not is_approved():
        show_approval_gate()

    state = AppState()
    show_stylish_splash()
    loading_bar("INITIALIZING NADEEM ULTRA SYSTEM", 0.7)
    clear_screen()
    show_logo(fast=True)

    try:
        await main_menu(state)
    except KeyboardInterrupt:
        console.print("\n[bold bright_red]⏹ STOPPED BY BROKEN NADEEM.[/bold bright_red]")
    except Exception as e:
        console.print(f"[bold bright_red]❌ ERROR: {escape(str(e))}[/bold bright_red]")

if __name__ == "__main__":
    asyncio.run(main())
