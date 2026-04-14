# generate_starter_images.py
# ──────────────────────────────────────────────────────────────
# Run this script ONCE to create some simple starter images.
# It uses basic shapes (circles, rectangles, ovals) to build a
# couple of "starter fugglers" so the game has something to show
# right away, before you add your own real images.
#
# Run it like this:
#   python generate_starter_images.py
#
# After it finishes, run the game normally:
#   python main.py
#
# You can replace these starter images any time by putting your
# own PNG files in the parts/ subfolders.
# ──────────────────────────────────────────────────────────────

import os
import pygame
import math

# We need pygame to draw shapes and save PNG files.
pygame.init()

# The parts folder lives right next to this script.
PARTS_FOLDER = os.path.join(os.path.dirname(__file__), "parts")


# ── Helper: save a surface as a PNG ──────────────────────────────────────────

def save_image(surface, category, filename):
    """Save a pygame Surface to parts/<category>/<filename>.png"""
    folder = os.path.join(PARTS_FOLDER, category)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, filename + ".png")
    pygame.image.save(surface, path)
    print(f"  Saved: parts/{category}/{filename}.png")


# ── Helper: create a transparent canvas ──────────────────────────────────────

def blank(width, height):
    """Create an empty transparent surface to draw on."""
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    surface.fill((0, 0, 0, 0))  # fully transparent
    return surface


# ── Body images ───────────────────────────────────────────────────────────────

def make_body_chubby():
    """A round, chubby body -- like a little stuffed bear."""
    s = blank(260, 340)

    # Main body: a big warm-coloured oval.
    body_color  = (210, 160, 120)   # warm tan
    belly_color = (235, 200, 170)   # lighter belly patch

    # Draw the main oval body.
    pygame.draw.ellipse(s, body_color, (20, 30, 220, 290))

    # Draw a lighter oval for the belly.
    pygame.draw.ellipse(s, belly_color, (60, 100, 140, 180))

    # Tiny button in the middle of the belly.
    pygame.draw.circle(s, (160, 100, 70), (130, 195), 8)
    pygame.draw.circle(s, (100,  60, 40), (130, 195), 8, 2)

    return s


def make_body_tall():
    """A taller, thinner body -- more like a slim fuggler."""
    s = blank(260, 340)

    body_color  = (140, 180, 160)   # sage green
    belly_color = (180, 215, 200)   # lighter patch

    # Narrower, taller oval.
    pygame.draw.ellipse(s, body_color, (50, 10, 160, 320))
    pygame.draw.ellipse(s, belly_color, (75, 80, 110, 190))

    return s


# ── Head images ───────────────────────────────────────────────────────────────

def make_head_round():
    """A classic round head."""
    s = blank(200, 185)

    head_color   = (210, 160, 120)
    cheek_color  = (235, 185, 155)

    # Main round head.
    pygame.draw.circle(s, head_color, (100, 100), 90)

    # Cheek blush marks.
    cheek_surf = pygame.Surface((40, 22), pygame.SRCALPHA)
    cheek_surf.fill((0, 0, 0, 0))
    pygame.draw.ellipse(cheek_surf, (*cheek_color, 140), (0, 0, 40, 22))
    s.blit(cheek_surf, (28, 120))
    s.blit(cheek_surf, (132, 120))

    return s


def make_head_square():
    """A blocky, square-ish head for a chunkier fuggler."""
    s = blank(200, 185)

    head_color  = (140, 180, 160)
    cheek_color = (170, 210, 190)

    # Rounded rectangle head.
    pygame.draw.rect(s, head_color, (15, 15, 170, 155), border_radius=35)

    # Cheek patches.
    cheek_surf = pygame.Surface((38, 20), pygame.SRCALPHA)
    cheek_surf.fill((0, 0, 0, 0))
    pygame.draw.ellipse(cheek_surf, (*cheek_color, 150), (0, 0, 38, 20))
    s.blit(cheek_surf, (20, 115))
    s.blit(cheek_surf, (142, 115))

    return s


# ── Eye images ────────────────────────────────────────────────────────────────
# Both eyes are drawn together in one wide image.

