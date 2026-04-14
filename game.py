# game.py
# This file runs the game.
# It sets up the window, loads all the images, and then loops forever
# (well, until you press ESC or close the window).
#
# The game loop works like this every single frame:
#   1. Check if any keys were pressed  (handle_events)
#   2. Draw everything onto the screen  (draw_frame)
#   3. Show the screen to the player    (pygame.display.flip)
#   Repeat from step 1, 60 times per second.

import pygame
import datetime
import os

import parts
import fuggler
import ui

# ── Window settings ──────────────────────────────────────────────────────────
# Change these numbers to resize the window.
WINDOW_WIDTH  = 860
WINDOW_HEIGHT = 640
WINDOW_TITLE  = "pyFuggFactory"

# How many times per second the screen refreshes.
# 60 is smooth; 30 is acceptable; lower feels choppy.
FRAMES_PER_SECOND = 60

# How long the "Saved!" flash message stays on screen (in frames).
# At 60 FPS, 90 frames = 1.5 seconds.
SAVE_FLASH_DURATION = 90


def save_screenshot(screen):
    """
    Save the current screen as a PNG image file.

    The filename includes the current date and time so you never
    accidentally overwrite an old screenshot.

    Example filename: screenshot_2026_04_14_15_30_22.png
    """
    # datetime.now() gives us the current date and time.
    now = datetime.datetime.now()

    # strftime() formats the date/time as a string.
    # %Y = year, %m = month, %d = day, %H = hour, %M = minute, %S = second
    timestamp = now.strftime("%Y_%m_%d_%H_%M_%S")
    filename  = f"screenshot_{timestamp}.png"

    # Save the screenshot in the same folder as this file.
    save_path = os.path.join(os.path.dirname(__file__), filename)

    pygame.image.save(screen, save_path)
    print(f"Screenshot saved: {filename}")


def handle_events(fuggler_state, selected_idx, part_counts):
    """
    Check for keyboard presses and update the game state.

    Returns four things:
        fuggler_state  -- the (possibly updated) fuggler dict
        selected_idx   -- the (possibly updated) selected row index
        running        -- False if the player wants to quit, True otherwise
        save_requested -- True if the player pressed S, False otherwise
    """
    running        = True
    save_requested = False

    # The number of rows in the selector panel.
    num_categories = len(fuggler.CATEGORIES_ORDER)

    # pygame.event.get() collects everything that happened since last frame.
    for event in pygame.event.get():

        # The player clicked the X button on the window.
        if event.type == pygame.QUIT:
            running = False

        # A key was pressed.
        elif event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                # ESC quits the game.
                running = False

            elif event.key == pygame.K_UP:
                # Move the selector highlight UP one row.
                # max() stops us going above row 0 (the top).
                selected_idx = max(0, selected_idx - 1)

            elif event.key == pygame.K_DOWN:
                # Move the selector highlight DOWN one row.
                # min() stops us going below the last row.
                selected_idx = min(num_categories - 1, selected_idx + 1)

            elif event.key == pygame.K_LEFT:
                # Go to the PREVIOUS option for the selected category.
                category = fuggler.CATEGORIES_ORDER[selected_idx]
                fuggler.cycle_part(fuggler_state, category, -1, part_counts)

            elif event.key == pygame.K_RIGHT:
                # Go to the NEXT option for the selected category.
                category = fuggler.CATEGORIES_ORDER[selected_idx]
                fuggler.cycle_part(fuggler_state, category, +1, part_counts)

            elif event.key == pygame.K_s:
                # S key: request a screenshot.
                save_requested = True

    return fuggler_state, selected_idx, running, save_requested


def draw_frame(screen, fuggler_state, all_parts, part_names, selected_idx, save_flash_timer):
    """
    Draw everything for one frame.

    The order matters:
      1. Fill the background (covers whatever was drawn last frame)
      2. Draw the fuggler in the canvas area
      3. Draw the selector panel on top (covers the left edge of the canvas)
      4. Draw the title bar and help bar
      5. Draw the "Saved!" flash if active
    """
    # 1. Fill the whole screen with the background colour.
    screen.fill(ui.COLOR_BACKGROUND)

    # 2. Draw the assembled fuggler.
    fuggler.draw_fuggler(screen, fuggler_state, all_parts)

    # 3. Draw the selector panel (left side).
    ui.draw_all_selectors(screen, fuggler_state, part_names, selected_idx)

    # 4. Title and help bars.
    ui.draw_title(screen)
    ui.draw_help_text(screen)

    # 5. "Saved!" flash overlay (only visible if timer > 0).
    ui.draw_save_flash(screen, save_flash_timer)

    # Show everything we just drew to the player.
    # (pygame draws to a hidden surface first, then swaps it in -- this prevents flickering.)
    pygame.display.flip()


def run():
    """
    Start and run the game.

    This is the function called by main.py.
    Everything starts here.
    """
    # ── Start pygame ──────────────────────────────────────────────────────────
    pygame.init()

    # Create the window.
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption(WINDOW_TITLE)

    # Control how fast the game runs (frames per second).
    clock = pygame.time.Clock()

    # ── Load all the part images from disk ────────────────────────────────────
    # This happens once at startup. We load all images into memory so the
    # game never has to read from the hard drive while it's running.
    print("Loading fuggler parts...")
    all_parts = parts.load_all_parts(fuggler.LAYOUT)

    # Also keep a dict of just the part names (strings) for the UI labels.
    part_names = {}
    part_counts = {}
    for category in fuggler.LAYOUT:
        names = parts.get_part_names(category)
        part_names[category]  = names
        part_counts[category] = len(names)

    print("Parts loaded! Starting game.")

    # ── Set up the initial game state ─────────────────────────────────────────
    fuggler_state = fuggler.make_new_fuggler()
    selected_idx  = 0      # which row in the selector panel is highlighted
    save_flash_timer = 0   # counts down when "Saved!" message is showing

    # ── Game loop ─────────────────────────────────────────────────────────────
    # This loop runs over and over, 60 times per second, until the player quits.
    running = True
    while running:

        # Step 1: Handle keyboard presses and window events.
        fuggler_state, selected_idx, running, save_requested = handle_events(
            fuggler_state, selected_idx, part_counts
        )

        # Step 2: If the player pressed S, save a screenshot.
        if save_requested:
            draw_frame(screen, fuggler_state, all_parts, part_names, selected_idx, save_flash_timer)
            save_screenshot(screen)
            save_flash_timer = SAVE_FLASH_DURATION  # start the flash countdown

        # Step 3: Tick the "Saved!" timer down by one each frame.
        if save_flash_timer > 0:
            save_flash_timer -= 1

        # Step 4: Draw everything.
        draw_frame(screen, fuggler_state, all_parts, part_names, selected_idx, save_flash_timer)

        # Step 5: Wait until it's time for the next frame.
        # This keeps the game running at exactly FRAMES_PER_SECOND.
        clock.tick(FRAMES_PER_SECOND)

    # ── Clean up ──────────────────────────────────────────────────────────────
    pygame.quit()
    print("Thanks for playing pyFuggFactory!")
