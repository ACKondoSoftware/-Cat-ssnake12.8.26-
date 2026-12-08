# CAT'S SNAKE 1.1
# Famicom-inspired Snake Arcade
# Team Hummer
# (C) AC Kondo 1999-2026
# FILES = OFF

import pygame
import random
import math
import array
import sys

pygame.mixer.pre_init(44100, -16, 1, 512)
pygame.init()

WIDTH, HEIGHT = 800, 600
FPS = 60
CELL = 20

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("CAT'S SNAKE - Team Hummer")
clock = pygame.time.Clock()

# Colors
BLACK = (5, 8, 20)
DARK = (12, 19, 40)
BLUE = (35, 110, 255)
CYAN = (65, 220, 255)
GREEN = (65, 230, 125)
RED = (255, 65, 85)
WHITE = (240, 245, 255)
YELLOW = (255, 220, 80)
GRAY = (120, 140, 170)

font = pygame.font.SysFont("Arial", 25, bold=True)
small = pygame.font.SysFont("Arial", 17)
logo_font = pygame.font.SysFont("Arial", 68, bold=True)
title_font = pygame.font.SysFont("Arial", 42, bold=True)

# ==================================================
# AUDIO ENGINE - ORIGINAL SYNTHESIZED CHIPSOUNDS
# ==================================================

AUDIO_ENABLED = True
SAMPLE_RATE = 44100

try:
    if pygame.mixer.get_init() is None:
        pygame.mixer.init(SAMPLE_RATE, -16, 1, 512)
except pygame.error:
    AUDIO_ENABLED = False

def make_tone(freq, duration, volume=0.3, wave="square"):
    if not AUDIO_ENABLED:
        return None

    count = int(SAMPLE_RATE * duration)
    samples = array.array("h")

    for i in range(count):
        t = i / SAMPLE_RATE
        fade = min(1.0, i / 200, (count - i) / 500)
        fade = max(0, fade)

        phase = (t * freq) % 1

        if wave == "square":
            value = 1 if phase < 0.5 else -1
        elif wave == "triangle":
            value = 1 - 4 * abs(phase - 0.5)
        elif wave == "saw":
            value = 2 * phase - 1
        else:
            value = random.uniform(-1, 1)

        sample = int(value * volume * fade * 32767)
        samples.append(max(-32768, min(32767, sample)))

    try:
        return pygame.mixer.Sound(buffer=samples.tobytes())
    except pygame.error:
        return None

def play_tone(freq, duration, volume=0.3, wave="square"):
    sound = make_tone(freq, duration, volume, wave)
    if sound:
        sound.play()

def play_sequence(notes, duration=0.12):
    if not AUDIO_ENABLED:
        return

    sounds = [
        make_tone(freq, duration, 0.19, "square")
        for freq in notes
    ]

    sounds = [s for s in sounds if s]
    channel = pygame.mixer.Channel(0)

    if sounds:
        channel.play(sounds[0])
        for sound in sounds[1:]:
            channel.queue(sound)

def sound_eat():
    play_tone(880, 0.09, 0.25, "square")

def sound_die():
    play_sequence([440, 330, 220, 110], 0.16)

def sound_move():
    pass

def sound_start():
    play_sequence([523, 659, 784, 1047], 0.11)

def sound_select():
    play_tone(660, 0.06, 0.18)

def music_start():
    if not AUDIO_ENABLED:
        return

    notes = [
        659, 784, 988, 784,
        659, 523, 587, 659,
        784, 988, 1175, 988,
        784, 659, 587, 523
    ]
    play_sequence(notes, 0.15)

# ==================================================
# GAME STATE
# ==================================================

MENU = 0
PLAYING = 1
GAMEOVER = 2
HELP = 3
ABOUT = 4

state = MENU
menu_selection = 0
music_on = True