def make_eyes_button():
    """Classic button eyes -- two small dark circles."""
    s = blank(190, 55)

    # Left eye.
    pygame.draw.circle(s, (30, 20, 15), (48, 27), 18)   # dark iris
    pygame.draw.circle(s, (0,   0,  0), (48, 27), 18, 2) # outline
    pygame.draw.circle(s, (255, 255, 255), (54, 20), 5)  # highlight

    # Right eye.
    pygame.draw.circle(s, (30, 20, 15), (142, 27), 18)
    pygame.draw.circle(s, (0,   0,  0), (142, 27), 18, 2)
    pygame.draw.circle(s, (255, 255, 255), (148, 20), 5)

    return s


def make_eyes_wide():
    """Wide, surprised-looking eyes."""
    s = blank(190, 55)

    for cx in (45, 145):
        # White sclera.
        pygame.draw.ellipse(s, (240, 240, 235), (cx - 22, 5, 44, 44))
        pygame.draw.ellipse(s, (20, 15, 10), (cx - 22, 5, 44, 44), 2)
        # Iris.
        pygame.draw.circle(s, (80, 50, 20), (cx, 27), 13)
        # Pupil.
        pygame.draw.circle(s, (10, 5, 0), (cx, 27), 7)
        # Highlight.
        pygame.draw.circle(s, (255, 255, 255), (cx + 5, 20), 4)

    return s


# ── Mouth images ──────────────────────────────────────────────────────────────

def make_mouth_toothy():
    """The classic fuggler mouth -- a wide grin full of teeth."""
    s = blank(120, 55)

    mouth_color = (180,  60,  60)  # dark pink/red for the gums

    # Gum area -- a wide rounded rectangle.
    pygame.draw.rect(s, mouth_color, (5, 15, 110, 35), border_radius=12)

    # Teeth -- white rectangles with small gaps.
    tooth_color   = (245, 242, 235)
    tooth_outline = (200, 195, 185)
    tooth_w = 16
    tooth_h = 28
    start_x = 12

    for i in range(6):
        tx = start_x + i * (tooth_w + 2)
        ty = 15
        pygame.draw.rect(s, tooth_color, (tx, ty, tooth_w, tooth_h), border_radius=3)
        pygame.draw.rect(s, tooth_outline, (tx, ty, tooth_w, tooth_h), 1, border_radius=3)

    return s


def make_mouth_smirk():
    """A lopsided smirk -- slightly suspicious."""
    s = blank(120, 55)

    # Draw a curved smirk using a series of lines.
    # The smirk curves up on the right side only.
    smirk_color = (160, 50, 50)
    points = []
    for i in range(30):
        t  = i / 29.0
        x  = int(15 + t * 90)
        # A gentle curve: flat on the left, rises on the right.
        y  = int(35 - 12 * (t ** 2))
        points.append((x, y))

    if len(points) >= 2:
        pygame.draw.lines(s, smirk_color, False, points, 4)

    # One lone tooth poking out.
    pygame.draw.rect(s, (245, 242, 235), (55, 20, 14, 18), border_radius=3)
    pygame.draw.rect(s, (200, 195, 185), (55, 20, 14, 18), 1, border_radius=3)

    return s


# ── Ear images ────────────────────────────────────────────────────────────────
# Both ears drawn together in one wide image.

def make_ears_round():
    """Soft round ears, like a teddy bear."""
    s = blank(280, 95)

    ear_color  = (210, 160, 120)
    inner_color = (235, 190, 165)

    # Left ear (circle on the left side).
    pygame.draw.circle(s, ear_color,  (38,  48), 38)
    pygame.draw.circle(s, inner_color, (38,  48), 24)

    # Right ear (circle on the right side).
    pygame.draw.circle(s, ear_color,  (242, 48), 38)
    pygame.draw.circle(s, inner_color, (242, 48), 24)

    return s


def make_ears_pointy():
    """Pointy ears -- a bit elvish, a bit cat-like."""
    s = blank(280, 95)

    ear_color  = (140, 180, 160)
    inner_color = (185, 215, 200)

    # Left ear -- a triangle.
    left_points  = [(5, 90), (50, 5), (80, 90)]
    pygame.draw.polygon(s, ear_color, left_points)
    # Inner triangle.
    left_inner   = [(18, 80), (50, 22), (72, 80)]
    pygame.draw.polygon(s, inner_color, left_inner)

    # Right ear -- mirror of the left.
    right_points = [(275, 90), (230, 5), (200, 90)]
    pygame.draw.polygon(s, ear_color, right_points)
    right_inner  = [(262, 80), (230, 22), (208, 80)]
    pygame.draw.polygon(s, inner_color, right_inner)

    return s


