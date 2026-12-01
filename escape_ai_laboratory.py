"""
ESCAPE AI LABORATORY
A playable 2D top-down escape-room game inspired by the HCI project proposal.

Requirements:
    Python 3.10+
    pip install pygame

Run:
    python escape_ai_laboratory.py

Controls:
    WASD / Arrow Keys : Move
    E                 : Interact with nearby object
    ESC               : Pause / resume
    R                 : Restart current level (when playing)
    Enter             : Submit puzzle answer / continue
    Backspace         : Delete a character in puzzle input
"""

import math
import sys
import pygame

pygame.init()

WIDTH, HEIGHT = 1000, 650
FPS = 60
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Escape AI Laboratory")
CLOCK = pygame.time.Clock()

# Colours
BG = (13, 19, 31)
PANEL = (24, 34, 52)
WHITE = (239, 245, 255)
MUTED = (158, 176, 199)
CYAN = (50, 220, 230)
GREEN = (80, 220, 145)
RED = (245, 85, 100)
YELLOW = (255, 205, 85)
BLUE = (75, 135, 245)
PURPLE = (170, 115, 245)
DARK = (8, 12, 21)

FONT = pygame.font.SysFont("segoeui", 22)
SMALL = pygame.font.SysFont("segoeui", 17)
BIG = pygame.font.SysFont("segoeui", 48, bold=True)
TITLE = pygame.font.SysFont("segoeui", 34, bold=True)

PLAYER_SIZE = 28
PLAYER_SPEED = 3.4
ROOM = pygame.Rect(55, 105, 890, 490)
PLAYER_START = (95, 535)

# The levels use simple shapes instead of external assets, so the game runs
# immediately after installing pygame.
LEVELS = [
    {
        "name": "LEVEL 1 - LOCKED LABORATORY",
        "objective": "Find the access card and unlock the exit door.",
        "items": [("Access Card", 230, 230, YELLOW)],
        "door": (900, 325),
        "walls": [(300, 105, 25, 230), (300, 410, 25, 185)],
        "puzzle": None,
    },
    {
        "name": "LEVEL 2 - AI PASSWORD CHALLENGE",
        "objective": "Inspect the terminal. Use the clue to enter the password: 2468.",
        "items": [("Password Clue", 210, 210, CYAN),
                  ("AI Terminal", 820, 210, PURPLE)],
        "door": (900, 325),
        "walls": [(280, 105, 25, 170), (280, 380, 25, 215),
                  (560, 220, 25, 375)],
        "puzzle": ("AI TERMINAL", "Enter the 4-digit password shown in the clue.", "2468"),
    },
    {
        "name": "LEVEL 3 - LASER SECURITY ROOM",
        "objective": "Reach the security switch while avoiding the moving laser.",
        "items": [("Security Switch", 850, 180, GREEN)],
        "door": (900, 325),
        "walls": [(250, 105, 25, 330), (500, 320, 25, 275),
                  (700, 105, 25, 240)],
        "puzzle": ("AI TERMINAL", "Enter the password.", "1368"),  # Must have completed level 2 to unlock this level.,
    },
    {
        "name": "LEVEL 4 - AI CORE SHUTDOWN",
        "objective": "Collect all three power components, then activate the core.",
        "items": [
            ("Power Cell A", 190, 190, YELLOW),
            ("Power Cell B", 480, 500, YELLOW),
            ("Power Cell C", 790, 190, YELLOW),
            ("AI Core", 850, 470, PURPLE),
        ],
        "door": (900, 325),
        "walls": [(330, 105, 25, 260), (330, 435, 25, 160),
                  (640, 105, 25, 160), (640, 330, 25, 265)],
        "puzzle": None,
    },
    {
        "name": "LEVEL 5 - FINAL ESCAPE",
        "objective": "Solve the final access challenge and reach the emergency exit.",
        "items": [("Final Terminal", 480, 210, CYAN)],
        "door": (900, 325),
        "walls": [(250, 105, 25, 200), (250, 390, 25, 205),
                  (700, 105, 25, 200), (700, 390, 25, 205)],
        "puzzle": ("EMERGENCY ACCESS", "Enter the final code. Hint: 5 levels + 5 fingers = ?", "10"),
    },
]

