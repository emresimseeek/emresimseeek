"""Draw the profile pictures from data.json: the room and one card per project, each in dark and light."""

import json
import math
import re
import sys
from html import escape
from pathlib import Path

CELL = 4  # one drawn pixel of the room is 4 x 4 units
ROOM_W, ROOM_H = 220, 104  # in cells
FLOOR = 84
TOP = 5  # rows of bare wall that are cut off

# 5x7 font for ASCII 32-126: five columns per character, lowest bit on top.
FONT = bytes.fromhex(
    "0000000000" "00005f0000" "0007000700" "147f147f14" "242a7f2a12" "2313086462" "3649562050" "0008070300"
    "001c224100" "0041221c00" "2a1c7f1c2a" "08083e0808" "0080703000" "0808080808" "0000606000" "2010080402"
    "3e5149453e" "00427f4000" "7249494946" "2141494d33" "1814127f10" "2745454539" "3c4a494931" "4121110907"
    "3649494936" "464949291e" "0000140000" "0040340000" "0008142241" "1414141414" "0041221408" "0201590906"
    "3e415d594e" "7c1211127c" "7f49494936" "3e41414122" "7f4141413e" "7f49494941" "7f09090901" "3e41415173"
    "7f0808087f" "00417f4100" "2040413f01" "7f08142241" "7f40404040" "7f021c027f" "7f0408107f" "3e4141413e"
    "7f09090906" "3e4151215e" "7f09192946" "2649494932" "03017f0103" "3f4040403f" "1f2040201f" "3f4038403f"
    "6314081463" "0304780403" "6159494d43" "007f414141" "0204081020" "004141417f" "0402010204" "4040404040"
    "0003070800" "2054547840" "7f28444438" "3844444428" "384444287f" "3854545418" "00087e0902" "18a4a49c78"
    "7f08040478" "00447d4000" "2040403d00" "7f10284400" "00417f4000" "7c04780478" "7c08040478" "3844444438"
    "fc18242418" "18242418fc" "7c08040408" "4854545424" "04043f4424" "3c4040207c" "1c2040201c" "3c4030403c"
    "4428102844" "4c9090907c" "4464544c44" "0008364100" "0000770000" "0041360800" "0201020402")

