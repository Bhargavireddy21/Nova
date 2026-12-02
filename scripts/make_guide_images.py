"""Generate the step illustrations for USER_GUIDE.md (Windows and Mac)."""
import sys
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "app" / "static" / "guide"
OUT.mkdir(parents=True, exist_ok=True)

W, H = 640, 360
FONT = "font-family=\"Segoe UI, -apple-system, Helvetica, Arial, sans-serif\""
INK, MUTED, LINE, ACCENT, RED, SOFT = "#0f172a", "#64748b", "#cbd5e1", "#1d4ed8", "#dc2626", "#eff4ff"


def svg(body: str, title: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
            f'aria-label="{title}" {FONT}><title>{title}</title>'
            f'<rect width="{W}" height="{H}" rx="14" fill="#f1f5f9"/>{body}</svg>')


def text(x, y, s, size=13, fill=INK, weight=400, anchor="start"):
    s = s.replace("&", "&amp;").replace("<", "&lt;")
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{s}</text>'


def rect(x, y, w, h, fill="#fff", stroke=LINE, rx=6, sw=1):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def ring(x, y, w, h, n=None):
    out = f'<rect x="{x-4}" y="{y-4}" width="{w+8}" height="{h+8}" rx="9" fill="none" stroke="{RED}" stroke-width="3"/>'
    if n is not None:
        cx, cy = x + w + 4, y - 4
        out += f'<circle cx="{cx}" cy="{cy}" r="12" fill="{RED}"/>' + text(cx, cy + 4.5, str(n), 13, "#fff", 700, "middle")
    return out


def cursor(x, y):
    return (f'<path d="M{x} {y} l0 18 l5 -5 l4 9 l3 -1.5 l-4 -9 l7 0 z" fill="#fff" stroke="{INK}" '
            f'stroke-width="1.4" stroke-linejoin="round"/>')


def win_window(x, y, w, h, title):
    return (rect(x, y, w, h, "#fff", "#94a3b8", 8) + f'<rect x="{x}" y="{y}" width="{w}" height="30" rx="8" fill="#e2e8f0"/>'
            f'<rect x="{x}" y="{y+22}" width="{w}" height="8" fill="#e2e8f0"/>' + text(x + 12, y + 20, title, 12, INK, 600)
            + text(x + w - 78, y + 20, "—     ☐     ✕", 12, MUTED))


def mac_window(x, y, w, h, title):
    return (rect(x, y, w, h, "#fff", "#94a3b8", 10) + f'<rect x="{x}" y="{y}" width="{w}" height="30" rx="10" fill="#e5e7eb"/>'
            f'<rect x="{x}" y="{y+22}" width="{w}" height="8" fill="#e5e7eb"/>'
            f'<circle cx="{x+16}" cy="{y+15}" r="6" fill="#ef4444"/><circle cx="{x+34}" cy="{y+15}" r="6" fill="#f59e0b"/>'
            f'<circle cx="{x+52}" cy="{y+15}" r="6" fill="#22c55e"/>' + text(x + w / 2, y + 20, title, 12, INK, 600, "middle"))


def browser(x, y, w, h, url, mac=False):
    top = mac_window(x, y, w, h, "") if mac else win_window(x, y, w, h, "")
    return (top + rect(x + 70, y + 6, w - 190, 19, "#fff", LINE, 9) + text(x + 82, y + 20, url, 11, INK)
            + puzzle(x + w - 108, y + 8))


def puzzle(x, y):
    return (f'<path d="M{x} {y+4} h5 a3 3 0 0 1 6 0 h5 v5 a3 3 0 0 1 0 6 v5 h-16 z" fill="none" stroke="{INK}" stroke-width="1.6"/>')


def folder_icon(x, y, zip_=False):
    body = (f'<path d="M{x} {y+6} h14 l4 5 h22 v26 h-40 z" fill="#facc15" stroke="#ca8a04"/>')
    if zip_:
        body += f'<rect x="{x+17}" y="{y+12}" width="6" height="22" fill="#fff" stroke="#ca8a04"/>' + "".join(
            f'<line x1="{x+17}" x2="{x+23}" y1="{y+15+i*4}" y2="{y+15+i*4}" stroke="#ca8a04"/>' for i in range(5))
    return body


