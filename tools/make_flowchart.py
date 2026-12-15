"""Generate docs/game_flow.svg from a hand-laid-out node/edge spec.

Run:  python tools/make_flowchart.py
The SVG imports directly into Figma (File > Place image) or Google Drawings.
"""
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "game_flow.svg"

W, H = 1500, 2060
FONT = "Segoe UI, Arial, sans-serif"

INK = "#18181b"
MUTED = "#71717a"
LINE = "#3f3f46"
FILL = "#ffffff"
SHADE = "#f8f8f8"
NOTE_FILL = "#fffbeb"
NOTE_LINE = "#b45309"

# ---------------------------------------------------------------- primitives

nodes = []
edges = []


def node(nid, kind, cx, cy, w, h, title, sub="", file="", shade=None, extra=()):
    nodes.append(dict(id=nid, kind=kind, cx=cx, cy=cy, w=w, h=h,
                      title=title, sub=sub, file=file, shade=shade, extra=list(extra)))


def edge(points, label="", at=None, dashed=False, anchor="middle"):
    edges.append(dict(points=points, label=label, at=at,
                      dashed=dashed, anchor=anchor))


def _wrap(text, size):
    """Rough width estimate for Segoe UI / Arial."""
    return len(text) * size * 0.54


def _label(x, y, text, size, color, weight="normal", anchor="middle"):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}" '
            f'dominant-baseline="middle">{escape(text)}</text>')


def render_node(n):
    cx, cy, w, h = n["cx"], n["cy"], n["w"], n["h"]
    kind = n["kind"]
    fill = n["shade"] or (NOTE_FILL if kind == "note" else FILL)
    stroke = NOTE_LINE if kind == "note" else INK
    dash = ' stroke-dasharray="6 4"' if kind == "note" else ""
    out = [f'<g id="{n["id"]}">']

    if kind == "decision":
        pts = f"{cx},{cy - h / 2} {cx + w / 2},{cy} {cx},{cy + h / 2} {cx - w / 2},{cy}"
        out.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" '
                   f'stroke-width="1.4"{dash}/>')
    elif kind == "start":
        out.append(f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" '
                   f'rx="{h / 2}" fill="{fill}" stroke="{stroke}" stroke-width="1.4"{dash}/>')
    elif kind == "end":
        out.append(f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" '
                   f'rx="14" fill="{SHADE}" stroke="{stroke}" stroke-width="1.6"{dash}/>')
    else:
        out.append(f'<rect x="{cx - w / 2}" y="{cy - h / 2}" width="{w}" height="{h}" '
                   f'rx="5" fill="{fill}" stroke="{stroke}" stroke-width="1.4"{dash}/>')

    lines = []
    if n["title"]:
        lines.append((n["title"], 14, INK, "600", 0))
    if n["sub"]:
        lines.append((n["sub"], 11.5, "#3f3f46", "normal", 0))
    for text in n["extra"]:
        lines.append((text, 10, MUTED, "normal", 0))
    if n["file"]:
        lines.append((n["file"], 10, MUTED, "normal", 0))

    gap = 16
    top = cy - (len(lines) - 1) * gap / 2
    for i, (text, size, color, weight, _) in enumerate(lines):
        out.append(_label(cx, top + i * gap, text, size, color, weight))
    out.append("</g>")
    return "\n".join(out)


def render_edge(e):
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in e["points"])
    dash = ' stroke-dasharray="6 4"' if e["dashed"] else ""
    marker = "arrow-dash" if e["dashed"] else "arrow"
    out = [f'<polyline points="{pts}" fill="none" stroke="{LINE}" stroke-width="1.35" '
           f'marker-end="url(#{marker})"{dash} stroke-linejoin="round"/>']
    if e["label"]:
        x, y = e["at"]
        width = _wrap(e["label"], 11.5) + 8
        out.append(f'<rect x="{x - width / 2 if e["anchor"] == "middle" else x - 4:.1f}" '
                   f'y="{y - 9:.1f}" width="{width:.1f}" height="18" rx="3" fill="#ffffff" '
                   f'fill-opacity="0.92"/>')
        out.append(_label(x, y, e["label"], 11.5, "#52525b", anchor=e["anchor"]))
    return "\n".join(out)


# ------------------------------------------------------------------- diagram

