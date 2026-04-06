import pygame
import math
from puzzle import SWITCH_SIZE

BG_TOP      = (9, 24, 38)
BG_BOTTOM   = (17, 45, 62)
PANEL_BG    = (11, 29, 42)
TILE        = (53, 176, 178)
TILE_SWITCH = (247, 183, 49)
WHITE       = (247, 252, 255)
BLACK       = (7, 20, 29)
GREY        = (147, 175, 192)
BTN_BG      = (27, 66, 91)
BTN_HOVER   = (39, 96, 131)
BTN_BORDER  = (117, 178, 208)
TRACK_EDGE  = (95, 152, 184)
STATUS_OK   = (191, 242, 196)

TILE_W, TILE_H = 42, 42
LEFT_W         = 190
BOARD_W        = 760
LOG_W          = 210
WIN_W, WIN_H   = LEFT_W + BOARD_W + LOG_W, 600
BOARD_CX       = LEFT_W + BOARD_W // 2  # horizontal center of the board
BOARD_CY       = WIN_H // 2 + 10
TRACK_STRAIGHT_W = 340
TRACK_TOP_Y      = BOARD_CY - 140
TRACK_BOTTOM_Y   = BOARD_CY + 140
SWITCH_LINE_DY   = -9
SWITCH_LABEL_DY  = -26


def _lerp_int(a: int, b: int, t: float) -> int:
    return int(round(a * (1 - t) + b * t))


def _stadium_point(s: float, left_x: int, right_x: int, mid_y: int, curve_r: int) -> tuple[int, int]:
    """Return point on stadium track by arc-length parameter s."""
    top_len = right_x - left_x
    right_arc = math.pi * curve_r
    bot_len = right_x - left_x
    left_arc = math.pi * curve_r

    if s <= top_len:
        x = left_x + s
        y = mid_y - curve_r
        return int(x), int(y)

    s -= top_len
    if s <= right_arc:
        t = s / max(1e-9, right_arc)
        angle = -math.pi / 2 + math.pi * t  # top -> bottom
        x = right_x + curve_r * math.cos(angle)
        y = mid_y + curve_r * math.sin(angle)
        return int(x), int(y)

    s -= right_arc
    if s <= bot_len:
        x = right_x - s
        y = mid_y + curve_r
        return int(x), int(y)

    s -= bot_len
    t = s / max(1e-9, left_arc)
    angle = math.pi / 2 + math.pi * t  # bottom -> top
    x = left_x + curve_r * math.cos(angle)
    y = mid_y + curve_r * math.sin(angle)
    return int(x), int(y)