def toggle(x, y, on=True):
    return (f'<rect x="{x}" y="{y}" width="34" height="18" rx="9" fill="{ACCENT if on else LINE}"/>'
            f'<circle cx="{x + (25 if on else 9)}" cy="{y+9}" r="7" fill="#fff"/>')


def caption(s):
    return text(W / 2, H - 14, s, 13, MUTED, 500, "middle")


# ---------- 1. Unzip ----------
def unzip_windows():
    b = win_window(30, 24, 580, 290, "Downloads")
    b += text(50, 76, "Name", 11, MUTED, 600) + f'<line x1="44" x2="596" y1="84" y2="84" stroke="{LINE}"/>'
    b += folder_icon(52, 94, True) + text(104, 120, "nova-extension.zip", 13, INK, 600)
    b += f'<rect x="44" y="92" width="250" height="40" rx="4" fill="{SOFT}" opacity=".7"/>' + folder_icon(52, 94, True) + text(104, 120, "nova-extension.zip", 13, INK, 600)
    menu = [("Open", 0), ("Extract All…", 1), ("Open with", 0), ("Share", 0), ("Copy as path", 0), ("Properties", 0)]
    mx, my = 250, 128
    b += rect(mx, my, 190, 24 * len(menu) + 10, "#fff", "#94a3b8", 6)
    for i, (m, hi) in enumerate(menu):
        yy = my + 8 + i * 24
        if hi:
            b += f'<rect x="{mx+4}" y="{yy}" width="182" height="22" rx="4" fill="{SOFT}"/>'
        b += text(mx + 16, yy + 16, m, 13, INK, 600 if hi else 400)
    b += ring(mx + 4, my + 32, 182, 22, 2) + cursor(mx + 160, my + 44)
    b += text(60, 300, "① Right-click the downloaded file  ② choose Extract All…  ③ click Extract", 12, INK, 600)
    return svg(b, "Windows: right-click nova-extension.zip and choose Extract All")


def unzip_mac():
    b = mac_window(30, 24, 580, 290, "Downloads")
    b += folder_icon(110, 110, True) + text(130, 172, "nova-extension.zip", 12, INK, 600, "middle")
    b += ring(96, 100, 70, 80, 1) + cursor(140, 140)
    b += f'<path d="M230 140 h120" stroke="{ACCENT}" stroke-width="3" marker-end="url(#a)"/>'
    b += ('<defs><marker id="a" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
          f'<path d="M0 0 L10 5 L0 10 z" fill="{ACCENT}"/></marker></defs>')
    b += text(290, 128, "double-click", 12, ACCENT, 600, "middle")
    b += folder_icon(420, 110) + text(440, 172, "nova-extension", 12, INK, 600, "middle")
    b += text(60, 300, "① Double-click the downloaded file. A nova-extension folder appears next to it.", 12, INK, 600)
    return svg(b, "Mac: double-click nova-extension.zip to unzip it")


