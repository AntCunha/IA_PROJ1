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
BTN_ACTIVE  = (14, 130, 120)
BTN_ACTIVE_BORDER = (80, 220, 200)
TRACK_EDGE  = (95, 152, 184)
STATUS_OK   = (191, 242, 196)

TILE_W, TILE_H = 46, 46
LEFT_W         = 200
BOARD_W        = 820
LOG_W          = 220
WIN_W, WIN_H   = LEFT_W + BOARD_W + LOG_W, 740
BOARD_CX       = LEFT_W + BOARD_W // 2
BOARD_CY       = WIN_H // 2 + 10
TRACK_STRAIGHT_W = 380
TRACK_TOP_Y      = BOARD_CY - 170
TRACK_BOTTOM_Y   = BOARD_CY + 170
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

    def draw(self, surface, font, y_offset: int = 0, active: bool = False):
        rect = self.rect.move(0, -y_offset)
        if active:
            color = BTN_ACTIVE
            border = BTN_ACTIVE_BORDER
        else:
            color = BTN_HOVER if rect.collidepoint(pygame.mouse.get_pos()) else BTN_BG
            border = BTN_BORDER
        shadow = rect.move(0, 2)
        pygame.draw.rect(surface, (8, 21, 30), shadow, border_radius=8)
        pygame.draw.rect(surface, color, rect, border_radius=6)
        pygame.draw.rect(surface, border, rect, 1, border_radius=6)
        txt = font.render(self.label, True, WHITE)
        surface.blit(txt, txt.get_rect(center=rect.center))

    def is_clicked(self, event, y_offset: int = 0):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.move(0, -y_offset).collidepoint(event.pos)
        )


def draw_tile(surface, val, x, y, color, font):
    rect = pygame.Rect(x, y, TILE_W, TILE_H)
    pygame.draw.rect(surface, color, rect, border_radius=8)
    pygame.draw.rect(surface, WHITE, rect, 2, border_radius=8)
    txt = font.render(str(val), True, BLACK)
    surface.blit(txt, txt.get_rect(center=rect.center))


# Heuristic selector — fixed row, not scrollable
HEURISTIC_KEYS = ["combined_score", "h_gaps", "h_missorted", "h_inversions"]
HEURISTIC_LABELS = ["comb", "gaps", "miss", "inv"]
_hx, _hy, _hw, _hh, _hgap = 18, 56, 30, 24, 4
heuristic_btns = [
    Button(_hx + i * (_hw + _hgap), _hy, _hw, _hh, HEURISTIC_LABELS[i])
    for i in range(len(HEURISTIC_KEYS))
]

# Left panel buttons (algorithms)
_bx, _bw, _bh, _gap = 18, 164, 32, 10
_by = 124
bfs_btn   = Button(_bx, _by,                  _bw, _bh, "BFS")
dfs_btn   = Button(_bx, _by +   (_bh + _gap), _bw, _bh, "DFS")
ids_btn   = Button(_bx, _by + 2*(_bh + _gap), _bw, _bh, "IDS")
ucs_btn   = Button(_bx, _by + 3*(_bh + _gap), _bw, _bh, "UCS")
greedy_btn = Button(_bx, _by + 4*(_bh + _gap), _bw, _bh, "Greedy")
astar_btn = Button(_bx, _by + 5*(_bh + _gap), _bw, _bh, "A*")
wastar_btn = Button(_bx, _by + 6*(_bh + _gap), _bw, _bh, "W-A*")
dc_btn    = Button(_bx, _by + 7*(_bh + _gap), _bw, _bh, "D&C")
fast_btn  = Button(_bx,      _by + 8*(_bh + _gap), 78, _bh, "Best")
fastest_btn = Button(_bx + 86, _by + 8*(_bh + _gap), 78, _bh, "Fastest")
hint_btn  = Button(_bx, _by + 9*(_bh + _gap), _bw, _bh, "Hint")
new_btn   = Button(_bx, _by + 10*(_bh + _gap), _bw, _bh, "New Game")
reset_btn = Button(_bx, _by + 11*(_bh + _gap), _bw, _bh, "Reset")
size_minus_btn = Button(_bx, _by + 12*(_bh + _gap), 72, _bh, "Size -")
size_plus_btn  = Button(_bx + 82, _by + 12*(_bh + _gap), 72, _bh, "Size +")

