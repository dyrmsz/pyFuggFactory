# main.py
# ──────────────────────────────────────────────────────────────
# Welcome to pyFuggFactory!
#
# This is where the game starts. Every Python program has one
# "entry point" -- the file you tell Python to run first.
# This is ours.
#
# To play:
#   python main.py
#
# To add new parts:
#   1. Find a funny image online (or draw one!)
#   2. Save it as a .png file with a transparent background
#   3. Drop it into the right folder:
#        parts/bodies/   <-- full body shapes
#        parts/heads/    <-- heads
#        parts/eyes/     <-- eyes (both eyes in one image)
#        parts/mouths/   <-- mouths / teeth (the creepier the better!)
#        parts/ears/     <-- ears (both ears in one image)
#        parts/arms/     <-- arms (both arms in one image)
#        parts/legs/     <-- legs (both legs in one image)
#   4. Restart the game -- your new part appears automatically!
#
# Controls:
#   UP / DOWN arrow   -- move between part categories
#   LEFT / RIGHT arrow -- cycle through options for that category
#   S                  -- save a screenshot
#   ESC                -- quit
# ──────────────────────────────────────────────────────────────

import game

# Start the game!
game.run()
