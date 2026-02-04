import curses
import os
import random
import time

HIGH_SCORE_FILE = os.path.join(os.path.dirname(__file__), "highscores.txt")


def load_high_scores():
    """Load top 10 high scores as list of (name, score) tuples."""
    try:
        with open(HIGH_SCORE_FILE, "r") as f:
            scores = []
            for line in f:
                line = line.strip()
                if line:
                    parts = line.rsplit(",", 1)
                    if len(parts) == 2:
                        name, score = parts
                        scores.append((name, int(score)))
            return scores[:10]
    except (FileNotFoundError, ValueError):
        return []


def save_high_scores(scores):
    """Save top 10 high scores."""
    with open(HIGH_SCORE_FILE, "w") as f:
        for name, score in scores[:10]:
            f.write(f"{name},{score}\n")


def is_top_ten(scores, new_score):
    """Check if score qualifies for top 10."""
    if len(scores) < 10:
        return new_score > 0
    return new_score > scores[-1][1]


def add_score(scores, name, new_score):
    """Add score to list and return sorted top 10."""
    scores.append((name, new_score))
    scores.sort(key=lambda x: x[1], reverse=True)
    return scores[:10]


def get_player_name(stdscr, h, w):
    """Get player name input."""
    curses.noecho()
    stdscr.addstr(h // 2 + 4, w // 2 - 10, "Enter your name: ")
    stdscr.refresh()
    name = ""
    while True:
        key = stdscr.getch()
        if key == ord("\n") or key == curses.KEY_ENTER or key == 10 or key == 13:
            break
        elif key in (curses.KEY_BACKSPACE, 127, 8, curses.KEY_DC):
            if name:
                name = name[:-1]
                # Clear the name area and redraw
                stdscr.addstr(h // 2 + 4, w // 2 + 8, "          ")
                stdscr.addstr(h // 2 + 4, w // 2 + 8, name)
                stdscr.refresh()
        elif 32 <= key <= 126 and len(name) < 10:
            name += chr(key)
            stdscr.addstr(h // 2 + 4, w // 2 + 8, name)
            stdscr.refresh()
    return name if name else "Anonymous"


# Fruit colors: (color_pair_id, name)
FRUIT_COLORS = [
    (4, "red"),  # Apple
    (5, "yellow"),  # Banana
    (6, "green"),  # Pear
    (7, "magenta"),  # Grapes
]
SNAKE_CHAR = "🟢"
RIFLE_CHAR = "🔫"
BULLET_CHAR = "🟫"


def get_quadrant(row, col, mid_h, mid_w):
    """Return which quadrant (0-3) a position is in."""
    if row < mid_h:
        return 0 if col < mid_w else 1
    else:
        return 2 if col < mid_w else 3


def draw_quadrant(stdscr, quadrant, mid_h, mid_w, h, w, color):
    """Fill a quadrant with a background color."""
    if quadrant == 0:
        row_start, row_end = 1, mid_h
        col_start, col_end = 2, mid_w
    elif quadrant == 1:
        row_start, row_end = 1, mid_h
        col_start, col_end = mid_w, w - 2
    elif quadrant == 2:
        row_start, row_end = mid_h, h - 1
        col_start, col_end = 2, mid_w
    else:
        row_start, row_end = mid_h, h - 1
        col_start, col_end = mid_w, w - 2

    for row in range(row_start, row_end):
        for col in range(col_start, col_end, 2):
            try:
                stdscr.addstr(row, col, "  ", curses.color_pair(color))
            except curses.error:
                pass


def check_bullet_collision(snake_head, bullet):
    """Check if snake head collides with a 2x2 bullet."""
    bullet_row, bullet_col = bullet
    head_row, head_col = snake_head
    # Bullet is 2 rows tall and 4 columns wide (2 emojis)
    if (
        bullet_row <= head_row <= bullet_row + 1
        and bullet_col <= head_col <= bullet_col + 3
    ):
        return True
    return False


def show_high_scores(stdscr, scores, h, w):
    """Display the high scores table."""
    stdscr.addstr(h // 2 + 5, w // 2 - 8, "-- TOP SCORES --")
    for i, (name, sc) in enumerate(scores[:10]):
        try:
            stdscr.addstr(h // 2 + 6 + i, w // 2 - 10, f"{i + 1:2}. {name:<10} {sc:>4}")
        except curses.error:
            pass


def main(stdscr):
    curses.curs_set(0)
    stdscr.nodelay(1)
    stdscr.timeout(100)

    high_scores = load_high_scores()

    # Initialize colors
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_YELLOW)  # Warning
    curses.init_pair(2, curses.COLOR_BLACK, curses.COLOR_RED)  # Danger (orange-ish)
    curses.init_pair(3, -1, -1)  # Default/clear
    # Fruit colors
    curses.init_pair(4, curses.COLOR_WHITE, curses.COLOR_RED)  # Apple
    curses.init_pair(5, curses.COLOR_BLACK, curses.COLOR_YELLOW)  # Banana
    curses.init_pair(6, curses.COLOR_BLACK, curses.COLOR_GREEN)  # Pear
    curses.init_pair(7, curses.COLOR_WHITE, curses.COLOR_MAGENTA)  # Grapes

    h, w = stdscr.getmaxyx()
    mid_h = h // 2
    mid_w = (w // 4) * 2  # Keep it even for emoji alignment

    # Initial snake position (middle of screen) - use step of 2 for emoji width
    # Ensure starting column is even for alignment
    start_col = (w // 4) // 2 * 2
    snake = [(h // 4, start_col), (h // 4, start_col - 2), (h // 4, start_col - 4)]
    direction = curses.KEY_RIGHT

    # Initial food positions (multiple fruits) - 2x2 size like bullets
    foods = {}
    for _ in range(5):
        while True:
            col = random.randint(1, (w - 8) // 2) * 2  # Even columns only
            row = random.randint(2, h - 4)  # Leave room for 2x2 size
            pos = (row, col)
            # Check no overlap with snake or other foods
            overlaps = False
            for existing_pos in foods:
                if (
                    abs(pos[0] - existing_pos[0]) < 2
                    and abs(pos[1] - existing_pos[1]) < 4
                ):
                    overlaps = True
                    break
            if pos not in snake and not overlaps:
                break
        foods[pos] = random.choice(FRUIT_COLORS)[0]  # Store color pair id

    score = 0

    # Grill state
    grill_quadrant = None
    grill_warning_time = None
    grill_danger_time = None
    next_grill_time = time.time() + random.uniform(3, 6)

    # Rifles on the right side at different vertical positions
    rifle_col = w - 4
    rifles = [
        {"row": h // 5, "last_shot": time.time()},
        {"row": h // 2, "last_shot": time.time() + 1.3},  # Offset timing
        {"row": h * 4 // 5, "last_shot": time.time() + 2.6},  # Offset timing
    ]

    # Bullets list: each bullet is {row, col}
    bullets = []
    bullet_speed = 4  # columns per second (slow)

    last_bullet_update = time.time()

    while True:
        current_time = time.time()
        key = stdscr.getch()

        # Change direction (prevent reversing)
        if key in [curses.KEY_UP, curses.KEY_DOWN, curses.KEY_LEFT, curses.KEY_RIGHT]:
            if (
                (key == curses.KEY_UP and direction != curses.KEY_DOWN)
                or (key == curses.KEY_DOWN and direction != curses.KEY_UP)
                or (key == curses.KEY_LEFT and direction != curses.KEY_RIGHT)
                or (key == curses.KEY_RIGHT and direction != curses.KEY_LEFT)
            ):
                direction = key

        # Grill logic
        if grill_quadrant is None and current_time >= next_grill_time:
            # Start warning phase
            grill_quadrant = random.randint(0, 3)
            grill_warning_time = current_time
            grill_danger_time = current_time + 3.5  # 3.5 seconds warning

        # Rifle shooting logic - every 4 seconds
        for rifle in rifles:
            if current_time - rifle["last_shot"] >= 4:
                # Shoot a bullet (2x2 size = 2 rows, 4 columns)
                bullets.append({"row": rifle["row"] - 1, "col": rifle_col - 4})
                rifle["last_shot"] = current_time

        # Update bullet positions (speed up at 5 and 25 points)
        if score >= 25:
            bullet_interval = 0.10
        elif score >= 5:
            bullet_interval = 0.15
        else:
            bullet_interval = 0.25
        if current_time - last_bullet_update >= bullet_interval:
            new_bullets = []
            for bullet in bullets:
                bullet["col"] -= 2  # Move left by 2 columns
                if bullet["col"] > 0:  # Keep if still on screen
                    new_bullets.append(bullet)
            bullets = new_bullets
            last_bullet_update = current_time

        # Check bullet collision with snake
        for bullet in bullets:
            if check_bullet_collision(snake[0], (bullet["row"], bullet["col"])):
                # Game over - hit by bullet
                stdscr.nodelay(0)
                stdscr.clear()
                stdscr.addstr(h // 2, w // 2 - 5, "GAME OVER")
                stdscr.addstr(h // 2 + 1, w // 2 - 7, f"Final Score: {score}")
                stdscr.addstr(h // 2 + 2, w // 2 - 6, "Hit by bullet!")
                if is_top_ten(high_scores, score):
                    stdscr.addstr(h // 2 + 3, w // 2 - 8, "NEW TOP 10 SCORE!")
                    stdscr.refresh()
                    name = get_player_name(stdscr, h, w)
                    high_scores = add_score(high_scores, name, score)
                    save_high_scores(high_scores)
                show_high_scores(stdscr, high_scores, h, w)
                stdscr.refresh()
                stdscr.getch()
                return

        # Clear screen and redraw quadrants
        stdscr.clear()

        # Draw grill zones
        if grill_quadrant is not None:
            if current_time >= grill_danger_time:
                # Danger phase - orange/red, kills snake
                draw_quadrant(stdscr, grill_quadrant, mid_h, mid_w, h, w, 2)

                # Check if snake head is in danger zone
                head_quadrant = get_quadrant(snake[0][0], snake[0][1], mid_h, mid_w)
                if head_quadrant == grill_quadrant:
                    break  # Snake dies

                # Danger lasts 3 seconds then resets
                if current_time >= grill_danger_time + 3:
                    grill_quadrant = None
                    grill_warning_time = None
                    grill_danger_time = None
                    next_grill_time = current_time + random.uniform(3, 6)
            else:
                # Warning phase - yellow, safe
                draw_quadrant(stdscr, grill_quadrant, mid_h, mid_w, h, w, 1)

        # Draw rifles on the right side
        for rifle in rifles:
            try:
                stdscr.addstr(rifle["row"], rifle_col, RIFLE_CHAR)
            except curses.error:
                pass

        # Draw bullets (2x2 square = 2 rows, 2 emojis wide)
        for bullet in bullets:
            for r in range(2):
                for c in range(2):
                    try:
                        stdscr.addstr(
                            bullet["row"] + r, bullet["col"] + c * 2, BULLET_CHAR
                        )
                    except curses.error:
                        pass

        # Calculate new head position (horizontal moves by 2 for emoji width)
        head = snake[0]
        if direction == curses.KEY_UP:
            new_head = (head[0] - 1, head[1])
        elif direction == curses.KEY_DOWN:
            new_head = (head[0] + 1, head[1])
        elif direction == curses.KEY_LEFT:
            new_head = (head[0], head[1] - 2)
        elif direction == curses.KEY_RIGHT:
            new_head = (head[0], head[1] + 2)

        # Check collisions with walls and self
        if (
            new_head[0] <= 0
            or new_head[0] >= h - 1
            or new_head[1] <= 0
            or new_head[1] >= w - 2
            or new_head in snake
        ):
            break

        snake.insert(0, new_head)

        # Check if in danger zone after moving
        if grill_quadrant is not None and current_time >= grill_danger_time:
            head_quadrant = get_quadrant(snake[0][0], snake[0][1], mid_h, mid_w)
            if head_quadrant == grill_quadrant:
                break

        # Check if food eaten (2x2 food collision)
        eaten_food = None
        for food_pos in foods:
            # Food is 2x2, check if snake head is within the food area
            if (
                food_pos[0] <= new_head[0] <= food_pos[0] + 1
                and food_pos[1] <= new_head[1] <= food_pos[1] + 3
            ):
                eaten_food = food_pos
                break

        if eaten_food:
            score += 1
            del foods[eaten_food]

            # Check for win condition
            if score >= 38:
                stdscr.nodelay(0)
                stdscr.clear()
                stdscr.addstr(h // 2 - 1, w // 2 - 8, "YOU ARE THE ONE")
                stdscr.addstr(h // 2 + 1, w // 2 - 5, "YOU WIN!")
                stdscr.addstr(h // 2 + 3, w // 2 - 7, f"Final Score: {score}")
                stdscr.refresh()
                stdscr.getch()
                return
            # Spawn a new fruit at a different location
            while True:
                col = random.randint(1, (w - 8) // 2) * 2  # Even columns only
                row = random.randint(2, h - 4)  # Leave room for 2x2 size
                pos = (row, col)
                # Check no overlap with snake or other foods
                overlaps = False
                for existing_pos in foods:
                    if (
                        abs(pos[0] - existing_pos[0]) < 2
                        and abs(pos[1] - existing_pos[1]) < 4
                    ):
                        overlaps = True
                        break
                if pos not in snake and not overlaps:
                    break
            foods[pos] = random.choice(FRUIT_COLORS)[0]  # Store color pair id
        else:
            snake.pop()

        # Draw foods as 2x2 colored blocks
        for pos, color_id in foods.items():
            try:
                stdscr.addstr(pos[0], pos[1], "    ", curses.color_pair(color_id))
                stdscr.addstr(pos[0] + 1, pos[1], "    ", curses.color_pair(color_id))
            except curses.error:
                pass

        # Draw snake
        for segment in snake:
            try:
                stdscr.addstr(segment[0], segment[1], SNAKE_CHAR)
            except curses.error:
                pass

        stdscr.addstr(0, 2, f" Score: {score} ")
        stdscr.refresh()

    # Game over
    stdscr.nodelay(0)
    stdscr.clear()
    stdscr.addstr(h // 2, w // 2 - 5, "GAME OVER")
    stdscr.addstr(h // 2 + 1, w // 2 - 7, f"Final Score: {score}")
    if is_top_ten(high_scores, score):
        stdscr.addstr(h // 2 + 3, w // 2 - 8, "NEW TOP 10 SCORE!")
        stdscr.refresh()
        name = get_player_name(stdscr, h, w)
        high_scores = add_score(high_scores, name, score)
        save_high_scores(high_scores)
    show_high_scores(stdscr, high_scores, h, w)
    stdscr.refresh()
    stdscr.getch()


if __name__ == "__main__":
    curses.wrapper(main)