# Every color is a token of GitHub's own design system (@primer/primitives 11.10.1), named behind its value.
# The colors of the languages come from the GitHub API.
DARK = {
    "mode": "dark",
    "wall": "#151b23",  # bgColor-muted
    "stripe": "#0d1117",  # bgColor-default
    "skirt": "#3d444d",  # borderColor-default
    "floor": "#342a1d",  # display-brown-scale-1
    "plank": "#483a28",  # display-brown-scale-2
    "frame": "#5d4a32",  # display-brown-scale-3
    "wood": "#94774c",  # display-brown-scale-5
    "wood2": "#755e3e",  # display-brown-scale-4
    "metal": "#474e57",  # display-gray-scale-3
    "metal2": "#393d41",  # display-gray-scale-2
    "metal3": "#576270",  # display-gray-scale-4
    "screen": "#0d1117",  # bgColor-default
    "text": "#f0f6fc",  # fgColor-default
    "repo": "#3fb950",  # fgColor-success
    "rug": "#214529",  # display-green-scale-2
    "rug2": "#285830",  # display-green-scale-3
    "chair": "#576270",  # display-gray-scale-4
    "pot": "#984b10",  # display-orange-scale-4
    "pot2": "#7b3c0e",  # display-orange-scale-3
    "leaf": "#388f3f",  # display-green-scale-5
    "leaf2": "#2f6f37",  # display-green-scale-4
    "mug": "#f0f6fc",  # fgColor-default
    "on": "#75d36f",  # display-green-scale-8
    "packet": "#61adff",  # display-blue-scale-7
    "lead": "#edb431",  # display-yellow-scale-8
    "crab": "#f7794b",  # display-coral-scale-6
    "crab2": "#e1430e",  # display-coral-scale-5
    "black": "#010409",  # bgColor-inset
    "card": "#151b23",  # bgColor-muted
    "line": "#3d444d",  # borderColor-default
    "head": "#f0f6fc",  # fgColor-default
    "body": "#9198a1",  # fgColor-muted
    "levels": ["#033a16", "#196c2e", "#2ea043", "#56d364"],  # contribution-default-bgColor-1 to 4
}
LIGHT = {
    "mode": "light",
    "wall": "#f6f8fa",  # bgColor-muted
    "stripe": "#e8ecf2",  # display-gray-scale-0
    "skirt": "#d1d9e0",  # borderColor-default
    "floor": "#cbbda4",  # display-brown-scale-2
    "plank": "#b8a484",  # display-brown-scale-3
    "frame": "#755f43",  # display-brown-scale-6
    "wood": "#856d4c",  # display-brown-scale-5
    "wood2": "#64513a",  # display-brown-scale-7
    "metal": "#647182",  # display-gray-scale-5
    "metal2": "#4e535a",  # display-gray-scale-7
    "metal3": "#808fa3",  # display-gray-scale-4
    "screen": "#ffffff",  # bgColor-default
    "text": "#1f2328",  # fgColor-default
    "repo": "#1a7f37",  # fgColor-success
    "rug": "#2c8141",  # display-green-scale-5
    "rug2": "#30a147",  # display-green-scale-4
    "chair": "#5c6570",  # display-gray-scale-6
    "pot": "#b8500f",  # display-orange-scale-5
    "pot2": "#a24610",  # display-orange-scale-6
    "leaf": "#30a147",  # display-green-scale-4
    "leaf2": "#2b6e3f",  # display-green-scale-6
    "mug": "#ffffff",  # bgColor-default
    "on": "#54d961",  # display-green-scale-2
    "packet": "#75c8ff",  # display-blue-scale-2
    "lead": "#ffd642",  # display-yellow-scale-1
    "crab": "#f25f3a",  # display-coral-scale-4
    "crab2": "#d43511",  # display-coral-scale-5
    "black": "#1f2328",  # fgColor-default
    "card": "#ffffff",  # bgColor-default
    "line": "#d1d9e0",  # borderColor-default
    "head": "#1f2328",  # fgColor-default
    "body": "#59636e",  # fgColor-muted
    "levels": ["#aceebb", "#4ac26b", "#2da44e", "#116329"],  # contribution-default-bgColor-1 to 4
}

# The sky depends on the sun and the weather over Istanbul, not on the theme. Tokens as above, "d" from dark and "l" from light.
SKY = {
    "day": {"sky": "#ade1ff", "sky2": "#d1f0ff", "city": "#75c8ff", "lit": "#d1f0ff", "cloud": "#ffffff"},  # l: blue 1, 0, 2, 0
    "dusk": {"sky": "#0046a8", "sky2": "#f68c41", "city": "#1b183f", "lit": "#edb431", "cloud": "#fbaf74"},  # d: blue 3; l: orange 3; d: indigo 0, yellow 8; l: orange 2
    "night": {"sky": "#001a47", "sky2": "#002766", "city": "#010409", "lit": "#edb431", "cloud": "#474e57"},  # d: blue 0, 1, bgColor-inset, yellow 8, gray 3
}
GREY = {
    "day": {"sky": "#b4c0cf", "sky2": "#d2dae4", "city": "#808fa3", "lit": "#d2dae4", "cloud": "#e8ecf2"},  # l: gray 2, 1, 4, 1, 0
    "dusk": {"sky": "#474e57", "sky2": "#6d4340", "city": "#1c1c1c", "lit": "#edb431", "cloud": "#6e7f96"},  # d: gray 3, auburn 3, gray 0, yellow 8, gray 5
    "night": {"sky": "#1c1c1c", "sky2": "#2a2b2d", "city": "#010409", "lit": "#edb431", "cloud": "#393d41"},  # d: gray 0, 1, bgColor-inset, yellow 8, gray 2
}
SUN, MOON, WHITE, RAIN = "#ffd642", "#f0ca6a", "#ffffff", {"day": "#0576ff", "dusk": "#85c2ff", "night": "#61adff"}

SANS = "-apple-system,BlinkMacSystemFont,Segoe UI,Noto Sans,Helvetica,Arial,sans-serif"

