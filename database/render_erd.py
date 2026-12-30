#!/usr/bin/env python3
"""Render the HanoiCulturalMap ERD from database/schema.sql.

This script does not connect to MySQL. It reads the checked-in DDL, writes an
editable Graphviz DOT source, and draws a high-resolution PNG with Pillow.
"""

from __future__ import annotations

import heapq
import math
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parent
SCHEMA = ROOT / "schema.sql"
DOT_OUT = ROOT / "erd.dot"
PNG_OUT = ROOT / "ERD.png"

SCALE = 2
CANVAS_W = 4660
CANVAS_H = 3740
CARD_W = 620
HEADER_H = 54
ROW_H = 31
FOOTER_H = 48
GRID = 16

COLORS = {
    "ink": "#172B3A",
    "muted": "#607587",
    "paper": "#F5F8FB",
    "card": "#FFFFFF",
    "border": "#B9C9D5",
    "line": "#38556B",
    "blue": "#2E6F9E",
    "teal": "#177E79",
    "purple": "#7454A5",
    "amber": "#B46B17",
    "red": "#B04C4C",
    "green": "#37805A",
    "pk_bg": "#DCEBFA",
    "fk_bg": "#E2F2EE",
    "uq_bg": "#F5E9D5",
}

GROUPS = [
    ("PLACE AND CATEGORY", (130, 240, 1510, 1360), "#EAF2F8", COLORS["blue"]),
    ("EVENT AND SCHEDULE", (1550, 240, 3020, 1360), "#EDF5F3", COLORS["teal"]),
    ("TAGS AND LINK TABLES", (3060, 240, 4520, 1360), "#F3EFF8", COLORS["purple"]),
    ("ACCOUNT AND INTERACTIONS", (130, 1420, 4520, 2530), "#EEF3F7", COLORS["blue"]),
    ("PERSONAL PLACES AND DIARY", (130, 2590, 3770, 3620), "#F8F2E9", COLORS["amber"]),
]

POSITIONS = {
    "category": (210, 365),
    "place": (900, 365),
    "event": (1650, 365),
    "event_schedule": (2350, 365),
    "tag": (3130, 365),
    "event_tag": (3900, 365),
    "place_tag": (3900, 760),
    "auth_session": (210, 1655),
    "user": (900, 1655),
    "favorite": (1650, 1655),
    "user_favorite": (2350, 1655),
    "place_review": (3050, 1655),
    "place_visit": (3750, 1655),
    "personal_place": (900, 2780),
    "personal_diary_entry": (1800, 2780),
    "personal_diary_image": (2700, 2780),
}

EDGE_COLORS = [COLORS["blue"], COLORS["teal"], COLORS["purple"], COLORS["amber"], COLORS["green"]]


@dataclass
class Column:
    name: str
    sql_type: str
    nullable: bool
    pk_index: int | None = None
    uq_index: int | None = None
    fk_ids: list[str] = field(default_factory=list)


@dataclass
class ForeignKey:
    ident: str
    name: str
    child: str
    child_columns: tuple[str, ...]
    parent: str
    parent_columns: tuple[str, ...]

    @property
    def nullable(self) -> bool:
        return any(TABLES[self.child][c].nullable for c in self.child_columns)


TABLES: dict[str, dict[str, Column]] = {}
PKS: dict[str, tuple[str, ...]] = {}
UNIQUES: dict[str, list[tuple[str, ...]]] = defaultdict(list)
FKS: list[ForeignKey] = []


def cols_from(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"`([^`]+)`", text))


