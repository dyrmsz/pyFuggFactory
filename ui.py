# ui.py
# This file draws all the buttons, labels, and text that make up the user interface.
# It doesn't know anything about the game logic -- its only job is drawing things.
#
# The selector panel lives on the left side of the screen.
# Each category (body, head, eyes...) gets one row.
# The currently highlighted row is shown with a brighter background.

import pygame
import fuggler as fuggler_module

# ── Colours ──────────────────────────────────────────────────────────────────
# Give colours friendly names so the code reads like English.
# Try changing these to customise the look of the game!

COLOR_BACKGROUND      = (245, 235, 220)   # warm cream -- the main window background
COLOR_PANEL_BG        = (60,  45,  35)    # dark brown -- the selector panel background
COLOR_ROW_NORMAL      = (75,  58,  45)    # slightly lighter brown -- unselected rows
COLOR_ROW_SELECTED    = (180, 130,  60)   # golden amber -- the selected/highlighted row
COLOR_TEXT_BRIGHT     = (255, 245, 230)   # near-white -- text on dark backgrounds
COLOR_TEXT_DIM        = (160, 140, 120)   # muted tan -- less important text
COLOR_ARROW           = (255, 210, 100)   # gold -- the < > arrows
COLOR_ARROW_DIM       = (100,  80,  60)   # dim brown -- arrows when nothing to cycle
COLOR_TITLE_BG        = (40,  28,  18)    # very dark brown -- title bar background
COLOR_TITLE_TEXT      = (255, 200,  80)   # warm gold -- title text
COLOR_HELP_BG         = (40,  28,  18)    # same as title bar
COLOR_HELP_TEXT       = (140, 120,  90)   # muted -- help text at the bottom
COLOR_SAVE_FLASH      = (80, 200, 100)    # green -- "Saved!" flash message
COLOR_DIVIDER         = (95,  72,  50)    # subtle line between rows

# ── Sizes ─────────────────────────────────────────────────────────────────────
PANEL_WIDTH           = 210   # width of the selector panel (pixels)
TITLE_HEIGHT          = 50    # height of the title bar at the top
HELP_HEIGHT           = 30    # height of the help bar at the bottom
ROW_HEIGHT            = 52    # height of each category row in the panel
ROW_PADDING           = 6     # space between rows


