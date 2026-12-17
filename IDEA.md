# Idea

One flat padded byte grid, and the search chosen per maze by wall
density, because no single search wins on every maze kind:

- The newline bytes already in the input become the left/right wall
  padding after a `bytes.translate`, and one extra newline row above
  and below pads the top and bottom. Neighbours are `±1` / `±stride`
  index arithmetic with no bounds checks and no wrap-around traps
  (row-end to next-row-start, top row to bottom row), which are exactly
  the edge cases this bounty tests.
- Open grids are answered by Manhattan distance without searching.
- Sparse, lattice, room and random-wall mazes (under 30% walls) are
  where A\* with a Manhattan heuristic shines: it expands roughly the
  path length on a lattice and a narrow band on random walls, instead
  of flooding ~320k cells. The catch is a hidden barrier or sealed
  exit, where A\* would flood the whole grid through a heap; an
  expansion cap (cells/8) bounds that waste and hands over to a flood
  search.
- Perfect mazes and serpentines (42%+ walls) favour plain
  level-by-level BFS over bidirectional search: the frontier is a
  corridor, and the bidirectional visited-distance bookkeeping costs
  more than the halved radius saves.
- Everything in between (looped mazes, denser random walls) gets
  bidirectional BFS expanding the smaller frontier a level at a time,
  which also disposes quickly of a sealed-off start or exit.

Variants measured and rejected on synthetic 320k-cell mazes: A\* alone
(catastrophic on looped mazes and sealed exits), bidirectional alone
(loses to plain BFS on corridors), bit-parallel BFS over Python big
ints (fast per level in C, but the level count is the path length, so
long corridors and perfect mazes blow up), and a queue-with-distance
BFS (slower than level frontiers).