# ── Arm images ────────────────────────────────────────────────────────────────
# Both arms in one wide image.

def make_arms_stubby():
    """Short stubby arms sticking out from the sides."""
    s = blank(300, 75)

    arm_color = (210, 160, 120)
    paw_color = (185, 130,  95)

    # Left arm -- a small rounded rectangle on the left.
    pygame.draw.rect(s, arm_color, (5, 20, 80, 35), border_radius=15)
    pygame.draw.circle(s, paw_color, (15, 37), 15)  # paw

    # Right arm -- same on the right.
    pygame.draw.rect(s, arm_color, (215, 20, 80, 35), border_radius=15)
    pygame.draw.circle(s, paw_color, (285, 37), 15)  # paw

    return s


def make_arms_long():
    """Long dangly arms that droop down."""
    s = blank(300, 75)

    arm_color = (140, 180, 160)
    paw_color = (110, 150, 130)

    # Left arm -- longer, angled slightly down.
    points_l = [(0, 20), (90, 35), (85, 55), (0, 45)]
    pygame.draw.polygon(s, arm_color, points_l)
    pygame.draw.circle(s, paw_color, (88, 45), 18)

    # Right arm -- mirror.
    points_r = [(300, 20), (210, 35), (215, 55), (300, 45)]
    pygame.draw.polygon(s, arm_color, points_r)
    pygame.draw.circle(s, paw_color, (212, 45), 18)

    return s


# ── Leg images ────────────────────────────────────────────────────────────────
# Both legs in one wide image.

def make_legs_stubby():
    """Short, stumpy legs."""
    s = blank(220, 110)

    leg_color  = (210, 160, 120)
    foot_color = (185, 130,  95)

    # Left leg.
    pygame.draw.rect(s, leg_color, (20, 0, 60, 75), border_radius=12)
    pygame.draw.ellipse(s, foot_color, (10, 65, 80, 35))  # foot

    # Right leg.
    pygame.draw.rect(s, leg_color, (140, 0, 60, 75), border_radius=12)
    pygame.draw.ellipse(s, foot_color, (130, 65, 80, 35))

    return s


def make_legs_dangly():
    """Longer dangly legs."""
    s = blank(220, 110)

    leg_color  = (140, 180, 160)
    foot_color = (110, 150, 130)

    # Left leg.
    pygame.draw.rect(s, leg_color, (25, 0, 50, 88), border_radius=14)
    pygame.draw.ellipse(s, foot_color, (10, 78, 70, 28))

    # Right leg.
    pygame.draw.rect(s, leg_color, (145, 0, 50, 88), border_radius=14)
    pygame.draw.ellipse(s, foot_color, (135, 78, 70, 28))

    return s


# ── Main: generate everything ─────────────────────────────────────────────────

def main():
    print("Generating starter images...")
    print()

    print("Bodies:")
    save_image(make_body_chubby(), "bodies", "chubby")
    save_image(make_body_tall(),   "bodies", "tall")

    print("Heads:")
    save_image(make_head_round(),  "heads", "round")
    save_image(make_head_square(), "heads", "square")

    print("Eyes:")
    save_image(make_eyes_button(), "eyes", "button")
    save_image(make_eyes_wide(),   "eyes", "wide")

    print("Mouths:")
    save_image(make_mouth_toothy(), "mouths", "toothy")
    save_image(make_mouth_smirk(),  "mouths", "smirk")

    print("Ears:")
    save_image(make_ears_round(),  "ears", "round")
    save_image(make_ears_pointy(), "ears", "pointy")

    print("Arms:")
    save_image(make_arms_stubby(), "arms", "stubby")
    save_image(make_arms_long(),   "arms", "long")

    print("Legs:")
    save_image(make_legs_stubby(), "legs", "stubby")
    save_image(make_legs_dangly(), "legs", "dangly")

    print()
    print("Done! Now run:  python main.py")

    pygame.quit()


main()