# The cards, in this order. The list is kept by hand; README.md links the same projects.
PROJECTS = [
    ("quorix", "Quorix", "Search, vector and analytics server with an OpenSearch-compatible REST API, no JVM", "search"),
    ("pg2osync", "pg2osync", "Real-time PostgreSQL and MySQL replication into OpenSearch, Elasticsearch and Meilisearch", "sync"),
    ("flash-launcher", "Flash", "Local-first keyboard launcher for macOS, Windows and Arch Linux", "bolt"),
    ("mcpgw", "mcpgw", "One gateway for all your MCP servers, with every call visible", "gate"),
    ("kura", "Kura", "Self-hosted issue tracker and wiki in one small binary, where people and agents work together", "board"),
    ("vscode-mcp", "vscode-mcp", "Secure local MCP access to VS Code IDE capabilities for coding agents", "code"),
]

ICONS = {  # 11 x 11
    "search": "...####....|..#....#...|.#......#..|.#......#..|.#......#..|.#......#..|..#....#...|...#####...|.......###.|........###|.........#.",
    "board": "###########|#.........#|#.##.##.#.#|#.##.##.#.#|#.##.##...#|#.##......#|#.##......#|#.........#|###########|....###....|..#######..",
    "sync": "....#......|...##......|..#########|...##.....#|....#.....#|#.....#....|#.....##...|#########..|......##...|......#....|...........",
    "bolt": "......###..|.....###...|....###....|...###.....|..########.|.....###...|....###....|...###.....|..###......|..#........|...........",
    "gate": "#.........#|##.......##|.##.....##.|..##...##..|...#####...|...#####...|...#####...|..##...##..|.##.....##.|##.......##|#.........#",
    "code": "###########|#.........#|###########|#.........#|#..#...#..#|#.#.....#.#|##.......##|#.#.....#.#|#..#...#..#|#.........#|###########",
}


def runs(x, y, text, size):
    """Path data of a text in the pixel font; neighbouring pixels of a row become one rectangle."""
    parts = []
    for index, char in enumerate(text):
        code = ord(char) if 32 <= ord(char) < 127 else ord("?")
        columns = FONT[(code - 32) * 5:(code - 32) * 5 + 5]
        for row in range(8):
            column = 0
            while column < 5:
                start = column
                while column < 5 and columns[column] >> row & 1:
                    column += 1
                if column > start:
                    left, width = x + (index * 6 + start) * size, (column - start) * size
                    # Slightly higher than its row, or a scaled picture shows hairlines between the rows.
                    parts.append(f"M{left:g} {y + row * size:g}h{width:g}v{size * 1.1:g}h{-width:g}z")
                column += 1
    return "".join(parts)


def text(x, y, value, size, color, extra=""):
    return f'<path d="{runs(x, y, value, size)}" fill="{color}" shape-rendering="geometricPrecision"{extra}/>'


def box(x, y, w, h, color, extra=""):
    """A rectangle in cells."""
    return f'<rect x="{x * CELL:g}" y="{y * CELL:g}" width="{w * CELL:g}" height="{h * CELL:g}" fill="{color}"{extra}/>'


def sprite(x, y, rows, colors):
    out = []
    for dy, row in enumerate(rows.split("|")):
        dx = 0
        while dx < len(row):
            start = dx
            while dx < len(row) and row[dx] == row[start]:
                dx += 1
            if row[start] in colors:
                out.append(box(x + start, y + dy, dx - start, 1, colors[row[start]]))
    return "".join(out)