# startup / profiles
node("start", "start", 750, 52, 220, 40, "Start: Launch Game")
node("load_profiles", "process", 750, 128, 340, 58,
     "Loading Screen: Sync Database", "seed official levels + read save data", "game/scene.py")
node("db_note", "note", 300, 128, 260, 60,
     "SQLite save file", "players · levels · runs · deaths", "db/database.py")
node("profiles", "process", 750, 240, 320, 54,
     "Profile Selection Screen", "Who's playing?", "ui/profiles.py")
node("d_profile", "decision", 750, 352, 250, 110, "Profile Action?")
node("manage_profiles", "process", 300, 352, 260, 66,
     "Manage Profiles", "New Player / Rename / Delete", "ui/profiles.py")
node("close_game", "end", 1200, 240, 180, 46, "Close Game")

# main menu / mode select
node("main_menu", "process", 750, 476, 280, 54,
     "Main Menu", "player name + menu buttons", "ui/menu.py")
node("menu_note", "note", 1250, 476, 260, 118,
     "Other main-menu screens",
     "Settings — music / SFX volume",
     "Switch Player — back to Profiles",
     extra=["Quit — close the game"])
node("d_mode", "decision", 750, 620, 270, 110, "Select Mode?")
node("story", "process", 420, 748, 230, 52,
     "Story Mode Menu", "official levels, locked until cleared", "ui/level_select.py")
node("custom", "process", 1060, 748, 250, 52,
     "Custom Levels Menu", "your saved / imported levels", "ui/level_select.py")

# per-mode actions
node("d_story", "decision", 420, 876, 230, 110, "Level Action?")
node("d_custom", "decision", 1060, 876, 250, 110, "Level Action?")
node("stats", "process", 170, 876, 200, 58,
     "Level Stats", "deaths · best time", "ui/level_stats.py")
node("manage_level", "process", 1330, 876, 250, 66,
     "Manage Level", "Stats / Edit / New / Delete", "ui/editor.py")

# gameplay
node("load_stage", "process", 750, 1044, 340, 60,
     "Load Stage & Reset HUD", "deaths = 0 · timer = 0", "LoadingScene -> PlayScene")
node("loop", "process", 750, 1148, 340, 60,
     "Active Gameplay Loop", "input · physics · traps · timer", "game/play.py")
node("d_pause", "decision", 750, 1268, 250, 110, "Pressed Pause?")
node("pause_menu", "process", 1100, 1268, 230, 66,
     "Pause Menu", "Resume / Quit to Levels", "ui/pause.py")
node("back_select", "process", 1100, 1352, 230, 54,
     "Back to Level Select", "Story / Custom menu", "")
node("d_trap", "decision", 750, 1438, 290, 120, "Hit Spike / Saw /", "Devil / Pit?")
node("respawn", "process", 300, 1438, 250, 64,
     "Add 1 Death & Respawn", "record death in DB", "game/play.py")
node("d_door", "decision", 750, 1608, 250, 110, "Reached Exit Door?")
node("cleared", "process", 750, 1738, 340, 62,
     "Stage Cleared", "save run: time · deaths · completed", "db.finish_run")
node("d_next", "decision", 750, 1862, 240, 112, "Continue?")
node("end", "end", 750, 1988, 280, 52,
     "Return to Mode Menu", "Story / Custom level select")