def reset_game():
    global snake, direction, food, score, move_timer, game_speed

    snake = [(400, 300), (380, 300), (360, 300)]
    direction = (CELL, 0)
    food = spawn_food()
    score = 0
    move_timer = 0
    game_speed = 115

def spawn_food():
    while True:
        p = (
            random.randrange(0, WIDTH // CELL) * CELL,
            random.randrange(0, HEIGHT // CELL) * CELL
        )
        if p not in snake:
            return p

reset_game()

# ==================================================
# DRAWING
# ==================================================

def draw_text(text, f, color, x, y, center=True):
    image = f.render(text, True, color)
    rect = image.get_rect()
    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)
    screen.blit(image, rect)

def draw_background():
    screen.fill(BLACK)

    for x in range(0, WIDTH, CELL):
        pygame.draw.line(screen, (17, 25, 45),
                         (x, 0), (x, HEIGHT))

    for y in range(0, HEIGHT, CELL):
        pygame.draw.line(screen, (17, 25, 45),
                         (0, y), (WIDTH, y))

def draw_logo():
    draw_text("CAT'S", logo_font, CYAN, 400, 115)
    draw_text("SNAKE", logo_font, GREEN, 400, 180)

    pygame.draw.line(screen, BLUE, (190, 225), (610, 225), 3)

    draw_text("8-BIT ARCADE EDITION",
              small, YELLOW, 400, 250)

    draw_text("TEAM HUMMER",
              small, GRAY, 400, 280)

def draw_button(text, index, selected, y):
    color = CYAN if selected else WHITE
    rect = pygame.Rect(275, y - 23, 250, 46)

    if selected:
        pygame.draw.rect(screen, (15, 40, 85), rect,
                         border_radius=8)
        pygame.draw.rect(screen, BLUE, rect, 2,
                         border_radius=8)

    draw_text(("▶ " if selected else "  ") + text,
              font, color, 400, y)

def draw_menu():
    draw_background()
    draw_logo()

    options = ["PLAY GAME", "HELP", "ABOUT",
               "MUSIC: ON" if music_on else "MUSIC: OFF",
               "EXIT"]

    for i, option in enumerate(options):
        draw_button(option, i, i == menu_selection,
                    345 + i * 49)

    draw_text("ARROWS / WASD TO MOVE  |  ENTER TO SELECT",
              small, GRAY, 400, 565)

def draw_snake():
    for i, part in enumerate(snake):
        color = CYAN if i == 0 else GREEN
        rect = pygame.Rect(part[0] + 1, part[1] + 1,
                           CELL - 2, CELL - 2)

        pygame.draw.rect(screen, color, rect,
                         border_radius=5)

        if i == 0:
            pygame.draw.circle(screen, BLACK,
                               (part[0] + 6, part[1] + 7), 2)
            pygame.draw.circle(screen, BLACK,
                               (part[0] + 14, part[1] + 7), 2)

def draw_food():
    pygame.draw.rect(
        screen, RED,
        (food[0] + 2, food[1] + 2, CELL - 4, CELL - 4),
        border_radius=5
    )

def draw_game():
    draw_background()
    draw_snake()
    draw_food()

    pygame.draw.rect(screen, BLUE, (0, 0, WIDTH, 4))
    draw_text(f"SCORE: {score}", font, WHITE, 20, 12, False)
    draw_text("CAT'S SNAKE", small, CYAN, 400, 15)

def draw_overlay(title, subtitle):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 205))
    screen.blit(overlay, (0, 0))

    draw_text(title, title_font, RED, 400, 235)
    draw_text(subtitle, font, WHITE, 400, 300)

# ==================================================
# MAIN LOOP
# ==================================================

running = True
music_timer = 0

