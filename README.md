# pyFuggFactory

A simple crafting game for learning Python together. Mix and match body parts to build your own fuggler — the creepier the better.

![pyFuggFactory game screenshot](docs/screenshot_2_alternate.png)

---

## What is this?

pyFuggFactory lets you assemble fugglers from a library of swappable body parts. Every part is just a PNG image sitting in a folder. Want a new head? Find a funny image, save it as a `.png`, drop it in the right folder, and restart. It appears in the game automatically — no code changes needed.

That folder trick is the point. It's a gentle introduction to how programs read files from disk, and it means you can take a break from coding and just hunt for funny images to feed into it.

---

## Screenshots

**Assembling your first fuggler**

![Default fuggler](docs/screenshot_1_default.png)

Use the arrow keys to pick a body, head, ears, eyes, mouth, arms and legs. The fuggler updates in real time as you cycle through your options.

**Mixing it up**

![Alternate fuggler](docs/screenshot_2_alternate.png)

The left panel shows which part category is selected (highlighted in gold) and what option is currently chosen. The `<` and `>` arrows remind you to use Left/Right to cycle.

**Saving your creation**

![Save flash](docs/screenshot_3_save_flash.png)

Press **S** to save a screenshot. A "Saved!" message flashes briefly, and a PNG file appears in the project folder with a timestamp in its name.

---

## Getting started

### 1. Install Python

You need Python 3.8 or newer. Check by running:

```
python --version
```

If you don't have it, download it from [python.org](https://www.python.org/downloads/).

### 2. Download or clone this project

```
git clone https://github.com/dyrmsz/pyFuggFactory.git
cd pyFuggFactory
```

### 3. Install the one dependency

```
pip install -r requirements.txt
```

This installs [pygame](https://www.pygame.org/) — the library that draws the window and handles keyboard input.

### 4. Generate the starter images

```
python generate_starter_images.py
```

This creates simple geometric shapes for each body part so the game has something to show straight away. You can replace them with your own images any time.

### 5. Play!

```
python main.py
```

---

## Controls

| Key | What it does |
|-----|-------------|
| `↑` / `↓` | Move between part categories (body, head, ears…) |
| `←` / `→` | Cycle through options for the selected category |
| `S` | Save a screenshot |
| `ESC` | Quit |

---

## Adding your own parts

This is the fun part. Each body category has its own folder:

```
parts/
├── bodies/    ← full body shapes
├── heads/     ← heads
├── ears/      ← both ears together in one image
├── eyes/      ← both eyes together in one image
├── mouths/    ← mouths (the creepier the better!)
├── arms/      ← both arms together in one image
└── legs/      ← both legs together in one image
```

To add a new part:

1. Find or draw an image — anything goes!
2. Save it as a **PNG file with a transparent background** (`.png`, not `.jpg`)
3. Drop it into the right folder (e.g. `parts/heads/my_head.png`)
4. Restart the game — your new part is automatically available

The filename becomes the display name in the selector. `my_spooky_head.png` shows up as `my spooky head`. Underscores turn into spaces.

### Tips for sourcing images

- Draw in something like Procreate, GIMP, or even MS Paint with a transparent background
- Search for "fuggler parts transparent png" or "clipart transparent background"
- Photograph real objects against a green screen and cut out the background
- Use an AI image generator with "transparent background" in the prompt

### Recommended image sizes

These are suggestions — the game scales any image automatically:

| Folder | Recommended size | Notes |
|--------|-----------------|-------|
| bodies | 300 × 400 px | Biggest part, everything layers on top |
| heads  | 200 × 200 px | |
| ears   | 280 × 95 px  | Draw both ears side by side |
| eyes   | 190 × 55 px  | Draw both eyes side by side |
| mouths | 120 × 55 px  | |
| arms   | 300 × 75 px  | Draw both arms side by side |
| legs   | 220 × 110 px | Draw both legs side by side |

---

## How the code is organised

The code is split into five small files. Each file has one clear job:

| File | Job |
|------|-----|
| `main.py` | Starting point — 10 lines, calls `game.run()` |
| `game.py` | The game loop: check keys → draw → repeat, 60× per second |
| `fuggler.py` | Knows where each part goes and which option is selected |
| `parts.py` | Finds PNG files in the `parts/` folders and loads them |
| `ui.py` | Draws the selector panel, title bar, and help text |

### A tour of the interesting bits

**How parts are discovered** (`parts.py`)

```python
def get_part_names(category):
    folder = os.path.join(PARTS_FOLDER, category)
    all_files = os.listdir(folder)
    png_files = [f for f in all_files if f.lower().endswith(".png")]
    png_files.sort()
    names = [os.path.splitext(f)[0] for f in png_files]
    return names
```

`os.listdir()` gives back every file in a folder, just like looking at it in Explorer/Finder. We keep only the `.png` ones, sort them, strip the extension, and return the list. That's all "auto-discovery" means.

**How cycling works** (`fuggler.py`)

```python
def cycle_part(fuggler, category, direction, part_counts):
    total_options = part_counts[category]
    current_index = fuggler[category]
    new_index = (current_index + direction) % total_options
    fuggler[category] = new_index
```

The `%` operator is called **modulo** — it wraps a number back to zero when it gets too big, like a clock going 1 → 2 → ... → 12 → 1. So cycling past the last option takes you back to the first.

**How the game loop works** (`game.py`)

```python
while running:
    fuggler_state, selected_idx, running, save_requested = handle_events(...)
    draw_frame(screen, ...)
    clock.tick(FRAMES_PER_SECOND)
```

Every game you've ever played works like this at heart: check for input, update the world, draw it, wait for the next frame. Here it's written out plainly so you can see the pattern.

**Where to change positions and sizes** (`fuggler.py`)

```python
LAYOUT = {
    "bodies": {"x": 300, "y": 160, "w": 260, "h": 340, "order": 0},
    "heads":  {"x": 330, "y":  65, "w": 200, "h": 185, "order": 3},
    ...
}
```

`x` and `y` are the pixel position. `w` and `h` are width and height. `order` controls which parts draw on top of others — lower numbers go down first, higher numbers appear on top. Change any of these and restart to see what happens.

---

## Things to try

Once you're comfortable with the basics, here are some directions to explore:

- **More starter parts** — edit `generate_starter_images.py` to draw different shapes and colours
- **Random fuggler** — add a key (e.g. `R`) that picks a random option for every category at once using `random.choice()`
- **Name your fuggler** — add a text input box so you can type a name before saving
- **Sound effects** — play a little sound when you cycle parts using `pygame.mixer`
- **Bigger window** — change `WINDOW_WIDTH` and `WINDOW_HEIGHT` in `game.py`
- **More categories** — add a `tails/` folder, add `"tails"` to `LAYOUT` in `fuggler.py`, and it just works

---

## Project structure at a glance

```
pyFuggFactory/
├── main.py                    # Start here
├── game.py                    # Game loop
├── fuggler.py                 # Part positions and selection state
├── parts.py                   # Image loading
├── ui.py                      # Drawing the interface
├── generate_starter_images.py # Run once to create starter art
├── requirements.txt           # pip install -r requirements.txt
├── docs/                      # Screenshots for this README
└── parts/
    ├── bodies/
    ├── heads/
    ├── ears/
    ├── eyes/
    ├── mouths/
    ├── arms/
    └── legs/
```