# ---------- 2. Developer mode + Load unpacked ----------
def extensions_page(mac):
    b = browser(20, 20, 600, 300, "chrome://extensions", mac)
    b += f'<rect x="21" y="50" width="598" height="44" fill="{ACCENT}" opacity=".08"/>'
    b += text(40, 78, "Extensions", 18, INK, 600)
    b += text(452, 78, "Developer mode", 12, INK, 500) + toggle(552, 65, True) + ring(552, 65, 34, 18, 1)
    for i, label in enumerate(["Load unpacked", "Pack extension", "Update"]):
        x = 40 + i * 140
        hi = i == 0
        b += rect(x, 110, 124, 30, "#fff", ACCENT if hi else LINE, 6) + text(x + 62, 130, label, 12, ACCENT if hi else MUTED, 600, "middle")
    b += ring(40, 110, 124, 30, 2) + cursor(156, 132)
    b += rect(40, 160, 270, 120, "#fff", LINE, 10)
    b += f'<rect x="56" y="176" width="34" height="34" rx="8" fill="{ACCENT}"/>' + text(73, 199, "N", 15, "#fff", 700, "middle")
    b += text(102, 190, "Nova – Application Recorder", 12, INK, 600) + text(102, 207, "1.1.0", 11, MUTED)
    b += text(56, 236, "Records every job you apply to…", 11, MUTED)
    b += text(56, 266, "Details    Remove", 11, ACCENT, 600) + toggle(262, 254, True)
    b += text(330, 190, "③ Nova appears here when it's loaded.", 12, INK, 600)
    b += text(330, 210, "Keep its switch on.", 12, MUTED)
    return svg(b + caption("① Turn on Developer mode   ② click Load unpacked"),
               f"{'Mac' if mac else 'Windows'}: chrome://extensions with Developer mode on and the Load unpacked button")


def pick_folder_windows():
    b = win_window(30, 20, 580, 300, "Select the extension directory")
    b += rect(44, 60, 120, 220, "#f8fafc", LINE, 4)
    for i, s in enumerate(["Desktop", "Downloads", "Documents", "Pictures"]):
        b += text(58, 84 + i * 24, s, 12, INK, 600 if s == "Documents" else 400)
    b += f'<rect x="176" y="62" width="420" height="30" rx="4" fill="{SOFT}"/>' + folder_icon(184, 58) + text(234, 82, "nova-extension", 13, INK, 600)
    b += ring(176, 62, 420, 30, 1)
    b += folder_icon(184, 96) + text(234, 120, "Projects", 13, MUTED)
    b += text(176, 252, "Folder:", 12, MUTED) + rect(226, 238, 200, 22, "#fff", LINE, 3) + text(234, 253, "nova-extension", 12, INK)
    b += rect(440, 236, 72, 26, ACCENT, ACCENT, 4) + text(476, 254, "Select Folder", 10.5, "#fff", 600, "middle")
    b += rect(520, 236, 72, 26, "#fff", LINE, 4) + text(556, 254, "Cancel", 11, INK, 500, "middle")
    b += ring(440, 236, 72, 26, 2) + cursor(506, 254)
    return svg(b + caption("① Click the nova-extension folder (don't open it)   ② click Select Folder"),
               "Windows: choose the nova-extension folder and click Select Folder")


def pick_folder_mac():
    b = mac_window(30, 20, 580, 300, "")
    b += rect(44, 60, 120, 220, "#f8fafc", LINE, 6)
    b += text(56, 80, "Favourites", 10, MUTED, 600)
    for i, s in enumerate(["Desktop", "Downloads", "Documents", "Applications"]):
        b += text(58, 102 + i * 24, s, 12, INK, 600 if s == "Documents" else 400)
    b += f'<rect x="176" y="62" width="420" height="30" rx="6" fill="{ACCENT}"/>' + folder_icon(184, 58) + text(234, 82, "nova-extension", 13, "#fff", 600)
    b += ring(176, 62, 420, 30, 1)
    b += folder_icon(184, 96) + text(234, 120, "Projects", 13, MUTED)
    b += rect(444, 236, 70, 26, "#fff", LINE, 6) + text(479, 254, "Cancel", 12, INK, 500, "middle")
    b += rect(522, 236, 70, 26, ACCENT, ACCENT, 6) + text(557, 254, "Select", 12, "#fff", 600, "middle")
    b += ring(522, 236, 70, 26, 2) + cursor(584, 254)
    return svg(b + caption("① Click the nova-extension folder (don't open it)   ② click Select"),
               "Mac: choose the nova-extension folder and click Select")