class Game:
    def __init__(self):
        self.state = "menu"
        self.level_index = 0
        self.inventory = []
        self.player = pygame.Rect(*PLAYER_START, PLAYER_SIZE, PLAYER_SIZE)
        self.message = "Welcome. Press E near an object to interact."
        self.message_timer = 4.0
        self.input_text = ""
        self.puzzle_open = False
        self.puzzle_data = None
        self.laser_x = 390
        self.laser_dir = 1
        self.level_items = []
        self.completed_items = set()
        self.load_level()

    @property
    def level(self):
        return LEVELS[self.level_index]

    def say(self, text, seconds=3.0):
        self.message = text
        self.message_timer = seconds

    def load_level(self):
        self.player.topleft = PLAYER_START
        self.inventory = []
        self.completed_items = set()
        self.level_items = []
        for name, x, y, colour in self.level["items"]:
            self.level_items.append({
                "name": name,
                "rect": pygame.Rect(x, y, 30, 30),
                "colour": colour,
                "active": True,
            })
        self.puzzle_open = False
        self.input_text = ""
        self.laser_x = 390
        self.laser_dir = 1
        self.say(self.level["objective"], 5.0)

    def restart_level(self):
        self.load_level()
        self.say("Level restarted.", 2.0)

    def nearby_item(self):
        expanded = self.player.inflate(70, 70)
        for item in self.level_items:
            if item["active"] and expanded.colliderect(item["rect"]):
                return item
        return None

    def has_item(self, name):
        return name in self.inventory

    def interact(self):
        if self.puzzle_open:
            return
        item = self.nearby_item()
        if item is None:
            # Door interaction is also proximity based.
            door = pygame.Rect(self.level["door"][0]-22, self.level["door"][1]-45, 44, 90)
            if self.player.inflate(55, 55).colliderect(door):
                self.try_exit()
            else:
                self.say("Nothing nearby to interact with.", 1.8)
            return

        name = item["name"]
        if name == "AI Terminal" or name == "Final Terminal":
            self.open_puzzle()
        elif name == "Security Switch":
            item["active"] = False
            self.completed_items.add(name)
            self.say("Security switch activated. Laser disabled!", 3.0)
        elif name == "AI Core":
            cells = ["Power Cell A", "Power Cell B", "Power Cell C"]
            if all(self.has_item(c) for c in cells):
                item["active"] = False
                self.completed_items.add(name)
                self.say("AI core shut down. Exit unlocked!", 3.0)
            else:
                missing = sum(not self.has_item(c) for c in cells)
                self.say(f"Power insufficient. {missing} component(s) still missing.", 2.5)
        else:
            self.inventory.append(name)
            item["active"] = False
            self.completed_items.add(name)
            self.say(f"{name} collected.", 2.0)

    def open_puzzle(self):
        self.puzzle_open = True
        self.input_text = ""
        self.puzzle_data = self.level["puzzle"]
        self.say("Type the answer and press Enter.", 2.0)

    def submit_puzzle(self):
        if not self.puzzle_data:
            return
        answer = self.input_text.strip()
        if answer == self.puzzle_data[2]:
            self.puzzle_open = False
            item = self.nearby_item()
            # Mark terminal complete even if player moved slightly.
            for obj in self.level_items:
                if obj["name"] in ("AI Terminal", "Final Terminal"):
                    obj["active"] = False
            self.completed_items.add(self.puzzle_data[0])
            self.say("Correct! Access granted. The exit is ready.", 3.0)
        else:
            self.input_text = ""
            self.say("Incorrect code. Check the clue and try again.", 2.5)

    def exit_unlocked(self):
        if self.level_index == 0:
            return self.has_item("Access Card")
        if self.level_index == 1:
            return "AI TERMINAL" in self.completed_items
        if self.level_index == 2:
            return "Security Switch" in self.completed_items
        if self.level_index == 3:
            return "AI Core" in self.completed_items
        return "EMERGENCY ACCESS" in self.completed_items

    def try_exit(self):
        if not self.exit_unlocked():
            if self.level_index == 0:
                self.say("Door locked. Find the access card first.", 2.5)
            elif self.level_index == 1:
                self.say("Door locked. Solve the AI terminal puzzle first.", 2.5)
            elif self.level_index == 2:
                self.say("Door locked. Activate the security switch first.", 2.5)
            elif self.level_index == 3:
                self.say("Door locked. Shut down the AI core first.", 2.5)
            else:
                self.say("Emergency exit locked. Complete the final terminal.", 2.5)
            return
        if self.level_index == len(LEVELS) - 1:
            self.state = "victory"
        else:
            self.level_index += 1
            self.load_level()

    def move_player(self, keys):
        dx = 0
        dy = 0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= PLAYER_SPEED
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += PLAYER_SPEED
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= PLAYER_SPEED
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += PLAYER_SPEED
        if dx and dy:
            dx *= 0.7071
            dy *= 0.7071

        # Axis-separated movement provides reliable wall collision.
        self.player.x += int(round(dx))
        self.player.clamp_ip(ROOM)
        for wall in self.level["walls"]:
            wall_rect = pygame.Rect(wall)
            if self.player.colliderect(wall_rect):
                if dx > 0:
                    self.player.right = wall_rect.left
                elif dx < 0:
                    self.player.left = wall_rect.right

        self.player.y += int(round(dy))
        self.player.clamp_ip(ROOM)
        for wall in self.level["walls"]:
            wall_rect = pygame.Rect(wall)
            if self.player.colliderect(wall_rect):
                if dy > 0:
                    self.player.bottom = wall_rect.top
                elif dy < 0:
                    self.player.top = wall_rect.bottom

    def update(self, dt, keys):
        if self.state != "playing" or self.puzzle_open:
            return
        self.move_player(keys)
        if self.level_index == 2 and "Security Switch" not in self.completed_items:
            self.laser_x += self.laser_dir * 190 * dt
            if self.laser_x > 660:
                self.laser_x = 660
                self.laser_dir = -1
            elif self.laser_x < 360:
                self.laser_x = 360
                self.laser_dir = 1
            laser = pygame.Rect(int(self.laser_x), 105, 12, 490)
            if self.player.colliderect(laser):
                self.player.topleft = PLAYER_START
                self.say("Laser detected! You were returned to the safe starting point.", 2.5)
        if self.message_timer > 0:
            self.message_timer -= dt

    def draw_text(self, text, x, y, font=FONT, colour=WHITE):
        surface = font.render(text, True, colour)
        SCREEN.blit(surface, (x, y))
        return surface.get_width()

    def draw_wrapped(self, text, rect, font=SMALL, colour=MUTED):
        words = text.split()
        lines, line = [], ""
        for word in words:
            test = (line + " " + word).strip()
            if font.size(test)[0] > rect.width:
                lines.append(line)
                line = word
            else:
                line = test
        if line:
            lines.append(line)
        for i, line in enumerate(lines):
            SCREEN.blit(font.render(line, True, colour), (rect.x, rect.y + i * 23))

    def draw_background(self):
        SCREEN.fill(BG)
        # Subtle futuristic grid.
        for x in range(0, WIDTH, 40):
            pygame.draw.line(SCREEN, (20, 31, 48), (x, 0), (x, HEIGHT), 1)
        for y in range(0, HEIGHT, 40):
            pygame.draw.line(SCREEN, (20, 31, 48), (0, y), (WIDTH, y), 1)

    def draw_menu(self):
        self.draw_background()
        pygame.draw.rect(SCREEN, PANEL, (150, 90, 700, 470), border_radius=22)
        self.draw_text("ESCAPE AI", 335, 145, BIG, CYAN)
        self.draw_text("LABORATORY", 340, 200, BIG, WHITE)
        self.draw_text("A 5-level interactive escape-room puzzle game", 245, 275, FONT, MUTED)
        pygame.draw.rect(SCREEN, CYAN, (370, 355, 260, 58), border_radius=12)
        label = TITLE.render("START GAME", True, DARK)
        SCREEN.blit(label, label.get_rect(center=(500, 384)))
        self.draw_text("WASD / Arrow Keys: Move     E: Interact     ESC: Pause", 220, 470, SMALL, WHITE)
        self.draw_text("Press ENTER or click START GAME", 355, 510, SMALL, CYAN)

    def draw_game(self):
        self.draw_background()
        # Header
        pygame.draw.rect(SCREEN, PANEL, (0, 0, WIDTH, 88))
        self.draw_text(self.level["name"], 28, 15, TITLE, CYAN)
        self.draw_text(self.level["objective"], 30, 55, SMALL, WHITE)

        # Room outline
        pygame.draw.rect(SCREEN, (33, 49, 70), ROOM, 3, border_radius=8)
        for wall in self.level["walls"]:
            pygame.draw.rect(SCREEN, (78, 94, 119), wall, border_radius=5)
            pygame.draw.rect(SCREEN, (110, 130, 158), wall, 2, border_radius=5)

        # Door
        dx, dy = self.level["door"]
        door_colour = GREEN if self.exit_unlocked() else RED
        door_rect = pygame.Rect(dx-17, dy-48, 34, 96)
        pygame.draw.rect(SCREEN, door_colour, door_rect, border_radius=6)
        pygame.draw.circle(SCREEN, DARK, (dx+7, dy), 4)
        self.draw_text("EXIT", dx-22, dy+55, SMALL, door_colour)

        # Laser hazard in level 3
        if self.level_index == 2 and "Security Switch" not in self.completed_items:
            laser_rect = pygame.Rect(int(self.laser_x), 108, 12, 484)
            pygame.draw.rect(SCREEN, RED, laser_rect, border_radius=5)
            pygame.draw.line(SCREEN, (255, 170, 175),
                             (laser_rect.centerx, 108), (laser_rect.centerx, 592), 2)

        # Items / interactables
        for item in self.level_items:
            if not item["active"]:
                continue
            r = item["rect"]
            pygame.draw.rect(SCREEN, item["colour"], r, border_radius=7)
            pygame.draw.rect(SCREEN, WHITE, r, 2, border_radius=7)
            label = SMALL.render(item["name"], True, WHITE)
            SCREEN.blit(label, (r.x - 15, r.y - 25))

        # Player
        pygame.draw.circle(SCREEN, (30, 70, 110), self.player.center, 22)
        pygame.draw.circle(SCREEN, CYAN, self.player.center, 15)
        pygame.draw.circle(SCREEN, WHITE, self.player.center, 5)

        # Bottom HUD
        pygame.draw.rect(SCREEN, PANEL, (0, 600, WIDTH, 50))
        self.draw_text("INVENTORY: " + (", ".join(self.inventory) if self.inventory else "Empty"),
                       20, 613, SMALL, YELLOW)
        near = self.nearby_item()
        if near:
            prompt = f"E - Interact: {near['name']}"
        else:
            door_area = pygame.Rect(dx-35, dy-55, 70, 110)
            prompt = "E - Try Exit" if self.player.inflate(55,55).colliderect(door_area) else "Explore the room"
        self.draw_text(prompt, 690, 613, SMALL, CYAN)

        if self.message_timer > 0 and self.message:
            pygame.draw.rect(SCREEN, (7, 12, 22), (180, 540, 640, 45), border_radius=9)
            pygame.draw.rect(SCREEN, (57, 83, 110), (180, 540, 640, 45), 1, border_radius=9)
            msg = self.message
            if FONT.size(msg)[0] > 610:
                msg = msg[:75] + "..."
            surf = SMALL.render(msg, True, WHITE)
            SCREEN.blit(surf, surf.get_rect(center=(500, 562)))

        if self.puzzle_open:
            self.draw_puzzle()

    def draw_puzzle(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 185))
        SCREEN.blit(overlay, (0, 0))
        pygame.draw.rect(SCREEN, PANEL, (210, 190, 580, 270), border_radius=18)
        pygame.draw.rect(SCREEN, CYAN, (210, 190, 580, 270), 2, border_radius=18)
        self.draw_text(self.puzzle_data[0], 260, 225, TITLE, CYAN)
        self.draw_wrapped(self.puzzle_data[1], pygame.Rect(260, 285, 480, 55), FONT, WHITE)
        pygame.draw.rect(SCREEN, DARK, (260, 365, 480, 52), border_radius=8)
        self.draw_text(self.input_text + ("|" if pygame.time.get_ticks() % 1000 < 500 else ""),
                       280, 375, TITLE, YELLOW)
        self.draw_text("Type answer, press ENTER. Backspace deletes.", 260, 425, SMALL, MUTED)

    def draw_pause(self):
        self.draw_game()
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        SCREEN.blit(overlay, (0, 0))
        self.draw_text("PAUSED", 405, 260, BIG, CYAN)
        self.draw_text("Press ESC to resume", 385, 330, FONT, WHITE)

    def draw_victory(self):
        self.draw_background()
        pygame.draw.rect(SCREEN, PANEL, (150, 110, 700, 430), border_radius=22)
        self.draw_text("LABORATORY ESCAPED!", 230, 185, BIG, GREEN)
        self.draw_text("Congratulations! You completed all five levels.", 250, 280, FONT, WHITE)
        self.draw_text("HCI principles demonstrated:", 330, 345, FONT, CYAN)
        self.draw_text("Visibility • Feedback • Consistency • User Control", 235, 390, SMALL, WHITE)
        self.draw_text("Error Prevention • Recognition rather than Recall", 270, 420, SMALL, WHITE)
        self.draw_text("Press ENTER to return to the main menu", 315, 485, SMALL, YELLOW)

    def run(self):
        running = True
        while running:
            dt = min(CLOCK.tick(FPS) / 1000.0, 0.04)
            keys = pygame.key.get_pressed()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

                elif event.type == pygame.MOUSEBUTTONDOWN and self.state == "menu":
                    if pygame.Rect(370, 355, 260, 58).collidepoint(event.pos):
                        self.state = "playing"
                        self.load_level()

                elif event.type == pygame.KEYDOWN:
                    if self.state == "menu":
                        if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                            self.state = "playing"
                            self.load_level()
                    elif self.state == "playing":
                        if self.puzzle_open:
                            if event.key == pygame.K_RETURN:
                                self.submit_puzzle()
                            elif event.key == pygame.K_BACKSPACE:
                                self.input_text = self.input_text[:-1]
                            elif event.unicode.isprintable() and len(self.input_text) < 12:
                                self.input_text += event.unicode
                        else:
                            if event.key == pygame.K_ESCAPE:
                                self.state = "paused"
                            elif event.key == pygame.K_e:
                                self.interact()
                            elif event.key == pygame.K_r:
                                self.restart_level()
                    elif self.state == "paused":
                        if event.key == pygame.K_ESCAPE:
                            self.state = "playing"
                    elif self.state == "victory":
                        if event.key == pygame.K_RETURN:
                            self.level_index = 0
                            self.load_level()
                            self.state = "menu"

            self.update(dt, keys)

            if self.state == "menu":
                self.draw_menu()
            elif self.state == "playing":
                self.draw_game()
            elif self.state == "paused":
                self.draw_pause()
            elif self.state == "victory":
                self.draw_victory()

            pygame.display.flip()

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()

