---
title: "A Small Guide to Invariants"
date: 8 Sep 2026
tags: ["problem solving", "number theory"]
author: Michael Zegar
read_time: 7 min read
---

## The idea

An **invariant** is a quantity that survives a process unchanged. This sounds
simple, but it is one of the most useful ways to turn a long sequence of moves
into a short proof.

<aside>
The best invariant is usually not the most complicated one. Start by checking
parity, a sum, a product, or a coloring before reaching for anything more exotic.
</aside>

Suppose a puzzle lets us replace two numbers by their difference. The numbers
may change dramatically, but the parity of their sum can remain fixed. Once we
identify that fixed quantity, we can often prove that a proposed final state is
impossible without simulating a single move.

> [!definition]
> An **invariant** is a property of a state that has the same value before and
> after every allowed move.

## A warm-up

Consider a board with an integer written in every square. A move adds `1` to
two neighboring squares. The total sum changes, but its parity does not:

$$
\Delta S = 1 + 1 = 2 \equiv 0 \pmod 2.
$$

So a board with an even sum can never become a board with an odd sum.

> [!tip]
> When searching for an invariant, write down what one move changes. If the
> change always vanishes modulo some number, that modulus is a promising place
> to look.

<aside>
Modulo $2$ is just parity. Modulo $3$ or modulo $4$ can reveal a finer
obstruction when parity is too weak.
</aside>

The same reasoning works for a sequence of moves. If the initial value is
$S_0$ and every move changes it by an even number, then

$$
S_n \equiv S_0 \pmod 2
$$

for every reachable state.

## A complete example

Color a chessboard like a checkerboard. Removing one domino always removes
one square of each color. Therefore, a board with unequal numbers of black
and white squares cannot be tiled completely by dominoes.

> [!proof]
> Each domino covers two edge-sharing squares, and edge-sharing squares have
> opposite colors. The difference between the number of black and white squares
> therefore remains zero after every domino is placed. If the board begins with
> a nonzero difference, a complete tiling is impossible.

The proof is short because the coloring turns geometry into bookkeeping. The
invariant is not the exact location of every square; it is only the difference
between the two color counts.

<aside>
This is why coloring arguments are so common in olympiad problems: a local move
often has a global effect that is easy to count.
</aside>

## What to check in practice

1. Describe one legal move precisely.
2. List simple quantities it changes.
3. Test parity, residues, signs, and colorings.
4. Prove that your candidate survives **every** move.
5. Compare the invariant of the initial state with the target state.

For example, the following Python function checks the parity invariant from the
warm-up:

```python
def preserves_even_sum(board, moves):
    before = sum(board) % 2
    for left, right in moves:
        board[left] += 1
        board[right] += 1
    return before == sum(board) % 2
```

> [!warning]
> Checking a few examples is not a proof of invariance. The crucial step is to
> show that the quantity survives an arbitrary legal move.

## Final thought

Invariants are a way of refusing to be distracted by motion. The state changes,
but one carefully chosen shadow of the state does not. Once that shadow is
visible, impossibility proofs often become almost mechanical.