# ---------- 3. Pin ----------
def pin(mac):
    b = browser(20, 20, 600, 300, "www.linkedin.com/jobs", mac)
    px = 20 + 600 - 108
    b += ring(px - 4, 26, 26, 22, 1)
    b += rect(330, 60, 270, 150, "#fff", "#94a3b8", 10) + text(346, 84, "Extensions", 13, INK, 600)
    b += f'<rect x="346" y="100" width="22" height="22" rx="5" fill="{ACCENT}"/>' + text(357, 116, "N", 12, "#fff", 700, "middle")
    b += text(378, 116, "Nova", 13, INK, 500)
    b += f'<path d="M560 104 l8 8 m-4 -4 l-9 9 m3 -12 l9 9 l-3 3 l-9 -9 z" stroke="{INK}" stroke-width="1.6" fill="none"/>'
    b += ring(552, 100, 24, 22, 2) + cursor(566, 112)
    b += text(346, 150, "Manage extensions", 12, MUTED)
    b += f'<rect x="{px-34}" y="28" width="20" height="20" rx="5" fill="{ACCENT}"/>' + text(px - 24, 42, "N", 11, "#fff", 700, "middle")
    b += text(60, 260, "③ The Nova icon now stays next to the address bar.", 12, INK, 600)
    return svg(b + caption("① Click the puzzle icon   ② click the pin next to Nova"),
               f"{'Mac' if mac else 'Windows'}: pin Nova from the puzzle-piece extensions menu")


# ---------- 4. Connect ----------
def connect():
    b = rect(40, 30, 250, 290, "#fff", "#94a3b8", 10)
    b += text(56, 58, "Profile → Chrome extension", 12, MUTED, 600)
    b += text(56, 88, "Your connection code", 13, INK, 600)
    b += rect(56, 100, 160, 28, "#f8fafc", LINE, 6) + text(64, 119, "aHR0cHM6Ly9ub3Zh…", 11, INK)
    b += rect(222, 100, 52, 28, "#fff", LINE, 6) + text(248, 119, "Copy", 12, INK, 600, "middle") + ring(222, 100, 52, 28, 2)
    b += rect(56, 150, 160, 30, ACCENT, ACCENT, 6) + text(136, 170, "Get a connection code", 11, "#fff", 600, "middle") + ring(56, 150, 160, 30, 1)
    b += text(56, 214, "Shown once. Click the button", 11, MUTED) + text(56, 230, "again any time for a new one.", 11, MUTED)
    b += f'<path d="M300 175 h40" stroke="{ACCENT}" stroke-width="3"/><path d="M340 168 l10 7 l-10 7 z" fill="{ACCENT}"/>'
    b += rect(360, 30, 250, 290, "#fff", "#94a3b8", 10)
    b += f'<rect x="376" y="46" width="20" height="20" rx="5" fill="{ACCENT}"/>' + text(386, 60, "N", 11, "#fff", 700, "middle") + text(404, 61, "Nova", 13, INK, 700)
    b += text(376, 96, "Connect to your tracker", 14, INK, 700)
    b += text(376, 116, "Paste your connection code here.", 11, MUTED)
    b += rect(376, 128, 218, 62, "#fff", ACCENT, 6) + text(386, 150, "aHR0cHM6Ly9ub3ZhLXh4eHgub25y…", 11, INK)
    b += ring(376, 128, 218, 62, 3)
    b += rect(376, 204, 218, 32, ACCENT, ACCENT, 6) + text(485, 225, "Connect", 13, "#fff", 600, "middle") + ring(376, 204, 218, 32, 4)
    b += text(376, 272, "Then it shows: Applied today 0 / 3", 11, MUTED)
    return svg(b + caption("① Get a connection code  ② Copy  ③ click the Nova icon and paste  ④ Connect"),
               "Get a connection code on the Profile page, then paste it into the Nova extension and click Connect")


