# maze-shortest-path-py
[![make.fun bounty](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/WaterRainCat/maze-shortest-path-py/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/WaterRainCat/maze-shortest-path-py/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Fastest Python 3.13 maze shortest-path solver for the make.fun bounty
above. `main.py` reads the mazes in `/input/<id>.in` (one or more mazes
separated by a single empty line; `MAKEFUN_INPUT_DIR` /
`MAKEFUN_OUTPUT_DIR` override the directories for local grading) and
writes one answer per maze to `/output/<id>.out`: the number of moves in
a shortest path from `S` to `E`, or `-1` if `E` cannot be reached.

## How it works

The grid is one flat `bytearray`: each row keeps its newline byte, which
is translated to a wall, and one extra wall row is padded above and
below. Neighbours are then plain index arithmetic (`±1`, `±stride`) with
no bounds checks and no wrap-around — every step off the grid or across
a row boundary lands on a padding wall.

Per maze, the search is chosen by wall density:

- **No walls** — the Manhattan distance is exact, returned immediately.
- **Under 30% walls** — A\* with the Manhattan heuristic walks a narrow
  band toward the exit instead of flooding the grid (on an open or
  lattice grid it expands about one cell per move of the path). Its
  expansions are capped; if a hidden barrier makes it expand too much,
  it gives up and a flood search takes over, so the waste is bounded.
- **42% walls or more** — plain level-by-level BFS, which suits perfect
  mazes and serpentine corridors where searching from both ends only
  adds bookkeeping.
- **In between** — bidirectional BFS, expanding the smaller frontier one
  whole level at a time, with visited state in one list of signed ints
  (positive = distance from `S`, negative = distance from `E`).

## Run

```sh
python3 -P -s main.py   # reads /input/<id>.in, writes /output/<id>.out
```

Standard library only, no network.
