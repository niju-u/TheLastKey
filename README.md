# The Last Key

*Rain. Before anything else, the rain.*

![The Living Room of Vale House](assets/img/living-room/room-base.webp)

You came to Vale House to read a dead man's clocks for an auction catalogue. You remember the gate. You remember a lamp in the hall. You do not remember sitting down.

The house has been empty for years, yet the fire is lit. Every door is locked. And somewhere in the room, a clock is ticking out of time.

**The Last Key** is a point-and-click horror-adventure escape room that plays in your browser. Explore an abandoned Victorian mansion, search what its owners left behind, and work out how to leave.

## Chapter I: The Living Room

The first chapter is complete and playable.

- **Explore** a candlelit room of objects to inspect, search and open.
- **Collect** items, examine them, and find where they belong.
- **Solve** the Clockmaker's Secret and open the door to the Study.
- **Uncover** five optional pieces of evidence about the Vale family and whatever is being wound below the floor.
- **Keep a journal** that records every clue, letter and discovery.
- **Ask for a hint** when you are stuck, but only four times.

Rain on the glass, firelight, thunder and a restless clock set the mood. Best played with headphones, in the dark.

## How to play

Click or tap anything that catches your eye, then choose what to do with it. To use an item, select it in your inventory and then choose an object. On a phone held upright, drag sideways to look around.

| Key | Action |
| --- | --- |
| Tab, Enter | Move between objects and interact |
| 1 to 6 | Select an inventory item |
| J | Journal |
| H | Hint |
| P | Pause |
| Esc | Close, put an item away, or pause |

On the combination lock, use the number or arrow keys, the on-screen keypad, or swipe the wheels.

Your progress saves automatically in your browser, so you can close the page and choose **Continue** later. Settings let you adjust the volume, show a timer, hide object markers, or turn off lightning flashes if you are sensitive to light.

## The mansion

| Chapter | Room | Status |
| --- | --- | --- |
| I | The Living Room | Playable |
| II | The Study | Planned |
| III | The Library | Planned |
| IV | The Basement | Planned |
| V | The Final Chamber | Planned |

The finished story is planned to have at least three endings. The evidence you find will help decide which one you reach.

## Start the game

The game needs a local web server and will not run by opening `index.html` directly. With Python installed, run this in the game folder, then open <http://localhost:8123/>:

```
python -m http.server 8123
```

With Laragon, place the folder in `www` and open <http://localhost/thelastkey/>.

## Credits

Room scenes and item art were rendered in Blender for this game, using furniture models and textures from [Poly Haven](https://polyhaven.com) (CC0). Fonts are Cinzel, Cormorant Garamond and La Belle Aurore (SIL Open Font License). All sound is generated in the browser.
