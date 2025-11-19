import pygame
from pygame import gfxdraw
import random
import math
import sys

# --- L-system rules ---

rules = {
    "X": [
        {"rule": "(F[+X][-X]FX)",  "prob": 0.5},
        {"rule": "(F[-X]FX)",      "prob": 0.05},
        {"rule": "(F[+X]FX)",      "prob": 0.05},
        {"rule": "(F[++X][-X]FX)", "prob": 0.1},
        {"rule": "(F[+X][--X]FX)", "prob": 0.1},
        {"rule": "(F[+X][-X]FXA)", "prob": 0.1},
        {"rule": "(F[+X][-X]FXB)", "prob": 0.1},
    ],
    "F": [
        {"rule": "F(F)",  "prob": 0.85},
        {"rule": "F(FF)", "prob": 0.05},
        {"rule": "F",     "prob": 0.1},
    ],
    # Parentheses are stripped in the next generation (used only to mark interpolated segments)
    "(": "",
    ")": "",
}

SEG_LEN = 9
ANGLE_DEG = 25

WIDTH, HEIGHT = 600, 600

# L-system state
word = "X"
max_generation = 6
curr_generation = 0

# Growth state (0 → 1 per generation)
growth_percent = 0.0
GROWTH_SPEED = 0.5  # fraction per second

# Wind settings
WIND_STRENGTH_DEG = 15.0   # how far tips can bend (degrees)
WIND_FREQUENCY = 1.5       # how fast the wind oscillates (radians per second)
WIND_SPATIAL_SCALE = 0.02  # how much x-position affects phase
TRUNK_SWAY_FACTOR = 0.25   # 0 = rigid trunk, 1 = trunk swings like branches


def choose_one(rule_set):
    """Randomly choose one rule from a list of {rule, prob}."""
    n = random.random()
    t = 0.0
    for item in rule_set:
        t += item["prob"]
        if t > n:
            return item["rule"]
    return ""


def generate(word_in):
    """Generate the next L-system string."""
    next_word = ""

    for c in word_in:
        if c in rules:
            rule = rules[c]
            if isinstance(rule, list):
                next_word += choose_one(rule)
            else:
                next_word += rule
        else:
            next_word += c

    return next_word


def reset_plant():
    """Reset everything back to the first visible generation."""
    global word, curr_generation, growth_percent

    base = "X"            # axiom
    word = generate(base) # first visible plant string
    curr_generation = 1
    growth_percent = 0.0


def next_generation():
    """Advance to the next generation, up to max_generation."""
    global word, curr_generation, growth_percent

    if growth_percent < 1.0:
        return

    if curr_generation >= max_generation:
        return

    word = generate(word)
    curr_generation += 1
    growth_percent = 0.0


def draw_lsys_lerp(surface, x_start, y_start, state, t, wind_time):
    """
    Draw the L-system with interpolation for segments in (...),
    and wind applied to branch angles.
    """
    t = max(0.0, min(1.0, t))  # clamp 0–1

    # Turtle-style coordinates
    x = float(x_start)
    y = float(y_start)
    angle = -90.0  # pointing up

    COLOR_BRANCH = (158, 169, 63)   # "#9ea93f"
    COLOR_A = (229, 206, 220)       # "#E5CEDC"
    COLOR_B = (252, 161, 125)       # "#FCA17D"

    stack = []
    lerp_on = False
    depth = 0  # bracket depth (used for thickness & wind amount)

    for c in state:
        if c == "(":
            lerp_on = True
            continue
        if c == ")":
            lerp_on = False
            continue

        lerp_t = t if lerp_on else 1.0

        if c == "F":
            length = SEG_LEN * lerp_t

            # Wind effect: deeper branches sway more,
            # trunk sway controlled by TRUNK_SWAY_FACTOR
            branch_sway = min(1.0, depth / 3.0)
            sway_factor = min(1.0, TRUNK_SWAY_FACTOR + branch_sway)

            wind_angle = (
                WIND_STRENGTH_DEG
                * sway_factor
                * math.sin(WIND_FREQUENCY * wind_time + (x * WIND_SPATIAL_SCALE))
            )

            total_angle_deg = angle + wind_angle
            rad = math.radians(total_angle_deg)

            x2 = x + math.cos(rad) * length
            y2 = y + math.sin(rad) * length

            # Thickness decreases with depth (trunk thick, twigs thin)
            thickness = max(1, 4 - depth)

            pygame.draw.line(surface, COLOR_BRANCH, (x, y), (x2, y2), width=thickness)

            x, y = x2, y2

        elif c == "+":
            angle -= ANGLE_DEG * lerp_t

        elif c == "-":
            angle += ANGLE_DEG * lerp_t

        elif c == "A":
            radius = (SEG_LEN * 2 * lerp_t) / 2.0
            if radius > 0.5:
                cx = int(round(x))
                cy = int(round(y))
                r = int(round(radius))
                gfxdraw.filled_circle(surface, cx, cy, r, COLOR_A)
                gfxdraw.aacircle(surface, cx, cy, r, COLOR_A)

        elif c == "B":
            radius = (SEG_LEN * 2 * lerp_t) / 2.0
            if radius > 0.5:
                cx = int(round(x))
                cy = int(round(y))
                r = int(round(radius))
                gfxdraw.filled_circle(surface, cx, cy, r, COLOR_B)
                gfxdraw.aacircle(surface, cx, cy, r, COLOR_B)

        elif c == "[":
            stack.append((x, y, angle, depth))
            depth += 1

        elif c == "]":
            if stack:
                x, y, angle, depth = stack.pop()
        # other characters are ignored


def main():
    global growth_percent

    pygame.init()
    font = pygame.font.SysFont("georgia", 20, bold=False)

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Procedural Plant Growth (L-System)")
    clock = pygame.time.Clock()

    reset_plant()
    time_elapsed = 0.0

    running = True
    while running:
        dt = clock.tick(60) / 1000.0  # seconds since last frame
        time_elapsed += dt

        # Events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # Click to jump to next generation (if fully grown & not at max)
            if event.type == pygame.MOUSEBUTTONUP:
                if growth_percent >= 1.0 and curr_generation < max_generation:
                    next_generation()

            # Press R to reset
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    reset_plant()

        # Update growth
        if curr_generation < max_generation:
            if growth_percent < 1.0:
                growth_percent += GROWTH_SPEED * dt
                if growth_percent > 1.0:
                    growth_percent = 1.0
            else:
                next_generation()

        # Draw
        screen.fill((33, 29, 17))
        draw_lsys_lerp(screen, WIDTH // 2, HEIGHT, word, growth_percent, time_elapsed)

        text = font.render("Press 'R' to replant", True, (220, 220, 220))
        shadow = font.render("Press 'R' to replant", True, (0, 0, 0))
        tw = text.get_width()

        screen.blit(shadow, (WIDTH - tw - 22, 22 + 2))
        screen.blit(text, (WIDTH - tw - 20, 20))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