# ---------- 5. Recorded notice ----------
def recorded():
    b = browser(20, 20, 600, 300, "boards.greenhouse.io/acme/jobs/123", False)
    b += text(50, 90, "Thank you for applying to Acme Air!", 18, INK, 700)
    b += text(50, 116, "We've received your application for Data Engineer.", 13, MUTED)
    b += f'<rect x="300" y="210" width="300" height="80" rx="10" fill="#fff" stroke="{LINE}"/>'
    b += f'<rect x="300" y="210" width="4" height="80" fill="{ACCENT}"/>'
    b += text(316, 236, "✓ Application recorded", 13, INK, 700)
    b += text(316, 256, "Data Engineer at Acme Air", 12, MUTED)
    b += text(316, 274, "Resume: Sam-Resume.pdf · Today: 3 of 5", 12, MUTED)
    b += ring(300, 210, 300, 80)
    return svg(b + caption("After you submit, this notice appears in the bottom-right corner. Click it to open the application."),
               "The Application recorded notice shown on a job site after submitting")


# ---------- 6. Reminder notification ----------
def reminder(mac):
    b = f'<rect x="0" y="0" width="{W}" height="{H}" rx="14" fill="{"#c7d2fe" if mac else "#1e3a8a"}" opacity="{".35" if mac else "1"}"/>'
    if mac:
        b += f'<rect x="0" y="0" width="{W}" height="24" fill="#f8fafc" opacity=".9"/>' + text(W - 20, 16, "Tue 18:00", 11, INK, 600, "end")
        x, y = 300, 40
    else:
        b += f'<rect x="0" y="{H-40}" width="{W}" height="40" fill="#0f172a" opacity=".85"/>' + text(W - 20, H - 15, "18:00", 12, "#fff", 600, "end")
        x, y = 300, 120
    b += rect(x, y, 310, 150, "#fff", LINE, 12)
    b += f'<rect x="{x+14}" y="{y+14}" width="22" height="22" rx="5" fill="{ACCENT}"/>' + text(x + 25, y + 30, "N", 11, "#fff", 700, "middle")
    b += text(x + 44, y + 30, "Google Chrome · Nova", 11, MUTED)
    b += text(x + 14, y + 58, "2 things left on your to-do list", 13, INK, 700)
    b += text(x + 14, y + 80, "• Call Northwind recruiter", 12, INK) + text(x + 14, y + 98, "• Tailor resume for analyst roles", 12, INK)
    b += text(x + 14, y + 124, "Applied today: 3 of 5", 11, MUTED)
    b += ring(x, y, 310, 150)
    b += text(40, 80 if mac else 70, "End-of-day reminder", 16, "#0f172a" if mac else "#fff", 700)
    lines = ["Shows at the time set on your", "Profile page (default 18:00) when", "your to-do list has open items.", "Click it to open your dashboard."]
    for i, s in enumerate(lines):
        b += text(40, (106 if mac else 96) + i * 20, s, 12, "#334155" if mac else "#e2e8f0")
    return svg(b, f"{'Mac' if mac else 'Windows'}: the Nova end-of-day to-do reminder notification")


# ---------- 7. Desktop app ----------
def nova_icon(x, y, size=22):
    return (f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="{size*.22}" fill="{ACCENT}"/>'
            f'<rect x="{x+size*.22}" y="{y+size*.36}" width="{size*.56}" height="{size*.4}" rx="{size*.06}" fill="#fff"/>'
            f'<rect x="{x+size*.38}" y="{y+size*.24}" width="{size*.24}" height="{size*.14}" rx="{size*.04}" fill="none" stroke="#fff" stroke-width="{max(1, size*.06)}"/>')


