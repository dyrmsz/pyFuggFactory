# parts.py
# This file's one job: find images in the parts/ folders and load them into pygame.
#
# How to add a new part:
#   1. Save your image as a .png file (with a transparent background)
#   2. Put it in the right folder, e.g. parts/heads/my_new_head.png
#   3. Restart the game -- it will appear automatically!

import os
import pygame


# These colours show up as placeholders when a real image is missing.
# Each category gets its own soft pastel colour so you can tell them apart at a glance.
PLACEHOLDER_COLORS = {
    "bodies": (255, 200, 200),   # soft red
    "heads":  (200, 220, 255),   # soft blue
    "eyes":   (255, 255, 190),   # soft yellow
    "mouths": (200, 255, 200),   # soft green
    "ears":   (255, 220, 170),   # soft orange
    "arms":   (220, 200, 255),   # soft purple
    "legs":   (190, 255, 240),   # soft teal
}

# The folder that contains all the part sub-folders.
# It sits right next to this file, so we find it relative to our own location.
PARTS_FOLDER = os.path.join(os.path.dirname(__file__), "parts")


def get_part_names(category):
    """
    Look inside parts/<category>/ and return a list of part names.

    A "name" is just the filename without the .png extension.
    Example: parts/heads/round_head.png  ->  "round_head"

    If the folder is empty or doesn't exist, returns ["(no parts yet)"]
    so the game always has something to show.
    """
    folder = os.path.join(PARTS_FOLDER, category)

    # If the folder doesn't exist at all, just say so.
    if not os.path.isdir(folder):
        return ["(no parts yet)"]

    # os.listdir gives us every file in the folder.
    # We keep only the ones that end in .png (case-insensitive).
    all_files = os.listdir(folder)
    png_files = [f for f in all_files if f.lower().endswith(".png")]

    # Sort them so the order is consistent every time.
    png_files.sort()

    if len(png_files) == 0:
        return ["(no parts yet)"]

    # Strip the .png extension to get the display names.
    names = [os.path.splitext(f)[0] for f in png_files]
    return names


def make_placeholder(width, height, category, name):
    """
    Create a simple coloured rectangle to use when a real image is missing.

    This means the game keeps running even if a folder is empty or an image
    file is broken -- you just see a coloured box instead of crashing.
    """
    # Pick the colour for this category, or grey if we don't recognise it.
    color = PLACEHOLDER_COLORS.get(category, (200, 200, 200))

    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    surface.fill(color)

    # Draw a dashed border so it's obviously a placeholder and not real art.
    border_color = (150, 150, 150)
    dash_length = 8
    gap_length = 5

    # Top and bottom edges
    for x in range(0, width, dash_length + gap_length):
        end_x = min(x + dash_length, width)
        pygame.draw.line(surface, border_color, (x, 0), (end_x, 0), 2)
        pygame.draw.line(surface, border_color, (x, height - 1), (end_x, height - 1), 2)

    # Left and right edges
    for y in range(0, height, dash_length + gap_length):
        end_y = min(y + dash_length, height)
        pygame.draw.line(surface, border_color, (0, y), (0, end_y), 2)
        pygame.draw.line(surface, border_color, (width - 1, y), (width - 1, end_y), 2)

    # Write the category name in the middle so you know what should go here.
    font = pygame.font.SysFont(None, 20)
    label = font.render(category, True, (100, 100, 100))
    label_rect = label.get_rect(center=(width // 2, height // 2 - 10))
    surface.blit(label, label_rect)

    # Write "[missing]" underneath
    small_font = pygame.font.SysFont(None, 16)
    missing_label = small_font.render("[missing]", True, (140, 140, 140))
    missing_rect = missing_label.get_rect(center=(width // 2, height // 2 + 10))
    surface.blit(missing_label, missing_rect)

    return surface


def load_image(category, name, target_width, target_height):
    """
    Load one PNG image and scale it to exactly (target_width, target_height).

    If anything goes wrong (file missing, bad format, etc.), we return a
    placeholder instead of crashing. The game should always keep running!
    """
    # Build the full path to the file.
    file_path = os.path.join(PARTS_FOLDER, category, name + ".png")

    try:
        # pygame.image.load reads the file from disk.
        raw_image = pygame.image.load(file_path)

        # convert_alpha() makes transparency work correctly when drawing.
        raw_image = raw_image.convert_alpha()

        # Scale it to the exact size we want.
        # smoothscale looks nicer than plain scale -- it blends pixels together.
        scaled_image = pygame.transform.smoothscale(raw_image, (target_width, target_height))
        return scaled_image

    except Exception:
        # Something went wrong -- maybe the file doesn't exist, or it's corrupt.
        # Instead of crashing, return a placeholder so the game keeps going.
        return make_placeholder(target_width, target_height, category, name)


def load_all_parts(layout):
    """
    Load every image for every category all at once, at startup.

    Returns a dict like:
        {
            "heads":  [<Surface>, <Surface>, ...],
            "bodies": [<Surface>, ...],
            ...
        }

    We load everything upfront so the game never has to read from disk
    while it's running -- that keeps things smooth.
    """
    all_parts = {}

    for category, info in layout.items():
        # Find out what PNG files exist for this category.
        names = get_part_names(category)

        # Load each one, scaled to the size defined in the layout.
        images = []
        for name in names:
            if name == "(no parts yet)":
                # Show a placeholder for this slot.
                img = make_placeholder(info["w"], info["h"], category, name)
            else:
                img = load_image(category, name, info["w"], info["h"])
            images.append(img)

        all_parts[category] = images

    return all_parts