def parse_schema() -> None:
    source = SCHEMA.read_text(encoding="utf-8-sig")
    tables = re.findall(r"CREATE TABLE `([^`]+)` \((.*?)\) ENGINE=", source, re.S | re.I)
    if not tables:
        raise ValueError("No CREATE TABLE blocks found in database/schema.sql")

    fk_specs: list[tuple[str, str, tuple[str, ...], str, tuple[str, ...]]] = []
    for table_name, body in tables:
        columns: dict[str, Column] = {}
        primary: tuple[str, ...] = ()
        unique_keys: list[tuple[str, ...]] = []
        for raw_line in body.splitlines():
            line = raw_line.strip().rstrip(",")
            col_match = re.match(r"`([^`]+)`\s+(.+)$", line)
            if col_match:
                name, rest = col_match.groups()
                type_match = re.match(r"([A-Za-z]+(?:\([^)]*\))?)(?:\s+(unsigned))?", rest, re.I)
                sql_type = " ".join(part for part in type_match.groups() if part) if type_match else "type"
                columns[name] = Column(name, sql_type, "NOT NULL" not in rest.upper())
                continue
            pk_match = re.match(r"PRIMARY KEY\s*\((.*)\)", line, re.I)
            if pk_match:
                primary = cols_from(pk_match.group(1))
                continue
            uq_match = re.match(r"UNIQUE KEY `[^`]+`\s*\((.*)\)", line, re.I)
            if uq_match:
                unique_keys.append(cols_from(uq_match.group(1)))
                continue
            fk_match = re.match(
                r"CONSTRAINT `([^`]+)` FOREIGN KEY\s*\((.*?)\) REFERENCES `([^`]+)`\s*\((.*?)\)",
                line,
                re.I,
            )
            if fk_match:
                name, child_cols, parent, parent_cols = fk_match.groups()
                fk_specs.append((name, table_name, cols_from(child_cols), parent, cols_from(parent_cols)))

        TABLES[table_name] = columns
        PKS[table_name] = primary
        UNIQUES[table_name] = unique_keys
        for index, name in enumerate(primary, 1):
            columns[name].pk_index = index if len(primary) > 1 else 0
        for unique in unique_keys:
            for index, name in enumerate(unique, 1):
                if columns[name].uq_index is None:
                    columns[name].uq_index = index if len(unique) > 1 else 0

    for idx, (name, child, child_cols, parent, parent_cols) in enumerate(fk_specs, 1):
        if len(child_cols) != len(parent_cols):
            raise ValueError(f"Mismatched FK columns in {name}")
        ident = f"R{idx:02d}"
        fk = ForeignKey(ident, name, child, child_cols, parent, parent_cols)
        FKS.append(fk)
        for col_name in child_cols:
            TABLES[child][col_name].fk_ids.append(ident)


def key_label(table: str, cols: tuple[str, ...]) -> str:
    return "(" + ", ".join(cols) + ")" if len(cols) > 1 else cols[0]


def is_unique_target(table: str, cols: tuple[str, ...]) -> bool:
    return cols == PKS[table] or cols in UNIQUES[table]


def verify_schema_model() -> None:
    expected_tables = {
        "auth_session", "category", "event", "event_schedule", "event_tag", "favorite",
        "personal_diary_entry", "personal_diary_image", "personal_place", "place",
        "place_review", "place_tag", "place_visit", "tag", "user", "user_favorite",
    }
    if set(TABLES) != expected_tables:
        raise ValueError(f"Schema table set mismatch: {sorted(TABLES)}")
    if len(FKS) != 22:
        raise ValueError(f"Expected 22 foreign keys from schema.sql; parsed {len(FKS)}")
    for fk in FKS:
        if fk.parent not in TABLES or fk.child not in TABLES:
            raise ValueError(f"Unknown table in {fk.name}")
        for col in fk.child_columns:
            if col not in TABLES[fk.child]:
                raise ValueError(f"Unknown column {fk.child}.{col} in {fk.name}")
        for col in fk.parent_columns:
            if col not in TABLES[fk.parent]:
                raise ValueError(f"Unknown column {fk.parent}.{col} in {fk.name}")
        if not is_unique_target(fk.parent, fk.parent_columns):
            raise ValueError(f"Referenced columns are not a declared key: {fk.name}")