while running:
    dt = clock.tick(FPS)
    music_timer += dt

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if event.key == pygame.K_ESCAPE:
                if state == PLAYING:
                    state = MENU
                elif state in (HELP, ABOUT, GAMEOVER):
                    state = MENU
                else:
                    running = False

            elif state == MENU:
                if event.key in (pygame.K_UP, pygame.K_w):
                    menu_selection = (menu_selection - 1) % 5
                    sound_select()

                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    menu_selection = (menu_selection + 1) % 5
                    sound_select()

                elif event.key in (pygame.K_RETURN,
                                   pygame.K_SPACE):

                    sound_select()

                    if menu_selection == 0:
                        reset_game()
                        state = PLAYING
                        sound_start()

                    elif menu_selection == 1:
                        state = HELP

                    elif menu_selection == 2:
                        state = ABOUT

                    elif menu_selection == 3:
                        music_on = not music_on
                        if not music_on and AUDIO_ENABLED:
                            pygame.mixer.stop()

                    elif menu_selection == 4:
                        running = False

            elif state == PLAYING:

                if event.key in (pygame.K_UP, pygame.K_w):
                    if direction != (0, CELL):
                        direction = (0, -CELL)

                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    if direction != (0, -CELL):
                        direction = (0, CELL)

                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    if direction != (CELL, 0):
                        direction = (-CELL, 0)

                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    if direction != (-CELL, 0):
                        direction = (CELL, 0)

            elif state in (HELP, ABOUT):
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    state = MENU

            elif state == GAMEOVER:
                if event.key in (pygame.K_r, pygame.K_RETURN):
                    reset_game()
                    state = PLAYING
                    sound_start()
                elif event.key == pygame.K_m:
                    state = MENU

    # Gameplay update
    if state == PLAYING:
        move_timer += dt

        if move_timer >= game_speed:
            move_timer = 0

            head = (
                snake[0][0] + direction[0],
                snake[0][1] + direction[1]
            )

            growing = head == food
            body = snake if growing else snake[:-1]

            if (
                head[0] < 0 or head[0] >= WIDTH
                or head[1] < 0 or head[1] >= HEIGHT
                or head in body
            ):
                state = GAMEOVER
                sound_die()

            else:
                snake.insert(0, head)

                if growing:
                    score += 10
                    sound_eat()
                    food = spawn_food()
                    game_speed = max(55, 115 - score // 30)
                else:
                    snake.pop()

    # Music timer
    if music_on and state in (MENU, PLAYING):
        if music_timer >= 2400:
            music_timer = 0
            music_start()

    # Render
    if state == MENU:
        draw_menu()

    elif state == PLAYING:
        draw_game()

    elif state == GAMEOVER:
        draw_game()
        draw_overlay("GAME OVER", f"SCORE: {score}")
        draw_text("R / ENTER = RESTART   M = MENU",
                  small, CYAN, 400, 365)

    elif state == HELP:
        draw_background()
        draw_text("HOW TO PLAY", title_font, CYAN, 400, 130)
        draw_text("ARROW KEYS / WASD - MOVE",
                  font, WHITE, 400, 230)
        draw_text("EAT RED FOOD TO GROW",
                  font, GREEN, 400, 285)
        draw_text("AVOID WALLS AND YOURSELF",
                  font, RED, 400, 340)
        draw_text("ENTER = BACK", small, YELLOW, 400, 450)

    elif state == ABOUT:
        draw_background()
        draw_text("ABOUT CAT'S SNAKE",
                  title_font, CYAN, 400, 130)
        draw_text("FAMICOM-INSPIRED ARCADE GAME",
                  font, WHITE, 400, 215)
        draw_text("ORIGINAL PYTHON AUDIO ENGINE",
                  font, GREEN, 400, 265)
        draw_text("TEAM HUMMER",
                  font, YELLOW, 400, 320)
        draw_text("(C) TEAM HUMMER - FOUNDED 1992",
                  small, GRAY, 400, 375)
        draw_text("AC KONDO 1999-2026",
                  small, GRAY, 400, 425)
        draw_text("ENTER = BACK", small, YELLOW, 400, 485)

    pygame.display.flip()

pygame.quit()
sys.exit()