def tile_positions(n, k):
    if n <= 0:
        return []

    left_x = BOARD_CX - TRACK_STRAIGHT_W // 2
    right_x = BOARD_CX + TRACK_STRAIGHT_W // 2
    mid_y = (TRACK_TOP_Y + TRACK_BOTTOM_Y) // 2
    curve_r = (TRACK_BOTTOM_Y - TRACK_TOP_Y) // 2

    perimeter = 2 * (right_x - left_x) + 2 * math.pi * curve_r
    step = perimeter / n

    # Start offset so the first k tiles (switch zone) are centered on top middle.
    top_len = right_x - left_x
    top_mid_s = top_len / 2
    switch_center_shift = ((max(1, k) - 1) / 2) * step
    start_s = (top_mid_s - switch_center_shift) % perimeter

    pos = []
    for i in range(n):
        cx, cy = _stadium_point((start_s + i * step) % perimeter, left_x, right_x, mid_y, curve_r)
        pos.append((cx - TILE_W // 2, cy - TILE_H // 2))

    return pos


class Button:
    def __init__(self, x, y, w, h, label):
        self.rect  = pygame.Rect(x, y, w, h)
        self.label = label

    def draw(self, surface, font):
        color = BTN_HOVER if self.rect.collidepoint(pygame.mouse.get_pos()) else BTN_BG
        shadow = self.rect.move(0, 2)
        pygame.draw.rect(surface, (8, 21, 30), shadow, border_radius=8)
        pygame.draw.rect(surface, color, self.rect, border_radius=6)
        pygame.draw.rect(surface, BTN_BORDER, self.rect, 1, border_radius=6)
        txt = font.render(self.label, True, WHITE)
        surface.blit(txt, txt.get_rect(center=self.rect.center))

    def is_clicked(self, event):
        return event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos)


def draw_tile(surface, val, x, y, color, font):
    rect = pygame.Rect(x, y, TILE_W, TILE_H)
    pygame.draw.rect(surface, color, rect, border_radius=8)
    pygame.draw.rect(surface, WHITE, rect, 2, border_radius=8)
    txt = font.render(str(val), True, BLACK)
    surface.blit(txt, txt.get_rect(center=rect.center))


# Left panel buttons (algorithms)
_bx, _bw, _bh, _gap = 18, 154, 32, 10
_by = 86
bfs_btn   = Button(_bx, _by,                  _bw, _bh, "BFS")
dfs_btn   = Button(_bx, _by +   (_bh + _gap), _bw, _bh, "DFS")
astar_btn = Button(_bx, _by + 2*(_bh + _gap), _bw, _bh, "A*")
dc_btn    = Button(_bx, _by + 3*(_bh + _gap), _bw, _bh, "D&C")
reset_btn = Button(_bx, _by + 4*(_bh + _gap), _bw, _bh, "Reset")
new_btn   = Button(_bx, _by + 5*(_bh + _gap), _bw, _bh, "New Game")
fast_btn  = Button(_bx, _by + 6*(_bh + _gap), _bw, _bh, "Fastest")
hint_btn  = Button(_bx, _by + 7*(_bh + _gap), _bw, _bh, "Hint")


def _draw_vertical_gradient(surface, top_color, bottom_color):
    width, height = surface.get_size()
    for y in range(height):
        t = y / max(1, height - 1)
        r = int(top_color[0] * (1 - t) + bottom_color[0] * t)
        g = int(top_color[1] * (1 - t) + bottom_color[1] * t)
        b = int(top_color[2] * (1 - t) + bottom_color[2] * t)
        pygame.draw.line(surface, (r, g, b), (0, y), (width, y))


def draw(surface, state, puzzle, font, font_small, status_text="", hint_text=""):
    _draw_vertical_gradient(surface, BG_TOP, BG_BOTTOM)
    n, k = puzzle.size, SWITCH_SIZE
    left_x = BOARD_CX - TRACK_STRAIGHT_W // 2
    right_x = BOARD_CX + TRACK_STRAIGHT_W // 2
    mid_y = (TRACK_TOP_Y + TRACK_BOTTOM_Y) // 2
    curve_r = (TRACK_BOTTOM_Y - TRACK_TOP_Y) // 2

    left_panel = pygame.Rect(0, 0, LEFT_W, WIN_H)
    right_panel = pygame.Rect(LEFT_W + BOARD_W, 0, LOG_W, WIN_H)
    pygame.draw.rect(surface, PANEL_BG, left_panel)
    pygame.draw.rect(surface, PANEL_BG, right_panel)

    # Left panel divider
    pygame.draw.line(surface, GREY, (LEFT_W, 0), (LEFT_W, WIN_H), 1)
    pygame.draw.line(surface, GREY, (LEFT_W + BOARD_W, 0), (LEFT_W + BOARD_W, WIN_H), 1)

    surface.blit(font.render("Top Spin", True, WHITE), (18, 14))
    surface.blit(font_small.render("Solvers", True, GREY), (18, 60))

    bfs_btn.draw(surface, font_small)
    dfs_btn.draw(surface, font_small)
    astar_btn.draw(surface, font_small)
    dc_btn.draw(surface, font_small)
    reset_btn.draw(surface, font_small)
    new_btn.draw(surface, font_small)
    fast_btn.draw(surface, font_small)
    hint_btn.draw(surface, font_small)

    # Stadium track outline: top/bottom straights + side curves.
    outer_r = curve_r + TILE_H // 2 + 8
    inner_r = max(10, curve_r - TILE_H // 2 - 8)

    pygame.draw.line(surface, TRACK_EDGE, (left_x, TRACK_TOP_Y - TILE_H // 2 - 8), (right_x, TRACK_TOP_Y - TILE_H // 2 - 8), 2)
    pygame.draw.line(surface, TRACK_EDGE, (left_x, TRACK_BOTTOM_Y + TILE_H // 2 + 8), (right_x, TRACK_BOTTOM_Y + TILE_H // 2 + 8), 2)
    pygame.draw.line(surface, (27, 72, 99), (left_x, TRACK_TOP_Y + TILE_H // 2 + 8), (right_x, TRACK_TOP_Y + TILE_H // 2 + 8), 2)
    pygame.draw.line(surface, (27, 72, 99), (left_x, TRACK_BOTTOM_Y - TILE_H // 2 - 8), (right_x, TRACK_BOTTOM_Y - TILE_H // 2 - 8), 2)

    right_outer = pygame.Rect(right_x - outer_r, mid_y - outer_r, 2 * outer_r, 2 * outer_r)
    left_outer = pygame.Rect(left_x - outer_r, mid_y - outer_r, 2 * outer_r, 2 * outer_r)
    right_inner = pygame.Rect(right_x - inner_r, mid_y - inner_r, 2 * inner_r, 2 * inner_r)
    left_inner = pygame.Rect(left_x - inner_r, mid_y - inner_r, 2 * inner_r, 2 * inner_r)
    pygame.draw.arc(surface, TRACK_EDGE, right_outer, -1.57079632679, 1.57079632679, 2)
    pygame.draw.arc(surface, TRACK_EDGE, left_outer, 1.57079632679, 4.71238898038, 2)
    pygame.draw.arc(surface, (27, 72, 99), right_inner, -1.57079632679, 1.57079632679, 2)
    pygame.draw.arc(surface, (27, 72, 99), left_inner, 1.57079632679, 4.71238898038, 2)

    # Switch zone highlight over the first k slots.
    yline = TRACK_TOP_Y + SWITCH_LINE_DY
    slots = tile_positions(n, k)
    if slots:
        s0x, s0y = slots[0]
        skx, sky = slots[min(k - 1, len(slots) - 1)]
        yline = min(s0y, sky) + SWITCH_LINE_DY
        left_center = s0x + TILE_W // 2
        right_center = skx + TILE_W // 2
        half_span = max(16, abs(right_center - left_center) // 2 + 12)
        # Subtle glow behind the main switch line for readability.
        pygame.draw.line(
            surface,
            (174, 129, 31),
            (BOARD_CX - half_span, yline),
            (BOARD_CX + half_span, yline),
            10,
        )
        pygame.draw.line(
            surface,
            TILE_SWITCH,
            (BOARD_CX - half_span, yline),
            (BOARD_CX + half_span, yline),
            6,
        )

    lbl = font_small.render("SWITCH ZONE", True, TILE_SWITCH)
    surface.blit(lbl, lbl.get_rect(center=(BOARD_CX, yline + SWITCH_LABEL_DY)))

    for i, (x, y) in enumerate(slots):
        draw_tile(surface, state[i], x, y, TILE_SWITCH if i < k else TILE, font)

    hint = font_small.render("LEFT/RIGHT rotate    SPACE switch", True, GREY)
    surface.blit(hint, hint.get_rect(center=(BOARD_CX, WIN_H - 30)))

    if status_text:
        status = font_small.render(status_text, True, STATUS_OK)
        surface.blit(status, (LEFT_W + 10, 15))

    if hint_text:
        hint_line = font_small.render(f"Hint: {hint_text}", True, TILE_SWITCH)
        surface.blit(hint_line, (LEFT_W + 10, 35))

    # Right log panel
    surface.blit(font.render("Log", True, WHITE), (LEFT_W + BOARD_W + 14, 10))
    for i, (_, action) in enumerate(reversed(list(puzzle.log.items()))):
        if 30 + i * 20 > WIN_H - 10:
            break
        surface.blit(font_small.render(f"{len(puzzle.log) - i}. {action}", True, GREY),
                     (LEFT_W + BOARD_W + 10, 30 + i * 20))