def draw_title(screen):
    """
    Draw the game title at the very top of the window.
    """
    screen_width = screen.get_width()

    # Fill the title bar with a dark background.
    title_rect = pygame.Rect(0, 0, screen_width, TITLE_HEIGHT)
    pygame.draw.rect(screen, COLOR_TITLE_BG, title_rect)

    # Draw a subtle bottom border on the title bar.
    pygame.draw.line(screen, COLOR_DIVIDER, (0, TITLE_HEIGHT - 1), (screen_width, TITLE_HEIGHT - 1), 2)

    # Render the title text.
    font = pygame.font.SysFont("Arial", 28, bold=True)
    title_surface = font.render("pyFuggFactory", True, COLOR_TITLE_TEXT)
    title_pos = title_surface.get_rect(center=(screen_width // 2, TITLE_HEIGHT // 2))
    screen.blit(title_surface, title_pos)

    # A little subtitle in smaller text.
    small_font = pygame.font.SysFont("Arial", 13)
    subtitle = small_font.render("Build your fuggler!", True, COLOR_TEXT_DIM)
    subtitle_pos = subtitle.get_rect(midright=(screen_width - 12, TITLE_HEIGHT // 2))
    screen.blit(subtitle, subtitle_pos)


def draw_help_text(screen):
    """
    Draw keyboard instructions along the bottom of the window.
    """
    screen_width  = screen.get_width()
    screen_height = screen.get_height()

    # Fill the help bar background.
    help_rect = pygame.Rect(0, screen_height - HELP_HEIGHT, screen_width, HELP_HEIGHT)
    pygame.draw.rect(screen, COLOR_HELP_BG, help_rect)

    # Draw a subtle top border.
    pygame.draw.line(screen, COLOR_DIVIDER,
                     (0, screen_height - HELP_HEIGHT),
                     (screen_width, screen_height - HELP_HEIGHT), 1)

    # The hint text.
    font = pygame.font.SysFont("Arial", 13)
    hint = "UP / DOWN: choose part      LEFT / RIGHT: change option      S: save screenshot      ESC: quit"
    hint_surface = font.render(hint, True, COLOR_HELP_TEXT)
    hint_pos = hint_surface.get_rect(center=(screen_width // 2, screen_height - HELP_HEIGHT // 2))
    screen.blit(hint_surface, hint_pos)


def draw_selector_row(screen, category, display_name, row_y, is_selected, has_multiple):
    """
    Draw one row in the selector panel for a single category.

    Shows:  < display_name >
    The arrows are dimmed if has_multiple is False (only one option, nothing to cycle).

    Arguments:
        screen       -- the pygame window to draw on
        category     -- e.g. "heads" (used as the row label)
        display_name -- the name of the currently chosen part, e.g. "round head"
        row_y        -- the y position (pixels from top) where this row starts
        is_selected  -- True if this is the currently highlighted row
        has_multiple -- True if there is more than one option to cycle through
    """
    row_rect = pygame.Rect(0, row_y, PANEL_WIDTH, ROW_HEIGHT)

    # Background colour depends on whether this row is selected.
    bg_color = COLOR_ROW_SELECTED if is_selected else COLOR_ROW_NORMAL
    pygame.draw.rect(screen, bg_color, row_rect)

    # Subtle divider line at the bottom of the row.
    pygame.draw.line(screen, COLOR_DIVIDER,
                     (0, row_y + ROW_HEIGHT - 1),
                     (PANEL_WIDTH, row_y + ROW_HEIGHT - 1), 1)

    center_x = PANEL_WIDTH // 2
    center_y = row_y + ROW_HEIGHT // 2

    # ── Category label (small, above the part name) ──
    label_font = pygame.font.SysFont("Arial", 11, bold=True)
    label_color = COLOR_TEXT_BRIGHT if is_selected else COLOR_TEXT_DIM
    label_text  = category.upper()
    label_surf  = label_font.render(label_text, True, label_color)
    label_pos   = label_surf.get_rect(center=(center_x, center_y - 12))
    screen.blit(label_surf, label_pos)

    # ── Part name ──
    name_font  = pygame.font.SysFont("Arial", 14, bold=is_selected)
    name_color = COLOR_TEXT_BRIGHT if is_selected else COLOR_TEXT_DIM
    # Truncate long names so they fit in the panel.
    short_name = display_name if len(display_name) <= 16 else display_name[:15] + "…"
    name_surf  = name_font.render(short_name, True, name_color)
    name_pos   = name_surf.get_rect(center=(center_x, center_y + 6))
    screen.blit(name_surf, name_pos)

    # ── Arrows ──
    # Show < and > to hint that you can cycle with LEFT / RIGHT keys.
    # Dim them when there's nothing to cycle.
    arrow_color = COLOR_ARROW if (is_selected and has_multiple) else COLOR_ARROW_DIM
    arrow_font  = pygame.font.SysFont("Arial", 18, bold=True)

    left_arrow  = arrow_font.render("<", True, arrow_color)
    right_arrow = arrow_font.render(">", True, arrow_color)

    screen.blit(left_arrow,  left_arrow.get_rect(midleft=(6, center_y + 4)))
    screen.blit(right_arrow, right_arrow.get_rect(midright=(PANEL_WIDTH - 6, center_y + 4)))


def draw_all_selectors(screen, fuggler, part_names, selected_idx):
    """
    Draw the full selector panel -- one row per category.

    Arguments:
        screen       -- the pygame window
        fuggler      -- the dict of current selections, e.g. {"heads": 1, "bodies": 0, ...}
        part_names   -- dict of name lists, e.g. {"heads": ["round", "big"], ...}
        selected_idx -- which row index is currently highlighted (0 = top row)
    """
    # Fill the panel background.
    panel_height = screen.get_height() - TITLE_HEIGHT - HELP_HEIGHT
    panel_rect = pygame.Rect(0, TITLE_HEIGHT, PANEL_WIDTH, panel_height)
    pygame.draw.rect(screen, COLOR_PANEL_BG, panel_rect)

    # Draw a vertical divider between the panel and the canvas area.
    pygame.draw.line(screen, COLOR_DIVIDER,
                     (PANEL_WIDTH, TITLE_HEIGHT),
                     (PANEL_WIDTH, screen.get_height() - HELP_HEIGHT), 2)

    # Draw each category row.
    for i, category in enumerate(fuggler_module.CATEGORIES_ORDER):
        row_y = TITLE_HEIGHT + ROW_PADDING + i * (ROW_HEIGHT + ROW_PADDING)

        # Work out the display name for the currently chosen part.
        display_name = fuggler_module.get_current_part_name(fuggler, category, part_names)

        # Does this category have more than one option?
        has_multiple = len(part_names[category]) > 1

        draw_selector_row(
            screen,
            category,
            display_name,
            row_y,
            is_selected=(i == selected_idx),
            has_multiple=has_multiple,
        )


def draw_save_flash(screen, timer):
    """
    Show a brief "Saved!" message overlaid on the screen.

    timer counts down from a positive number to 0.
    When timer is 0 or less, nothing is drawn.
    The message fades out as the timer gets smaller.
    """
    if timer <= 0:
        return

    # The maximum timer value we use (set in game.py).
    MAX_TIMER = 90

    # Fade: full opacity when timer is high, transparent when it's almost done.
    # max() stops it going below 0; min() stops it going above 255.
    alpha = max(0, min(255, int(255 * (timer / MAX_TIMER))))

    font = pygame.font.SysFont("Arial", 36, bold=True)
    text_surf = font.render("Saved!", True, COLOR_SAVE_FLASH)
    text_surf.set_alpha(alpha)

    pos = text_surf.get_rect(center=(screen.get_width() // 2, screen.get_height() // 2))
    screen.blit(text_surf, pos)