def html_escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def write_dot() -> None:
    lines = [
        "// Generated from database/schema.sql by database/render_erd.py.",
        "// Relationship IDs R01-R22 follow the CREATE TABLE / CONSTRAINT order in schema.sql.",
        "digraph HanoiCulturalMap_ERD {",
        '  graph [rankdir=LR, splines=ortho, nodesep=0.42, ranksep=0.75, bgcolor="#F5F8FB", pad=0.35, fontname="Arial"];',
        '  node [shape=plain, fontname="Arial", fontsize=10];',
        '  edge [fontname="Arial", fontsize=9, color="#38556B", penwidth=1.4, dir=both, arrowtail=odotcrow, arrowhead=tee];',
    ]
    groups = {
        "Place_and_category": ["category", "place"],
        "Events_and_schedule": ["event", "event_schedule"],
        "Tags_and_links": ["tag", "place_tag", "event_tag"],
        "Account_and_interactions": ["auth_session", "user", "favorite", "user_favorite", "place_review", "place_visit"],
        "Personal_places_and_diary": ["personal_place", "personal_diary_entry", "personal_diary_image"],
    }
    composite_fk = next(f for f in FKS if f.ident == "R10")
    for group_name, members in groups.items():
        lines.append(f"  subgraph cluster_{group_name} {{")
        lines.append(f'    label="{group_name.replace("_", " ")}"; color="#C4D2DC"; style="rounded"; bgcolor="#F9FBFC";')
        for table_name in members:
            rows = [f'<TR><TD BGCOLOR="#24465D" COLSPAN="3"><FONT COLOR="white"><B>{table_name}</B></FONT></TD></TR>']
            for column in TABLES[table_name].values():
                markers = []
                if column.pk_index is not None:
                    markers.append("PK" + (str(column.pk_index) if column.pk_index else ""))
                if column.uq_index is not None and column.pk_index is None:
                    markers.append("UQ" + (str(column.uq_index) if column.uq_index else ""))
                if column.fk_ids:
                    markers.extend(column.fk_ids)
                nullable = " NULL" if column.nullable else " NOT NULL"
                marker_text = ", ".join(markers)
                rows.append(
                    f'<TR><TD PORT="c_{html_escape(column.name)}" ALIGN="LEFT">{html_escape(column.name)}</TD>'
                    f'<TD ALIGN="LEFT">{html_escape(column.sql_type)}{nullable}</TD>'
                    f'<TD ALIGN="LEFT"><FONT COLOR="#177E79">{html_escape(marker_text)}</FONT></TD></TR>'
                )
            if table_name == composite_fk.child:
                rows.append('<TR><TD PORT="fk_R10" COLSPAN="3" ALIGN="LEFT" BGCOLOR="#E2F2EE">R10 composite FK: (Personal_place_id, User_id)</TD></TR>')
            if table_name == composite_fk.parent:
                rows.append('<TR><TD PORT="key_R10" COLSPAN="3" ALIGN="LEFT" BGCOLOR="#F5E9D5">UQ target: (Personal_place_id, User_id)</TD></TR>')
            label = "<<TABLE BORDER=1 CELLBORDER=0 CELLSPACING=0 CELLPADDING=4 COLOR=\"#B9C9D5\">" + "".join(rows) + "</TABLE>>"
            lines.append(f'    "{table_name}" [label={label}];')
        lines.append("  }")
    for fk in FKS:
        if len(fk.child_columns) > 1:
            child_port = f'fk_{fk.ident}'
            parent_port = f'key_{fk.ident}'
        else:
            child_port = "c_" + fk.child_columns[0]
            parent_port = "c_" + fk.parent_columns[0]
        optional_parent = ", arrowhead=odottee" if fk.nullable else ""
        lines.append(
            f'  "{fk.child}":"{child_port}" -> "{fk.parent}":"{parent_port}" '
            f'[label="{fk.ident}", tooltip="{fk.name}: {fk.child}.{key_label(fk.child, fk.child_columns)} -> '
            f'{fk.parent}.{key_label(fk.parent, fk.parent_columns)}"{optional_parent}];'
        )
    lines.append("}")
    DOT_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    paths = [
        Path("C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf"),
    ]
    for candidate in paths:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size * SCALE)
    return ImageFont.load_default(size=size * SCALE)