# ----- edges
edge([(750, 72), (750, 99)])
edge([(750, 157), (750, 213)], label="profiles loaded", at=(855, 185), anchor="start")
edge([(430, 128), (580, 128)])
edge([(750, 267), (750, 297)])
edge([(625, 352), (430, 352)], label="Manage", at=(527, 339))
edge([(300, 319), (300, 240), (590, 240)], label="back", at=(440, 227), dashed=True)
edge([(875, 352), (1110, 352), (1110, 263)], label="Quit", at=(1000, 339))
edge([(750, 407), (750, 449)], label="Play", at=(795, 428), anchor="start")
edge([(890, 476), (1120, 476)], label="more", at=(1005, 464), dashed=True)
edge([(750, 503), (750, 565)])
edge([(615, 620), (420, 620), (420, 722)], label="Story", at=(520, 607))
edge([(885, 620), (1060, 620), (1060, 722)], label="Custom", at=(975, 607))
edge([(420, 774), (420, 821)])
edge([(1060, 774), (1060, 821)])
edge([(305, 876), (270, 876)], label="Stats", at=(288, 863))
edge([(170, 847), (170, 748), (305, 748)], label="Back", at=(235, 735), dashed=True)
edge([(1185, 876), (1205, 876)])
edge([(1330, 843), (1330, 760), (1185, 760)], label="Save / Back", at=(1285, 747), dashed=True)
edge([(420, 931), (420, 1044), (580, 1044)], label="Play", at=(430, 1030), anchor="start")
edge([(1060, 931), (1060, 1044), (920, 1044)], label="Play", at=(1050, 1030), anchor="end")
edge([(750, 1074), (750, 1118)], label="stage data", at=(855, 1096), anchor="start")
edge([(750, 1178), (750, 1213)])
edge([(875, 1268), (985, 1268)], label="Yes · ESC", at=(930, 1255))
edge([(1100, 1235), (1100, 1160), (920, 1160)], label="Resume", at=(1015, 1147))
edge([(1100, 1301), (1100, 1325)], label="Quit to Levels", at=(1210, 1313), dashed=True, anchor="start")
edge([(750, 1323), (750, 1378)], label="No", at=(770, 1350), anchor="start")
edge([(605, 1438), (425, 1438)], label="Yes", at=(515, 1425))
edge([(300, 1406), (300, 1148), (580, 1148)], label="Respawn", at=(455, 1135))
edge([(750, 1498), (750, 1553)], label="No", at=(770, 1525), anchor="start")
edge([(625, 1608), (520, 1608), (520, 1158), (580, 1158)], label="No", at=(560, 1595))
edge([(750, 1663), (750, 1707)], label="Yes", at=(770, 1685), anchor="start")
edge([(750, 1769), (750, 1806)])
edge([(870, 1862), (1460, 1862), (1460, 1025), (920, 1025)],
     label="Next Level", at=(1180, 1849))
edge([(630, 1862), (560, 1862), (560, 1080), (700, 1080), (700, 1074)],
     label="Retry", at=(595, 1849))
edge([(750, 1918), (750, 1962)], label="Levels", at=(790, 1940), anchor="start")

# ------------------------------------------------------------------- output

defs = f'''<defs>
  <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 0 L 10 5 L 0 10 z" fill="{LINE}"/>
  </marker>
  <marker id="arrow-dash" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
    <path d="M 0 0 L 10 5 L 0 10 z" fill="{LINE}"/>
  </marker>
</defs>'''

legend = f'''<g id="legend">
  <rect x="1120" y="26" width="345" height="116" rx="6" fill="#ffffff" stroke="#d4d4d8"/>
  <rect x="1140" y="48" width="18" height="12" rx="2" fill="#fff" stroke="{INK}" stroke-width="1.3"/>
  {_label(1170, 54, "Screen / process  (source file below name)", 11, "#3f3f46", "normal", "start")}
  <polygon points="1149,78 1162,84 1149,90 1136,84" fill="#fff" stroke="{INK}" stroke-width="1.3"/>
  {_label(1170, 84, "Decision", 11, "#3f3f46", "normal", "start")}
  <rect x="1140" y="104" width="18" height="12" rx="2" fill="{NOTE_FILL}" stroke="{NOTE_LINE}" stroke-dasharray="4 3" stroke-width="1.2"/>
  {_label(1170, 110, "Save data / side screen / memo", 11, "#3f3f46", "normal", "start")}
</g>'''

header = f'''<g id="title">
  {_label(40, 48, "DEVIL'S DOOR — GAME FLOW", 25, INK, "700", "start")}
  {_label(40, 78, "Derived from source: main.py · ui/ · game/ · db/", 12.5, MUTED, "normal", "start")}
</g>'''

footer = _label(40, 2038, "Generated by tools/make_flowchart.py  ·  SVG imports into Figma, Google Drawings or Illustrator",
                11, "#a1a1aa", "normal", "start")

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
{defs}
<rect width="{W}" height="{H}" fill="#ffffff"/>
{header}
{legend}
{chr(10).join(render_edge(e) for e in edges)}
{chr(10).join(render_node(n) for n in nodes)}
{footer}
</svg>
'''

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(svg, encoding="utf-8")
print(f"wrote {OUT} ({len(svg):,} bytes)")