def install_app(mac):
    b = browser(20, 20, 600, 300, "nova-xxxx.onrender.com/dashboard", mac)
    # install icon at the right end of the address bar
    ix = 20 + 70 + (600 - 190) - 22
    b += (f'<rect x="{ix-2}" y="28" width="18" height="15" rx="3" fill="none" stroke="{INK}" stroke-width="1.4"/>'
          f'<path d="M{ix+7} 31 v7 m-3 -3 l3 3 l3 -3" stroke="{INK}" stroke-width="1.4" fill="none"/>')
    b += ring(ix - 4, 25, 22, 21, 1) + cursor(ix + 10, 36)
    b += text(50, 90, "Hi Sam 👋", 16, INK, 700) + rect(50, 104, 160, 60, "#fff", LINE, 8) + rect(220, 104, 160, 60, "#fff", LINE, 8)
    dx, dy = 300, 60
    b += rect(dx, dy, 300, 150, "#fff", "#94a3b8", 10)
    b += text(dx + 18, dy + 30, "Install app?", 15, INK, 700)
    b += nova_icon(dx + 18, dy + 46, 30) + text(dx + 58, dy + 60, "Nova", 13, INK, 600) + text(dx + 58, dy + 76, "nova-xxxx.onrender.com", 11, MUTED)
    b += rect(dx + 120, dy + 106, 80, 30, "#fff", LINE, 15) + text(dx + 160, dy + 126, "Cancel", 12, ACCENT, 600, "middle")
    b += rect(dx + 206, dy + 106, 80, 30, ACCENT, ACCENT, 15) + text(dx + 246, dy + 126, "Install", 12, "#fff", 600, "middle")
    b += ring(dx + 206, dy + 106, 80, 30, 2)
    return svg(b + caption("① Click the install icon in the address bar (or Install app in Nova)   ② click Install"),
               f"{'Mac' if mac else 'Windows'}: install Nova from Chrome's address bar")


def app_window(mac):
    b = (mac_window(30, 18, 580, 250, "Nova") if mac else win_window(30, 18, 580, 250, ""))
    if not mac:
        b += nova_icon(40, 22, 20) + text(66, 37, "Nova", 12, INK, 600)
    b += f'<rect x="31" y="48" width="578" height="34" fill="#0b1f3a"/>' + nova_icon(44, 54, 22) + text(74, 70, "Nova", 13, "#fff", 700)
    b += text(130, 70, "Dashboard    Applications    Profile    Guide", 12, "#cbd5e1")
    b += text(50, 110, "Hi Sam 👋", 16, INK, 700)
    for i in range(4):
        b += rect(50 + i * 138, 124, 126, 56, "#fff", LINE, 8)
    b += text(50, 210, "No address bar, no tabs: Nova runs in its own window.", 12, MUTED)
    if mac:
        b += f'<rect x="150" y="290" width="340" height="50" rx="14" fill="#e2e8f0" stroke="#cbd5e1"/>'
        for i, c in enumerate(["#f97316", "#22c55e", "#a855f7"]):
            b += f'<rect x="{170 + i * 52}" y="298" width="36" height="36" rx="9" fill="{c}" opacity=".75"/>'
        b += nova_icon(326, 298, 36) + ring(326, 298, 36, 36, 1)
        b += text(394, 322, "← in your Dock", 12, INK, 600)
    else:
        b += f'<rect x="0" y="300" width="{W}" height="44" fill="#e2e8f0"/>'
        for i, c in enumerate(["#0ea5e9", "#f59e0b", "#22c55e"]):
            b += f'<rect x="{230 + i * 44}" y="308" width="28" height="28" rx="6" fill="{c}" opacity=".75"/>'
        b += nova_icon(362, 307, 30) + ring(362, 307, 30, 30, 1)
        b += text(404, 326, "← on your taskbar and Start menu", 12, INK, 600)
    return svg(b, f"{'Mac' if mac else 'Windows'}: Nova running as a desktop app with its icon in the {'Dock' if mac else 'taskbar'}")


FILES = {
    "unzip-windows.svg": unzip_windows(), "unzip-mac.svg": unzip_mac(),
    "extensions-windows.svg": extensions_page(False), "extensions-mac.svg": extensions_page(True),
    "select-folder-windows.svg": pick_folder_windows(), "select-folder-mac.svg": pick_folder_mac(),
    "pin-windows.svg": pin(False), "pin-mac.svg": pin(True),
    "connect.svg": connect(), "recorded.svg": recorded(),
    "reminder-windows.svg": reminder(False), "reminder-mac.svg": reminder(True),
    "install-windows.svg": install_app(False), "install-mac.svg": install_app(True),
    "app-windows.svg": app_window(False), "app-mac.svg": app_window(True),
}
for name, content in FILES.items():
    (OUT / name).write_text(content, encoding="utf-8")
print("wrote", len(FILES))