def falling(x, y, w, h, count, width, height, color, seconds):
    """Rain or snow. The same drops are drawn twice, one window height apart, so the loop has no visible seam."""
    drops = "".join(box(x + index * w // count, y + int(index * 0.618 % 1 * h) - lift, width, height, color) for index in range(count) for lift in (0, h))
    return f'<g class="fall" style="--drop:{h * CELL}px;animation-duration:{seconds}s;animation-timing-function:steps({h})">{drops}</g>'


def window(p, now):
    x, y, w, h = 10, 14, 46, 36
    phase, weather = now["phase"], now["weather"]
    sky = (SKY if weather in ("clear", "cloudy") else GREY)[phase]
    out = [box(x - 2, y - 2, w + 4, h + 4, p["frame"]),
           f'<svg x="{x * CELL}" y="{y * CELL}" width="{w * CELL}" height="{h * CELL}" viewBox="{x * CELL} {y * CELL} {w * CELL} {h * CELL}">',
           box(x, y, w, h, sky["sky"]), box(x, y + 18, w, 18, sky["sky2"])]
    if weather in ("clear", "cloudy"):
        if phase == "night":
            for i, (sx, sy) in enumerate([(4, 4), (11, 9), (18, 3), (26, 12), (42, 17), (7, 16), (20, 17), (31, 4)]):
                out.append(box(x + sx, y + sy, 1, 1, WHITE, f' class="star" style="animation-delay:-{i * 0.7:.1f}s"'))
            out.append(sprite(x + 34, y + 5, ".###.|##...|##...|##...|.###.", {"#": MOON}))
        else:
            down = 15 if phase == "dusk" else 4
            out.append(sprite(x + 26 if phase == "dusk" else x + 34, y + down, "..###..|.#####.|#######|#######|#######|.#####.|..###..", {"#": SUN}))
    clouds = {"clear": [], "cloudy": [(3, 7), (25, 11)]}.get(weather, [(-4, 3), (9, 8), (21, 3), (33, 8)])
    if clouds:
        out.append('<g class="cloud">' + "".join(
            box(x + cx, y + cy, 14, 3, sky["cloud"]) + box(x + cx + 3, y + cy - 2, 7, 2, sky["cloud"]) for cx, cy in clouds) + "</g>")
    # Skyline with a dome, two minarets and a tower.
    for bx, bw, bh in [(0, 6, 8), (6, 3, 11), (23, 5, 9), (28, 4, 13), (39, 7, 10)]:
        out.append(box(x + bx, y + h - bh, bw, bh, sky["city"]))
    out.append(sprite(x + 10, y + h - 13,
                      "#.........#|#.........#|#....#....#|#...###...#|#..#####..#|#.#######.#|###########|###########|###########|###########|###########|###########|###########",
                      {"#": sky["city"]}))
    out.append(sprite(x + 33, y + h - 17, "..#..|..#..|.###.|#####|.###.|.###.|#####|.###.|.###.|.###.|.###.|.###.|.###.|.###.|.###.|.###.|.###.",
                      {"#": sky["city"]}))
    for lx, ly in [(1, 5), (4, 3), (7, 8), (8, 4), (24, 6), (26, 3), (29, 10), (30, 5), (40, 7), (43, 4), (35, 12)]:
        out.append(box(x + lx, y + h - ly, 1, 1, sky["lit"]))
    if weather in ("rain", "storm"):
        out.append(falling(x, y, w, h, 26, 0.5, 3, RAIN[phase], 0.9))
    if weather == "snow":
        out.append(falling(x, y, w, h, 30, 1, 1, WHITE, 6))
    if weather == "fog":
        out += [box(x, y + line, w, 3, sky["cloud"], ' opacity=".6"') for line in (14, 20, 26, 32)]
    if weather == "storm":
        out.append(sprite(x + 29, y + 11, "..##|.##.|####|..#.|.#..|#...", {"#": SUN}).join(('<g class="flash">', "</g>")))
    out.append("</svg>")
    out += [box(x + 22, y, 1, h, p["frame"]), box(x, y + 17, w, 1, p["frame"]), box(x - 4, y + h + 2, w + 8, 2, p["wood"])]
    # A mug with steam stands on the sill.
    out.append(sprite(x + 2, y + h - 3, "#####.|#####+|#####+|#####.|#####.", {"#": p["mug"], "+": p["mug"]}))
    out.append(f'<g class="steam">{sprite(x + 3, y + h - 8, ".#..|#...|.#..|..#.", {"#": WHITE})}</g>')
    return "".join(out)


def monitor(p, commits):
    x, y, w, h = 70, 22, 78, 38
    left, top, row = x * CELL + 9, y * CELL + 8, 15
    size, chars = 1.5, 32
    lines = []
    for index, commit in enumerate(commits):
        name = commit["repo"].removesuffix("-launcher")
        # The type and scope of a conventional commit would take half of the line.
        message = re.sub(r"^\w+(\([^)]*\))?!?: ", "", commit["text"]).replace("…", "..")
        message = re.sub(r" \(#\d*(\)|\.\.)$", "", message)
        room = chars - len(name) - 1
        if len(message) > room:
            message = message[:room - 2].rstrip(" .") + ".."
        line = top + index * row
        lines.append(text(left, line, name, size, p["repo"]) + text(left + (len(name) + 1) * 6 * size, line, message, size, p["text"]))
    length = len(commits) * row
    return "".join([
        box(x - 2, y - 2, w + 4, h + 4, p["metal"]), box(x, y, w, h, p["screen"]),
        f'<svg x="{x * CELL}" y="{y * CELL + 4}" width="{w * CELL}" height="{h * CELL - 8}" '
        f'viewBox="{x * CELL} {y * CELL + 4} {w * CELL} {h * CELL - 8}">'
        f'<g class="scroll" style="--run:-{length}px;animation-duration:{len(commits) * 2.4:g}s">'
        # The list is shown twice, so the loop has no visible seam.
        f'<g id="l">{"".join(lines)}</g><use href="#l" y="{length}"/></g></svg>',
        box(x + w / 2 - 3, y + h + 2, 6, 3, p["metal2"]), box(x + w / 2 - 9, y + h + 4, 18, 1, p["metal"])])


def chart(p, weeks):
    """The small screen: public activity of the last weeks. Logarithmic, because busy weeks are a thousand times the quiet ones."""
    x, y, w, h = 154, 36, 22, 24
    top = max(math.log1p(value) for value in weeks) or 1
    out = [box(x - 1, y - 1, w + 2, h + 2, p["metal"]), box(x, y, w, h, p["screen"])]
    for index, value in enumerate(weeks[-20:]):
        height = max(1, round(math.log1p(value) / top * (h - 4)))
        level = p["levels"][min(3, int(height / (h - 4) * 4))]
        out.append(box(x + 1 + index, y + h - 1 - height, 1, height, level))
    return "".join(out) + box(x + w / 2 - 1, y + h + 1, 2, 3, p["metal2"]) + box(x + w / 2 - 5, y + h + 4, 10, 1, p["metal"])


def desk(p):
    x, w, top = 64, 116, 65
    out = [box(x, top, w, 3, p["wood"]), box(x, top + 3, w, 1, p["wood2"])]
    out += [box(x + 3, top + 4, 3, FLOOR - top, p["wood2"]), box(x + w - 6, top + 4, 3, FLOOR - top, p["wood2"])]
    # Computer under the desk with two turning fans.
    cx, cy = 156, 70
    out += [box(cx, cy, 13, 17, p["metal2"]), box(cx + 1, cy + 1, 11, 15, p["screen"])]
    for index, fy in enumerate((cy + 2, cy + 9)):
        for frame, shape in enumerate((".###.|#.#.#|#####|#.#.#|.###.", ".###.|##.##|#.#.#|##.##|.###.")):
            out.append(f'<g class="fan f{frame}">{sprite(cx + 4, fy, shape, {"#": (p["packet"], p["crab"])[index]})}</g>')
    # Keyboard.
    out += [box(91, 63, 30, 2, p["metal3"]), box(92, 63, 28, 1, p["mug"])]
    return "".join(out)


def chair(p):
    return (sprite(100, 69, ".############.|##############|##############|##############|##############|##############|.############.",
                   {"#": p["chair"]}) + box(106, 76, 2, 9, p["metal3"]) + box(100, 85, 14, 1, p["metal3"])
            + box(99, 86, 2, 2, p["metal2"]) + box(106, 86, 2, 2, p["metal2"]) + box(113, 86, 2, 2, p["metal2"]))


def shelf(p, languages):
    """One book for each language, the most used ones first; a book is taller when more code is written in it."""
    x, y = 184, 33
    top = math.log1p(languages[0]["size"])
    out, at = [], x + 1
    for index, language in enumerate(languages[:8]):
        height = max(6, round(math.log1p(language["size"]) / top * 14) - index % 2)
        color = language["color"] or p["body"]
        out += [box(at, y - height, 3, height, color), box(at, y - height + 2, 3, 1, p["mug"], ' opacity=".55"')]
        at += 3
    return "".join(out) + box(x - 1, y, 28, 2, p["wood"]) + box(x + 1, y + 2, 2, 2, p["wood2"]) + box(x + 23, y + 2, 2, 2, p["wood2"])


def rack(p):
    """Three servers. The lead goes round, and its packets reach the two followers."""
    x, y, w = 185, 46, 25
    out = [box(x - 1, y - 1, w + 2, FLOOR + 3 - y, p["metal2"])]
    for node in range(3):
        ny = y + 1 + node * 12
        out += [box(x + 1, ny, w - 2, 10, p["metal"]), box(x + 1, ny + 9, w - 2, 1, p["metal2"])]
        out += [box(x + 3, ny + 2 + 2 * slot, 9, 1, p["metal2"]) for slot in range(3)]
        out.append(f'<g class="lead n{node}" style="animation-delay:-{(3 - node) * 4 % 12}s">{sprite(x + 14, ny + 2, "#.#.#|#####|#####", {"#": p["lead"]})}</g>')
        for lamp in range(3):
            out.append(box(x + 14 + lamp * 3, ny + 7, 1, 1, (p["on"], p["on"], p["packet"])[lamp],
                           f' class="lamp" style="animation-delay:-{(node * 5 + lamp * 3) * 0.37:.2f}s"'))
    out += [box(x + 2, FLOOR + 2, 3, 2, p["black"]), box(x + w - 5, FLOOR + 2, 3, 2, p["black"])]
    return "".join(out)


def plant(p):
    return (sprite(20, 62, "......##.......|..##..###..##..|..###.###.###..|...##.##.###...|##..####.##....|####.###.#..##.|.####.####.###.|...########....|.....####......",
                   {"#": p["leaf"]})
            + sprite(20, 66, "......#........|......##.......|......##.......|.......#.......|.......#.......", {"#": p["leaf2"]})
            + box(21, 71, 13, 3, p["pot"]) + box(22, 74, 11, 12, p["pot"]) + box(22, 74, 11, 1, p["pot2"]))


def crab(p):
    body = ("#.............#|##...........##|.#..#.....#..#.|.##.#.....#.##.|..###########..|.#############.|.####o###o####.|.#############.|..###########..")
    colors = {"#": p["crab"], "o": p["black"]}
    legs = (".#.#.#...#.#.#.", "..#.#.#.#.#.#..")
    steps = "".join(f'<g class="leg f{i}">{sprite(0, 9, leg, {"#": p["crab2"]})}</g>' for i, leg in enumerate(legs))
    return f'<g class="walk"><g transform="translate({42 * CELL} {88 * CELL})">{sprite(0, 0, body, colors)}{steps}</g></g>'


STYLE = """
.scroll{animation:scroll linear infinite}@keyframes scroll{to{transform:translateY(var(--run))}}
.star{animation:star 5s steps(2) infinite}@keyframes star{50%{opacity:.25}}
.cloud{animation:cloud 40s steps(20) infinite alternate}@keyframes cloud{to{transform:translateX(56px)}}
.fall{animation:fall linear infinite}@keyframes fall{to{transform:translateY(var(--drop))}}
.flash{opacity:0;animation:flash 7s steps(1) infinite}@keyframes flash{0%{opacity:1}3%{opacity:0}6%{opacity:1}9%{opacity:0}}
.lamp{animation:lamp 1.9s steps(1) infinite}@keyframes lamp{60%{opacity:.25}75%{opacity:1}}
.lead{opacity:0;animation:lead 12s steps(1) infinite}@keyframes lead{0%{opacity:1}33.33%{opacity:0}}
.f1{opacity:0}
.fan{animation:flip .5s steps(1) infinite}.fan.f1{animation-delay:-.25s}
.leg{animation:flip .6s steps(1) infinite}.leg.f1{animation-delay:-.3s}@keyframes flip{0%{opacity:1}50%{opacity:0}}
.steam{animation:steam 3s steps(4) infinite}@keyframes steam{0%{opacity:.7}to{opacity:0;transform:translateY(-16px)}}
.walk{animation:walk 26s steps(52) infinite alternate}@keyframes walk{to{transform:translateX(416px)}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}.lead.n0{opacity:1}}
"""


def room(p, data):
    width, top, height = ROOM_W * CELL, TOP * CELL, (ROOM_H - TOP) * CELL
    walls = "".join(box(x, 0, 5, FLOOR, p["stripe"]) for x in range(0, ROOM_W, 10))
    planks = "".join(box(0, y, ROOM_W, 1, p["plank"]) for y in range(FLOOR + 5, ROOM_H, 5))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {top} {width} {height}" role="img" aria-label="A pixel room: a window with the sky over Istanbul, a monitor with the latest commits, a shelf of languages and a rack of three servers">
<style>{STYLE}</style><clipPath id="c"><rect y="{top}" width="{width}" height="{height}" rx="10"/></clipPath><g clip-path="url(#c)" shape-rendering="crispEdges">
{box(0, 0, ROOM_W, FLOOR, p["wall"])}{walls}{box(0, FLOOR - 2, ROOM_W, 2, p["skirt"])}{box(0, FLOOR, ROOM_W, ROOM_H - FLOOR, p["floor"])}{planks}
{box(64, 90, 90, 9, p["rug"])}{box(66, 91, 86, 1, p["rug2"])}{box(66, 97, 86, 1, p["rug2"])}
{window(p, data["sky"])}
{monitor(p, data["commits"])}{chart(p, data["weeks"])}{desk(p)}{chair(p)}{shelf(p, data["languages"])}{rack(p)}{plant(p)}{crab(p)}
</g></svg>
"""


def wrap(value, limit):
    lines = [""]
    for word in value.split():
        if len(lines[-1]) + len(word) + 1 > limit:
            lines.append("")
        lines[-1] = (lines[-1] + " " + word).strip()
    return lines


def icon_path(name, x, y, size):
    return "".join(f"M{x + dx * size} {y + dy * size}h{size}v{size}h{-size}z"
                   for dy, row in enumerate(ICONS[name].split("|")) for dx, mark in enumerate(row) if mark == "#")


# The width is that of the picture, not of the page. On phones a description would be too small to read.
# The choice is made in here because GitHub rewrites the media of a <source> that also names a color scheme.
CARD_STYLE = ".narrow{display:none}@media(max-width:280px){.wide{display:none}.narrow{display:inline}}"


def card(p, project, data):
    # Two cards fill a row without a space between them, so the gap is part of the pictures:
    # the left card ends before its right edge, the right one starts after its left edge.
    right = PROJECTS.index(project) % 2
    repo, title, description, icon = project
    info = data["projects"].get(repo, {})
    language = info.get("language") or {"name": "", "color": p["body"]}
    color = language["color"] or p["body"]
    pixels = icon_path(icon, 26, 26, 5)
    lines = "".join(f'<text x="104" y="{71 + i * 19}">{escape(line)}</text>' for i, line in enumerate(wrap(description, 46)[:3]))
    release = info.get("release") or ""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-8 * right} 0 444 166" role="img" aria-label="{escape(title)}: {escape(description)}">
<style>{CARD_STYLE}</style><rect x=".5" y=".5" width="435" height="152" rx="9.5" fill="{p["card"]}" stroke="{p["line"]}"/>
<path d="{pixels}" fill="{color}" shape-rendering="crispEdges"/>
<g class="wide">{text(104, 26, title, 2.5, p["head"])}
<g font-family="{SANS}" font-size="13.5" fill="{p["body"]}">{lines}
<text x="104" y="134" font-size="12.5">{escape(language["name"])}</text><text x="412" y="134" font-size="12.5" text-anchor="end">{escape(release)}</text></g></g>
<g class="narrow">{text(104, 36, title, 4.5, p["head"])}
<g font-family="{SANS}" font-size="29" fill="{p["body"]}"><text x="26" y="126">{escape(language["name"])}</text><text x="410" y="126" text-anchor="end">{escape(release)}</text></g></g>
</svg>
"""


def main(source, target):
    data, out = json.loads(Path(source).read_text()), Path(target)
    out.mkdir(exist_ok=True)
    for palette in (DARK, LIGHT):
        (out / f"room-{palette['mode']}.svg").write_text(room(palette, data))
        for project in PROJECTS:
            (out / f"card-{project[0]}-{palette['mode']}.svg").write_text(card(palette, project, data))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