FONTS = {
    "title": font(44, True),
    "subtitle": font(19),
    "group": font(19, True),
    "header": font(20, True),
    "field": font(17),
    "field_bold": font(17, True),
    "type": font(14),
    "badge": font(13, True),
    "footer": font(13),
    "line_label": font(14, True),
    "legend": font(17),
}


def px(value: float) -> int:
    return int(round(value * SCALE))


def card_height(table: str) -> int:
    return HEADER_H + ROW_H * len(TABLES[table]) + FOOTER_H


def rect_for(table: str, pad: int = 0) -> tuple[int, int, int, int]:
    x, y = POSITIONS[table]
    return x - pad, y - pad, x + CARD_W + pad, y + card_height(table) + pad


def field_center(table: str, column: str) -> tuple[float, float]:
    x, y = POSITIONS[table]
    row_index = list(TABLES[table]).index(column)
    return x + CARD_W / 2, y + HEADER_H + row_index * ROW_H + ROW_H / 2


def anchor(table: str, columns: tuple[str, ...], side: str) -> tuple[float, float]:
    centers = [field_center(table, col) for col in columns]
    mid_y = sum(p[1] for p in centers) / len(centers)
    x, y = POSITIONS[table]
    if side == "left":
        return x, mid_y
    return x + CARD_W, mid_y


def edge_endpoints(fk: ForeignKey) -> tuple[tuple[float, float], tuple[float, float], str, str]:
    # Edge is routed parent -> child so parent cardinality sits at the line head.
    parent_x = POSITIONS[fk.parent][0] + CARD_W / 2
    child_x = POSITIONS[fk.child][0] + CARD_W / 2
    if parent_x <= child_x:
        parent_side, child_side = "right", "left"
    else:
        parent_side, child_side = "left", "right"
    parent_point = anchor(fk.parent, fk.parent_columns, parent_side)
    child_point = anchor(fk.child, fk.child_columns, child_side)
    return parent_point, child_point, parent_side, child_side


def outside_point(point: tuple[float, float], side: str, distance: int = 24) -> tuple[int, int]:
    x, y = point
    delta = {"left": (-distance, 0), "right": (distance, 0), "top": (0, -distance), "bottom": (0, distance)}[side]
    return round(x + delta[0]), round(y + delta[1])


