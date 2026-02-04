# Snake Game

A terminal-based snake game with extra challenges built in Python using curses.

## Features

- Classic snake gameplay with arrow key controls
- Multiple colorful fruits to collect
- **Grill zones**: Screen splits into 4 quadrants that randomly heat up - yellow means warning, red means danger!
- **Rifles**: 3 rifles on the right side shoot slow-moving bullets you must dodge
- **Difficulty scaling**: Bullets speed up at 5 and 25 points
- **Win condition**: Reach 38 points to win and see "You are the one!"
- **Top 10 leaderboard**: High scores saved locally with player names

## Requirements

- Python 3.x
- A terminal that supports curses (macOS, Linux, or Windows with WSL)

## How to Play

```bash
python3 snake.py
```

## Controls

- **Arrow keys**: Move the snake
- **Avoid**: Walls, yourself, red grill zones, and bullets
- **Collect**: Colored fruit blocks to score points

## Screenshots

```
🟢🟢🟢  ←  Snake
████    ←  Fruit (colored blocks)
🟫🟫    ←  Bullets
🔫      ←  Rifles
```

## License

MIT