ALGO_BUTTONS = [
    bfs_btn,
    dfs_btn,
    ids_btn,
    ucs_btn,
    greedy_btn,
    astar_btn,
    wastar_btn,
    dc_btn,
    fast_btn,
    fastest_btn,
    hint_btn,
    new_btn,
    reset_btn,
    size_minus_btn,
    size_plus_btn,
]


def algo_scroll_max() -> int:
    visible_bottom = WIN_H - 18
    content_bottom = ALGO_BUTTONS[-1].rect.bottom + 18
    return max(0, content_bottom - visible_bottom)


def _draw_vertical_gradient(surface, top_color, bottom_color):
    width, height = surface.get_size()
    for y in range(height):
        t = y / max(1, height - 1)
        r = int(top_color[0] * (1 - t) + bottom_color[0] * t)
        g = int(top_color[1] * (1 - t) + bottom_color[1] * t)
        b = int(top_color[2] * (1 - t) + bottom_color[2] * t)
        pygame.draw.line(surface, (r, g, b), (0, y), (width, y))


def draw(
    surface,
    state,
    puzzle,
    font,
    font_small,
    status_text="",
    hint_text="",
    current_size: int | None = None,
    recommended_max_size: int | None = None,
    algo_scroll: int = 0,
    active_heuristic: str = "combined_score",
    puzzle_solved: bool = False,
):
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

    surface.blit(font.render("Top Spin", True, WHITE), (18, 12))
    surface.blit(font_small.render("Heuristic:", True, GREY), (18, 42))
    for i, btn in enumerate(heuristic_btns):
        btn.draw(surface, font_small, active=HEURISTIC_KEYS[i] == active_heuristic)
    surface.blit(font_small.render("affects Greedy · A* · W-A*", True, (70, 100, 120)), (18, 84))
    surface.blit(font_small.render("Solvers", True, GREY), (18, 106))

    bfs_btn.draw(surface, font_small, algo_scroll)
    dfs_btn.draw(surface, font_small, algo_scroll)
    ids_btn.draw(surface, font_small, algo_scroll)
    ucs_btn.draw(surface, font_small, algo_scroll)
    greedy_btn.draw(surface, font_small, algo_scroll)
    astar_btn.draw(surface, font_small, algo_scroll)
    wastar_btn.draw(surface, font_small, algo_scroll)
    dc_btn.draw(surface, font_small, algo_scroll)
    fast_btn.draw(surface, font_small, algo_scroll)
    fastest_btn.draw(surface, font_small, algo_scroll)
    hint_btn.draw(surface, font_small, algo_scroll)
    new_btn.draw(surface, font_small, algo_scroll)
    reset_btn.draw(surface, font_small, algo_scroll)
    size_minus_btn.draw(surface, font_small, algo_scroll)
    size_plus_btn.draw(surface, font_small, algo_scroll)

    if current_size is not None:
        size_msg = f"Size: {current_size}"
        if recommended_max_size is not None:
            size_msg += f" (max rec. {recommended_max_size})"
        surface.blit(font_small.render(size_msg, True, GREY), (18, WIN_H - 36))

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
    surface.blit(hint, hint.get_rect(center=(BOARD_CX, WIN_H - 40)))
    size_hint = font_small.render("1..2 = quick new size (10,20)", True, GREY)
    surface.blit(size_hint, size_hint.get_rect(center=(BOARD_CX, WIN_H - 20)))

    if status_text:
        status = font_small.render(status_text, True, STATUS_OK)
        surface.blit(status, (LEFT_W + 10, 15))

    if hint_text:
        hint_line = font_small.render(f"Hint: {hint_text}", True, TILE_SWITCH)
        surface.blit(hint_line, (LEFT_W + 10, 35))

    if puzzle_solved:
        overlay = pygame.Surface((BOARD_W, WIN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100))
        surface.blit(overlay, (LEFT_W, 0))
        font_big = pygame.font.SysFont("arial", 52, bold=True)
        solved_txt = font_big.render("SOLVED!", True, (80, 255, 180))
        surface.blit(solved_txt, solved_txt.get_rect(center=(BOARD_CX, BOARD_CY)))

    # Right log panel
    surface.blit(font.render("Log", True, WHITE), (LEFT_W + BOARD_W + 14, 10))
    for i, (_, action) in enumerate(reversed(list(puzzle.log.items()))):
        if 30 + i * 20 > WIN_H - 10:
            break
        surface.blit(font_small.render(f"{len(puzzle.log) - i}. {action}", True, GREY),
                     (LEFT_W + BOARD_W + 10, 30 + i * 20))
