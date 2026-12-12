"""
🟢 EASY · Exercise P1: Bouncing ball
Task: a ball moves diagonally and BOUNCES off all 4 walls.

1. TYPE the code from 03-PRACTICE.md, Exercise P1, below this box (replace the line that says so).
2. Run it (terminal in the practice/pygame folder):
       python p1_bounce.py
   Close the window to stop.
3. "Your turn": make the change from the guide, so this file shows YOUR work.
4. Push your practice (see the end of 03-PRACTICE.md).
"""
import pygame

# 1. Initialize Pygame and create the window
pygame.init()
WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Exercise P1: Bouncing Ball")
clock = pygame.time.Clock()

# 2. Ball properties (Modify these for the "Your turn" step!)
ball_x = WIDTH // 2
ball_y = HEIGHT // 2
ball_radius = 20
speed_x = 5
speed_y = 4
ball_color = (0, 210, 255)      # Cyan ball
bg_color = (20, 24, 36)         # Dark navy background

# 3. Main game loop
running = True
while running:
    # Handle window close event
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # Move the ball diagonally
    ball_x += speed_x
    ball_y += speed_y

    # Bounce off the left and right walls
    if ball_x - ball_radius <= 0 or ball_x + ball_radius >= WIDTH:
        speed_x = -speed_x

    # Bounce off the top and bottom walls
    if ball_y - ball_radius <= 0 or ball_y + ball_radius >= HEIGHT:
        speed_y = -speed_y

    # Draw background and ball
    screen.fill(bg_color)
    pygame.draw.circle(screen, ball_color, (int(ball_x), int(ball_y)), ball_radius)

    # Refresh display at 60 FPS
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
