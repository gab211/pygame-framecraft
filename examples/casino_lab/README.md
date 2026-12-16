# Casino Lab

A probability laboratory with three independent experiments: sums from two fair six-sided dice, a fair or adjustable-bias coin, and a 37-pocket European single-zero roulette wheel. Animated trials and batch sampling update observed counts and frequencies alongside theoretical probabilities and a convergence plot. Random outcomes use seeded `frameCraftSim` models; animation does not consume random numbers. The roulette animation visualizes the sampled result, not a physical ball simulation.

## Run

From the repository root, install the checkout if needed with `python -m pip install -e .`, then run `python examples/casino_lab/main.py`.

## Controls

- 1/2/3 or Left/Right: choose dice, coin or roulette; Space: run one animated trial; A: toggle automatic trials.
- B: batch 100 trials; N: batch 1,000 trials (without per-trial animation).
- R: reset statistics; S: cycle the reproducible seeds.
- In Coin Lab, Up/Down changes the probability of heads in 5% increments and resets that experiment's statistics.

Each experiment keeps its own state while selected; automatic trials stop when switching experiments. Seed cycling restarts the selected experiment with a reproducible seed. Chart, dice, coin and wheel graphics are procedural `frameCraftGFX` primitives. This is a probability lesson only: there are no stakes, balances, betting or money. From the repository root, run `python examples/casino_lab/main.py` after installing the checkout if needed.