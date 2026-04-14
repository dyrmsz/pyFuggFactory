# fuggler.py
# This file knows two things:
#   1. Where each body part goes on screen (LAYOUT)
#   2. Which option is currently chosen for each part (the fuggler dict)
#
# LAYOUT is the most important thing to tweak if you want to rearrange your fuggler!
# Change the x and y numbers to move parts around.
# Change w and h to make parts bigger or smaller.


# LAYOUT tells the game where to draw each part and how big to make it.
#
#   x      = how far from the LEFT edge of the window (in pixels)
#   y      = how far from the TOP  edge of the window (in pixels)
#   w      = width  of the image (in pixels)
#   h      = height of the image (in pixels)
#   order  = drawing order -- LOWER numbers are drawn FIRST (appear underneath)
#
# Think of "order" like stacking paper cutouts on a table.
# The body (order 0) goes down first, then everything else on top.
#
# Try changing x/y values and restarting to see parts move around!

LAYOUT = {
    "bodies": {"x": 300, "y": 160, "w": 260, "h": 340, "order": 0},
    "legs":   {"x": 320, "y": 465, "w": 220, "h": 110, "order": 1},
    "arms":   {"x": 205, "y": 265, "w": 300, "h":  75, "order": 2},
    "heads":  {"x": 330, "y":  65, "w": 200, "h": 185, "order": 3},
    "ears":   {"x": 290, "y":  70, "w": 280, "h":  95, "order": 4},
    "mouths": {"x": 370, "y": 195, "w": 120, "h":  55, "order": 5},
    "eyes":   {"x": 335, "y": 148, "w": 190, "h":  55, "order": 6},
}

# This is the order categories are listed in the selector panel on the left.
# Change this list if you want a different order in the menu.
CATEGORIES_ORDER = ["bodies", "heads", "ears", "eyes", "mouths", "arms", "legs"]


def make_new_fuggler():
    """
    Create a brand-new fuggler with every part set to option 0 (the first one).

    A "fuggler" is just a plain dictionary that maps each category to an index.
    The index tells us which image from that category's list is currently selected.

    Example result:
        {"bodies": 0, "heads": 0, "eyes": 0, "mouths": 0, "ears": 0, "arms": 0, "legs": 0}
    """
    fuggler = {}
    for category in LAYOUT:
        fuggler[category] = 0  # start at the first option
    return fuggler


def cycle_part(fuggler, category, direction, part_counts):
    """
    Move the selected part for one category forward or backward.

    direction should be +1 (go to next) or -1 (go to previous).

    We use the % operator (called "modulo") to wrap around.
    Modulo is like a clock: after 12 comes 1 again, not 13.
    So if we have 3 options and we go past the last one, we wrap back to 0.

    Example:
        current index = 2, direction = +1, total options = 3
        new index = (2 + 1) % 3 = 0  <-- wraps back to the start!
    """
    total_options = part_counts[category]

    # Don't cycle if there's only one option -- nothing to change.
    if total_options <= 1:
        return fuggler

    current_index = fuggler[category]
    new_index = (current_index + direction) % total_options
    fuggler[category] = new_index
    return fuggler


def get_current_part_name(fuggler, category, part_names):
    """
    Return the display name of whichever part is currently selected.

    part_names is a dict like {"heads": ["round", "square", ...], ...}
    We use the index stored in the fuggler dict to pick the right name.

    Underscores in filenames are turned into spaces for readability:
        "my_cool_head"  ->  "my cool head"
    """
    index = fuggler[category]
    names = part_names[category]

    # Make sure the index is valid (it always should be, but just in case).
    if index >= len(names):
        return "?"

    # Replace underscores with spaces so it looks nice in the UI.
    return names[index].replace("_", " ")


def draw_fuggler(screen, fuggler, all_parts):
    """
    Draw the assembled fuggler onto the screen.

    We draw the parts in order from lowest "order" number to highest.
    This means the body (order 0) goes down first, then legs, arms, head,
    ears, mouth, and finally eyes on top.

    It's like dressing a paper doll -- you put the body first, then the clothes.
    """
    # Build a list of categories sorted by their draw order.
    # sorted() arranges things from smallest to largest.
    # The "key" argument tells sorted() what number to sort by.
    def get_draw_order(category):
        return LAYOUT[category]["order"]

    categories_in_order = sorted(LAYOUT.keys(), key=get_draw_order)

    # Draw each part.
    for category in categories_in_order:
        # Get the list of images for this category.
        images = all_parts[category]

        # Which one is selected?
        index = fuggler[category]

        # Safety check -- make sure the index is valid.
        if index >= len(images):
            index = 0

        image = images[index]

        # Get the position from LAYOUT.
        x = LAYOUT[category]["x"]
        y = LAYOUT[category]["y"]

        # blit() draws one surface onto another at position (x, y).
        screen.blit(image, (x, y))