def astar(start: tuple[int, int], goal: tuple[int, int], obstacles: list[tuple[int, int, int, int]], occupied: set[tuple[int, int]]) -> list[tuple[int, int]]:
    def gridpoint(p: tuple[int, int]) -> tuple[int, int]:
        return round(p[0] / GRID), round(p[1] / GRID)

    start_g, goal_g = gridpoint(start), gridpoint(goal)
    min_x, max_x = 0, math.ceil(CANVAS_W / GRID)
    min_y, max_y = 0, math.ceil(CANVAS_H / GRID)

    def blocked(node: tuple[int, int]) -> bool:
        x, y = node[0] * GRID, node[1] * GRID
        return any(l <= x <= r and t <= y <= b for l, t, r, b in obstacles)

    queue: list[tuple[float, int, tuple[int, int], int]] = []
    serial = 0
    heapq.heappush(queue, (0, serial, start_g, -1))
    costs = {(start_g, -1): 0.0}
    previous: dict[tuple[tuple[int, int], int], tuple[tuple[int, int], int] | None] = {(start_g, -1): None}
    best_key = None
    directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
    while queue:
        _, _, node, direction = heapq.heappop(queue)
        state = (node, direction)
        if node == goal_g:
            best_key = state
            break
        base = costs[state]
        for next_dir, (dx, dy) in enumerate(directions):
            nxt = (node[0] + dx, node[1] + dy)
            if not (min_x <= nxt[0] <= max_x and min_y <= nxt[1] <= max_y):
                continue
            if nxt != goal_g and nxt != start_g and blocked(nxt):
                continue
            step_cost = 1.0 + (4.0 if direction != -1 and direction != next_dir else 0.0)
            if nxt in occupied:
                step_cost += 4.0
            # Keep paths a few cells apart where free space allows it.
            if any((nxt[0] + ox, nxt[1] + oy) in occupied for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                step_cost += 0.5
            next_state = (nxt, next_dir)
            new_cost = base + step_cost
            if new_cost >= costs.get(next_state, float("inf")):
                continue
            costs[next_state] = new_cost
            previous[next_state] = state
            heuristic = abs(nxt[0] - goal_g[0]) + abs(nxt[1] - goal_g[1])
            serial += 1
            heapq.heappush(queue, (new_cost + heuristic, serial, nxt, next_dir))
    if best_key is None:
        raise RuntimeError(f"Could not route relationship from {start} to {goal}")
    path: list[tuple[int, int]] = []
    state = best_key
    while state is not None:
        path.append((state[0][0] * GRID, state[0][1] * GRID))
        state = previous[state]
    path.reverse()
    return simplify_path(path)


def simplify_path(path: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if len(path) < 3:
        return path
    out = [path[0]]
    for index in range(1, len(path) - 1):
        a, b, c = out[-1], path[index], path[index + 1]
        if (b[0] - a[0], b[1] - a[1]) == (c[0] - b[0], c[1] - b[1]):
            continue
        out.append(b)
    out.append(path[-1])
    return out


def occupy_path(path: list[tuple[int, int]], occupied: set[tuple[int, int]]) -> None:
    for first, second in zip(path, path[1:]):
        x1, y1 = first
        x2, y2 = second
        steps = max(abs(x2 - x1), abs(y2 - y1)) // GRID or 1
        for index in range(steps + 1):
            x = round((x1 + (x2 - x1) * index / steps) / GRID)
            y = round((y1 + (y2 - y1) * index / steps) / GRID)
            occupied.add((x, y))


def draw_badge(draw: ImageDraw.ImageDraw, x: int, y: int, text: str, fill: str, ink: str = COLORS["ink"]) -> int:
    f = FONTS["badge"]
    box = draw.textbbox((0, 0), text, font=f)
    width = box[2] - box[0] + px(12)
    height = px(20)
    draw.rounded_rectangle((x, y, x + width, y + height), radius=px(5), fill=fill)
    draw.text((x + px(6), y + px(1)), text, font=f, fill=ink)
    return width


def draw_card(draw: ImageDraw.ImageDraw, table: str) -> None:
    x, y = POSITIONS[table]
    width = CARD_W
    height = card_height(table)
    box = (px(x), px(y), px(x + width), px(y + height))
    draw.rounded_rectangle(box, radius=px(10), fill=COLORS["card"], outline=COLORS["border"], width=px(2))
    draw.rounded_rectangle((px(x), px(y), px(x + width), px(y + HEADER_H)), radius=px(10), fill="#24465D")
    draw.rectangle((px(x), px(y + HEADER_H - 12), px(x + width), px(y + HEADER_H)), fill="#24465D")
    draw.text((px(x + 17), px(y + 13)), table, font=FONTS["header"], fill="#FFFFFF")

    pk = PKS[table]
    composite_pk = len(pk) > 1
    for index, column in enumerate(TABLES[table].values()):
        row_y = y + HEADER_H + index * ROW_H
        if index % 2:
            draw.rectangle((px(x + 1), px(row_y), px(x + width - 1), px(row_y + ROW_H)), fill="#F6F9FB")
        draw.line((px(x), px(row_y + ROW_H), px(x + width), px(row_y + ROW_H)), fill="#E7EDF2", width=px(1))
        is_pk = column.pk_index is not None
        name_font = FONTS["field_bold"] if is_pk else FONTS["field"]
        draw.text((px(x + 13), px(row_y + 6)), column.name, font=name_font, fill=COLORS["ink"])
        type_label = "enum" if column.sql_type.lower().startswith("enum(") else column.sql_type
        draw.text((px(x + 240), px(row_y + 7)), type_label, font=FONTS["type"], fill=COLORS["muted"])
        badge_x = px(x + 410)
        if is_pk:
            tag = "PK" + (str(column.pk_index) if composite_pk else "")
            badge_x += draw_badge(draw, badge_x, px(row_y + 5), tag, COLORS["pk_bg"]) + px(4)
        if column.uq_index is not None:
            tag = "UQ" + (str(column.uq_index) if column.uq_index else "")
            badge_x += draw_badge(draw, badge_x, px(row_y + 5), tag, COLORS["uq_bg"]) + px(4)
        for ident in column.fk_ids:
            badge_x += draw_badge(draw, badge_x, px(row_y + 5), ident, COLORS["fk_bg"], COLORS["teal"]) + px(3)

    footer_y = y + HEADER_H + ROW_H * len(TABLES[table])
    draw.rectangle((px(x + 1), px(footer_y), px(x + width - 1), px(y + height - 1)), fill="#F1F5F8")
    if composite_pk:
        footer = "Composite PK: " + key_label(table, pk)
    else:
        uniques = [u for u in UNIQUES[table] if len(u) > 1]
        footer = "Composite UQ: " + "; ".join(key_label(table, u) for u in uniques) if uniques else "Fields marked FK match line ID in the diagram."
    draw.text((px(x + 12), px(footer_y + 14)), footer, font=FONTS["footer"], fill=COLORS["muted"])


def draw_endpoint(draw: ImageDraw.ImageDraw, point: tuple[float, float], side: str, child_end: bool, nullable: bool, color: str) -> None:
    x, y = point
    sx, sy = px(x), px(y)
    # Draw conventional endpoint marks on the table edge: a single bar at the
    # referenced row, and optional crow's foot at the referencing table.
    if child_end:
        # The common crow's-foot junction is just outside the child table.
        vec = {"left": (-1, 0), "right": (1, 0), "top": (0, -1), "bottom": (0, 1)}[side]
        ux, uy = vec
        jx, jy = sx + ux * px(12), sy + uy * px(12)
        spread = px(9)
        if side in ("left", "right"):
            draw.line((jx, jy, sx, sy - spread), fill=color, width=px(2))
            draw.line((jx, jy, sx, sy), fill=color, width=px(2))
            draw.line((jx, jy, sx, sy + spread), fill=color, width=px(2))
            circle_x = jx + (px(9) if side == "left" else -px(9))
            draw.ellipse((circle_x - px(5), jy - px(5), circle_x + px(5), jy + px(5)), outline=color, fill=COLORS["paper"], width=px(2))
        else:
            draw.line((jx, jy, sx - spread, sy), fill=color, width=px(2))
            draw.line((jx, jy, sx, sy), fill=color, width=px(2))
            draw.line((jx, jy, sx + spread, sy), fill=color, width=px(2))
            circle_y = jy + (px(9) if side == "top" else -px(9))
            draw.ellipse((jx - px(5), circle_y - px(5), jx + px(5), circle_y + px(5)), outline=color, fill=COLORS["paper"], width=px(2))
    else:
        # A referenced key has exactly one matching parent. Nullable FK columns
        # permit zero-or-one parent, shown with an open circle beside the bar.
        if side in ("left", "right"):
            mark_x = sx + (px(10) if side == "left" else -px(10))
            draw.line((mark_x, sy - px(9), mark_x, sy + px(9)), fill=color, width=px(3))
            if nullable:
                circle_x = mark_x + (px(9) if side == "left" else -px(9))
                draw.ellipse((circle_x - px(4), sy - px(4), circle_x + px(4), sy + px(4)), outline=color, fill=COLORS["paper"], width=px(2))
        else:
            mark_y = sy + (px(10) if side == "top" else -px(10))
            draw.line((sx - px(9), mark_y, sx + px(9), mark_y), fill=color, width=px(3))
            if nullable:
                circle_y = mark_y + (px(9) if side == "top" else -px(9))
                draw.ellipse((sx - px(4), circle_y - px(4), sx + px(4), circle_y + px(4)), outline=color, fill=COLORS["paper"], width=px(2))


def line_label_position(path: list[tuple[int, int]]) -> tuple[int, int]:
    # Label near the referencing table, where each FK has its own field row.
    for index in range(len(path) - 2, max(-1, len(path) - 5), -1):
        a, b = path[index], path[index + 1]
        length = abs(b[0] - a[0]) + abs(b[1] - a[1])
        if length >= px(65):
            mid_x, mid_y = (a[0] + b[0]) // 2, (a[1] + b[1]) // 2
            if a[1] == b[1]:
                return mid_x, mid_y - px(16)
            return mid_x + px(20), mid_y
    return path[-1][0] + px(22), path[-1][1] - px(15)


def render_png() -> None:
    image = Image.new("RGB", (px(CANVAS_W), px(CANVAS_H)), COLORS["paper"])
    draw = ImageDraw.Draw(image)
    draw.text((px(140), px(72)), "HanoiCulturalMap | MySQL ERD", font=FONTS["title"], fill=COLORS["ink"])
    draw.text((px(145), px(137)), "16 tables  ·  22 foreign keys  ·  all relationships parsed from database/schema.sql", font=FONTS["subtitle"], fill=COLORS["muted"])

    for label, (left, top, right, bottom), fill, accent in GROUPS:
        draw.rounded_rectangle((px(left), px(top), px(right), px(bottom)), radius=px(18), fill=fill, outline="#D1DDE5", width=px(2))
        draw.rounded_rectangle((px(left), px(top), px(left + 13), px(bottom)), radius=px(6), fill=accent)
        draw.text((px(left + 28), px(top + 17)), label, font=FONTS["group"], fill=accent)

    obstacles = [rect_for(table, 28) for table in TABLES]
    obstacles.extend((left + 12, top + 8, right - 8, top + 58) for _, (left, top, right, _), _, _ in GROUPS)
    occupied: set[tuple[int, int]] = set()
    routed: list[tuple[ForeignKey, list[tuple[int, int]], tuple[float, float], tuple[float, float], str, str]] = []
    route_order = sorted(FKS, key=lambda fk: abs(POSITIONS[fk.child][0] - POSITIONS[fk.parent][0]) + abs(POSITIONS[fk.child][1] - POSITIONS[fk.parent][1]), reverse=True)
    for fk in route_order:
        parent_point, child_point, parent_side, child_side = edge_endpoints(fk)
        start = outside_point(parent_point, parent_side)
        goal = outside_point(child_point, child_side)
        path = astar(start, goal, obstacles, occupied)
        occupy_path(path, occupied)
        routed.append((fk, path, parent_point, child_point, parent_side, child_side))

    # Place connector strokes first, followed by table cards.
    for fk, path, parent_point, child_point, parent_side, child_side in routed:
        relation_index = int(fk.ident[1:])
        color = EDGE_COLORS[(relation_index - 1) % len(EDGE_COLORS)]
        points = [(px(x), px(y)) for x, y in path]
        if len(points) >= 2:
            draw.line(points, fill="#FFFFFF", width=px(8), joint="curve")
            draw.line(points, fill=color, width=px(3), joint="curve")
        # Tiny edge stubs ensure endpoints visibly touch their field-row ports.
        start = (px(parent_point[0]), px(parent_point[1]))
        outside_start = points[0]
        end = (px(child_point[0]), px(child_point[1]))
        outside_end = points[-1]
        draw.line((start, outside_start), fill=color, width=px(3))
        draw.line((outside_end, end), fill=color, width=px(3))

    for table in TABLES:
        draw_card(draw, table)

    for fk, path, parent_point, child_point, parent_side, child_side in routed:
        color = EDGE_COLORS[(int(fk.ident[1:]) - 1) % len(EDGE_COLORS)]
        draw_endpoint(draw, parent_point, parent_side, False, fk.nullable, color)
        draw_endpoint(draw, child_point, child_side, True, fk.nullable, color)
        points = [(px(x), px(y)) for x, y in path]
        label_x, label_y = line_label_position(points)
        label = fk.ident
        box = draw.textbbox((0, 0), label, font=FONTS["line_label"])
        label_w, label_h = box[2] - box[0] + px(12), box[3] - box[1] + px(5)
        draw.rounded_rectangle((label_x - label_w // 2, label_y - label_h // 2, label_x + label_w // 2, label_y + label_h // 2), radius=px(5), fill="#FFFFFF", outline=color, width=px(1))
        draw.text((label_x - label_w // 2 + px(6), label_y - label_h // 2 + px(1)), label, font=FONTS["line_label"], fill=color)

    # Legend panel.
    lx, ly = 3970, 2780
    draw.rounded_rectangle((px(lx), px(ly), px(4520), px(3505)), radius=px(16), fill="#FFFFFF", outline=COLORS["border"], width=px(2))
    draw.text((px(lx + 24), px(ly + 24)), "LEGEND", font=FONTS["group"], fill=COLORS["ink"])
    legend_rows = [
        ("PK", "Primary key", COLORS["pk_bg"]),
        ("PK1 / PK2", "Composite primary key", COLORS["pk_bg"]),
        ("UQ1 / UQ2", "Composite unique key", COLORS["uq_bg"]),
        ("R01 ... R22", "Foreign key and matching line ID", COLORS["fk_bg"]),
    ]
    legend_y = ly + 78
    for token, description, fill in legend_rows:
        draw_badge(draw, px(lx + 25), px(legend_y), token, fill)
        draw.text((px(lx + 165), px(legend_y + 2)), description, font=FONTS["legend"], fill=COLORS["ink"])
        legend_y += 51
    draw.line((px(lx + 25), px(legend_y + 2), px(lx + 100), px(legend_y + 2)), fill=COLORS["line"], width=px(3))
    draw.text((px(lx + 120), px(legend_y - 10)), "1", font=FONTS["legend"], fill=COLORS["ink"])
    draw.text((px(lx + 174), px(legend_y - 10)), "to", font=FONTS["legend"], fill=COLORS["muted"])
    draw.text((px(lx + 223), px(legend_y - 10)), "0..N", font=FONTS["legend"], fill=COLORS["ink"])
    draw.text((px(lx + 25), px(legend_y + 31)), "Bar = 1   ·   circle = optional   ·   crow's foot = many", font=FONTS["footer"], fill=COLORS["muted"])
    draw.text((px(lx + 25), px(legend_y + 65)), "N-N via: place_tag, event_tag, favorite, user_favorite", font=FONTS["footer"], fill=COLORS["ink"])
    draw.text((px(lx + 25), px(legend_y + 91)), "User-place links also include place_review and place_visit.", font=FONTS["footer"], fill=COLORS["ink"])
    draw.text((px(lx + 25), px(legend_y + 119)), "favorite and user_favorite are separate tables.", font=FONTS["footer"], fill=COLORS["muted"])
    draw.text((px(lx + 25), px(legend_y + 147)), "No one-to-one foreign key is declared in schema.sql.", font=FONTS["footer"], fill=COLORS["muted"])

    # Explicitly identify the composite relationship without inventing an extra edge.
    draw.text((px(140), px(3660)), "R10: personal_diary_entry (Personal_place_id, User_id) -> personal_place (Personal_place_id, User_id)", font=FONTS["footer"], fill=COLORS["muted"])
    image.save(PNG_OUT, format="PNG", dpi=(300, 300), optimize=True)


def main() -> None:
    parse_schema()
    verify_schema_model()
    write_dot()
    render_png()
    print(f"Parsed {len(TABLES)} tables and {len(FKS)} foreign keys from schema.sql")
    print("Wrote database/erd.dot")
    print(f"Wrote database/ERD.png ({px(CANVAS_W)} x {px(CANVAS_H)} px)")


if __name__ == "__main__":
    main()
