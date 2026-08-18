# The Corporate Trail

> ⚠️ **This game is currently in active development and playtesting.** Features may be incomplete, unbalanced, or buggy. Expect frequent updates.

A text-based strategy game inspired by the 1985 Apple II Oregon Trail, reimagined for the modern corporate world. Navigate a career from Junior Employee to Executive, managing resources and making decisions through random corporate events — all rendered in a retro pixel-art aesthetic using Python and pygame.

![Menu Screenshot](Corporate_Trail_pictures/Menu.png)

## Gameplay

- **Choose your education** (High School → Master's) which sets difficulty and starting stats
- **Pick a department** (Engineering, Marketing, Sales, Finance)
- **Travel between landmarks** (quarterly reviews, product launches, reorgs, board presentations)
- **Manage 5 resources**: Morale, Energy, Reputation, Network, Budget
- **Face random corporate events** with humorous multi-choice decisions
- **Survive** layoffs, reorgs, burnout, and office politics
- **Reach Executive level** via Internal Promotion (safe) or Jump Ship (risky)

## Requirements

- Python 3.10+
- pygame 2.6+

## Setup

```bash
# Clone the repo
git clone https://github.com/YOUR_USERNAME/corporate-trail.git
cd corporate-trail

# Install dependencies
pip install -r requirements.txt

# Run the game
python -m corporate_trail.main
```

## Controls

All interaction is keyboard-only (no mouse needed):
- **Number keys + Enter** — select menu options
- **Y/N** — yes/no prompts
- **Space Bar** — continue/advance
- **Text entry** — character name input

## Project Structure

```
corporate_trail/
├── main.py              # Entry point and game loop
├── engine/              # Game logic (events, segments, progression, scoring)
├── models/              # Data structures and constants
├── rendering/           # Pygame display (window, text, input, scenes)
├── persistence/         # Save/load and leaderboard
├── data/                # JSON content (events, landmarks, advice, quests)
└── tests/               # Test suite
Corporate_Trail_pictures/  # Pixel art scene images
requirements.txt
```

## How It Maps to Oregon Trail

| Oregon Trail | Corporate Trail |
|---|---|
| Trail travel | Work segments between landmarks |
| Pace (slow/med/fast) | Work intensity (Sustainable/Hustle/Crunch) |
| Rations | Work-Life Balance (Generous PTO/Standard/All-In) |
| Health/food/supplies | Morale, Energy, Reputation, Network, Budget |
| Random trail hazards | Corporate events (6 categories) |
| Forts/supply stops | Landmark resupply (PTO, networking, budget) |
| Hunting mini-game | Side quests (conference talks, mentoring, blogs) |
| River crossings | Landmark challenges (reorgs, budget reviews) |
| Trading | Favor exchanges with coworkers |
| TALK.LIB | Coworker advice system |
| Columbia River vs Barlow | Internal Promotion vs Jump Ship |

## License

MIT
