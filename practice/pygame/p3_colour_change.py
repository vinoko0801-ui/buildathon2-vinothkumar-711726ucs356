"""
🔴 HARD · Exercise P3: Colour change
Task: the background changes to a random colour each time you press SPACE.

1. Copy the code from 03-PRACTICE.md, Exercise P3, below this box, and read "How it works".
2. Run it (terminal in the practice/pygame folder):
       python p3_colour_change.py
   Close the window to stop.
3. "Your turn": add the R / G / B keys from the guide, so this file shows YOUR work.
4. Push your practice (see the end of 03-PRACTICE.md).
"""
import random

import pygame

pygame.init()
screen = pygame.display.set_mode((800, 600))
pygame.display.set_caption("Exercise P3: Colour Change")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 36)

# Starting background colour (dark slate)
bg_colour = (30, 30, 46)

running = True
while running:
    # 1. EVENTS
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                bg_colour = (
                    random.randint(0, 255),
                    random.randint(0, 255),
                    random.randint(0, 255),
                )
            # "Your turn": R / G / B keys
            elif event.key == pygame.K_r:
                bg_colour = (255, 0, 0)
            elif event.key == pygame.K_g:
                bg_colour = (0, 255, 0)
            elif event.key == pygame.K_b:
                bg_colour = (0, 0, 255)

    # 2. DRAW
    screen.fill(bg_colour)

    # Display current RGB value and key controls
    label = font.render(
        f"RGB: {bg_colour}  |  SPACE: Random  |  R / G / B",
        True,
        (255, 255, 255),
    )
    screen.blit(label, label.get_rect(center=(400, 300)))

    pygame.display.flip()
    clock.tick(60)

pygame.quit()