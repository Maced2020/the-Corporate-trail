"""Corporate Trail - Main entry point and game loop.

A text-based strategy game inspired by Oregon Trail, reimagined for the
modern corporate world. Navigate a career from Junior Employee to Executive,
facing random corporate events that test your resources and decision-making.

Rendered in a retro Apple II aesthetic using Python and pygame.
"""

import sys
from pathlib import Path

import pygame

from corporate_trail.engine.event_system import get_available_choices, resolve_event
from corporate_trail.engine.final_path import calculate_jump_ship_probability
from corporate_trail.engine.game_engine import GameEngine
from corporate_trail.engine.loss_conditions import should_offer_quit, check_loss_conditions
from corporate_trail.engine.scoring import calculate_final_score
from corporate_trail.models.constants import (
    CAREER_LEVEL_MAX,
    INTERNAL_PROMOTION_BUDGET_THRESHOLD,
    INTERNAL_PROMOTION_NETWORK_THRESHOLD,
    INTERNAL_PROMOTION_REP_THRESHOLD,
)
from corporate_trail.models.events import Education, Pace, WorkLifeBalance
from corporate_trail.models.game_state import GameState
from corporate_trail.persistence.leaderboard import add_to_leaderboard, load_leaderboard
from corporate_trail.persistence.save_load import load_game, save_game
from corporate_trail.rendering.game_window import GameWindow
from corporate_trail.rendering.input_handler import InputHandler
from corporate_trail.rendering.scene_system import SceneSystem
from corporate_trail.rendering.text_renderer import TextRenderer


# --- File paths ---
ASSETS_DIR = Path(__file__).resolve().parent.parent / "Corporate_Trail_pictures"
SAVE_FILE = Path.home() / ".corporate_trail_save.json"
LEADERBOARD_FILE = Path.home() / ".corporate_trail_leaderboard.json"


# --- Narrative text ---
INTRO_NARRATIVE = (
    "Welcome to The Corporate Trail. You've just been hired at MegaCorp Inc.\n"
    "Your goal: climb from {level_name} to Executive before time runs out.\n"
    "Manage your Morale, Energy, Reputation, Network, and Budget wisely.\n"
    "The corporate world is full of surprises... some good, some terrible.\n"
    "Good luck, {name}. You'll need it."
)

LEVEL_NAMES = {
    1: "Junior Employee",
    2: "Mid-Level Professional",
    3: "Senior Individual Contributor",
    4: "Director",
    5: "Executive",
}

ENDING_NARRATIVES = {
    "burnout": (
        "You've burned out. The endless meetings, the impossible deadlines, "
        "the 3 AM Slack messages... it was all too much. You quit and opened "
        "a small bookstore by the sea. Sometimes you wonder what might have been."
    ),
    "fired": (
        "Your reputation hit rock bottom. HR scheduled 'a quick chat' that lasted "
        "exactly 4 minutes. They handed you a box and escorted you to the parking lot. "
        "At least your plants survived."
    ),
    "laid_off": (
        "The reorg claimed you. Your position was 'eliminated' — corporate speak for "
        "'we needed to hit a headcount number.' Your badge stopped working at 5 PM sharp."
    ),
    "career_plateau": (
        "Eighty weeks and still at the same level. The company was acquired, "
        "and all mid-level positions were 'consolidated.' Your LinkedIn updated itself."
    ),
    "quit": (
        "You chose to walk away. Life's too short to spend in conference rooms "
        "debating the color of a button. Your resignation letter was one sentence: "
        "'I deserve better than this.'"
    ),
    "promoted_internally": (
        "You did it! Through years of careful relationship building, strategic moves, "
        "and surviving countless reorgs, you've been promoted to Executive. "
        "You have a corner office, an executive assistant, and a parking spot with your name on it. "
        "Congratulations — you've beaten The Corporate Trail!"
    ),
    "jumped_ship": (
        "You took the leap of faith and jumped to a competitor as their new VP. "
        "The risk paid off spectacularly. Your former colleagues are still in meetings "
        "about the meeting they had about your departure. You win!"
    ),
    "left_without_safety_net": (
        "You jumped ship... but the parachute didn't open. The new company's offer "
        "fell through at the last minute. No job, no network, no safety net. "
        "At least you have a great story for your memoir."
    ),
    "passed_over": (
        "You were passed over for the final promotion. Someone with better connections "
        "and a shinier resume swooped in at the last minute. The corporate ladder "
        "has a glass ceiling, and you just hit it face-first."
    ),
}


def main() -> None:
    """Launch Corporate Trail — main menu loop."""
    # Initialize pygame and subsystems
    window = GameWindow()
    scene_system = SceneSystem(ASSETS_DIR)
    input_handler = InputHandler()
    # Non-gameplay text renderer (menu, character creation, game over) uses full area
    text_renderer = TextRenderer(window.screen, window.full_text_area_rect)
    # Gameplay text renderer uses the smaller area below the status bar
    gameplay_text_renderer = TextRenderer(window.screen, window.text_area_rect)

    # Main menu loop
    while True:
        choice = show_main_menu(window, scene_system, text_renderer, input_handler)

        if choice == 1:
            # Start new game — delete any existing save first
            if SAVE_FILE.exists():
                SAVE_FILE.unlink()
            run_new_game(window, scene_system, text_renderer, gameplay_text_renderer, input_handler)
        elif choice == 2:
            # Resume saved game
            run_resume_game(window, scene_system, text_renderer, gameplay_text_renderer, input_handler)
        elif choice == 3:
            # Understand the rules
            show_rules(window, scene_system, text_renderer, input_handler)
        elif choice == 4:
            # View leaderboard
            show_leaderboard(window, scene_system, text_renderer, input_handler)
        elif choice == 5:
            # Quit
            pygame.quit()
            sys.exit(0)


# =============================================================================
# MAIN MENU
# =============================================================================


def show_main_menu(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
) -> int:
    """Display main menu and return player choice (1-5).
    
    Menu uses full-screen background image with text rendered on top.
    """
    window.clear()

    # Load menu background and scale to full window (800x600)
    menu_path = ASSETS_DIR / "Menu.png"
    if menu_path.exists():
        menu_bg = pygame.image.load(str(menu_path)).convert()
        menu_bg = pygame.transform.scale(menu_bg, (800, 600))
    else:
        menu_bg = pygame.Surface((800, 600))
        menu_bg.fill((26, 26, 46))

    # Blit full-screen background
    window.screen.blit(menu_bg, (0, 0))

    # Render menu text directly on top of the image (gold text)
    font = pygame.font.Font(None, 32)
    menu_items = [
        "You may:",
        "",
        "  1. Start your career",
        "  2. Resume saved game",
        "  3. Understand the rules",
        "  4. View leaderboard",
        "  5. Quit",
        "",
        "What is your choice?",
    ]

    y_start = 260  # Slightly higher to fit 5 options
    for i, item in enumerate(menu_items):
        text_surface = font.render(item, True, (255, 215, 0))  # Gold
        window.screen.blit(text_surface, (80, y_start + i * 33))

    # Draw input area at bottom — dark box with cursor
    input_rect = pygame.Rect(60, 560, 680, 30)
    pygame.draw.rect(window.screen, (0, 0, 0), input_rect)
    pygame.draw.rect(window.screen, (255, 215, 0), input_rect, 1)

    window.flip()

    return input_handler.get_numbered_choice(5, window.screen, text_renderer)


def show_rules(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
) -> None:
    """Display rules screen with multiple pages over a solid dark background."""

    font = pygame.font.Font(None, 22)
    gold = (255, 215, 0)
    white = (255, 255, 255)
    bg_color = (26, 26, 46)

    # Page 1: Overview and resources
    page1 = [
        "RULES OF THE CORPORATE TRAIL",
        "",
        "Goal: Climb from Junior Employee to Executive before 80 weeks.",
        "",
        "You manage 5 resources:",
        "  Morale   (0 = burnout, game over)",
        "  Energy   (0 = forced 1-week rest)",
        "  Reputation (0 = fired, game over)",
        "  Network  (contacts that unlock options and protect you)",
        "  Budget   (needed for certain choices and side quests)",
        "",
        "If all resources stay above 50%, you get a Thriving Bonus:",
        "  +25% boost to gains from positive events.",
        "",
        "At Landmarks you can: resupply (PTO, network, budget),",
        "do side quests, trade favors, or talk to coworkers for hints.",
        "Some landmarks have mandatory challenges.",
        "",
        "Reach Level 5 and choose: Internal Promotion (safe) or",
        "Jump Ship (risky). Beware layoffs, reorgs, and stagnation!",
    ]

    # Page 2: Pace and WLB (condensed to fit)
    page2 = [
        "PACE (how hard you push each segment):",
        "",
        "  Sustainable: 4 weeks, -5 Energy, no Morale drain.",
        "    Fewer events (1-2). Slow but safe.",
        "",
        "  Hustle: 3 weeks, -15 Energy, -5 Morale.",
        "    More events (2-3). Faster, moderate risk.",
        "",
        "  Crunch: 2 weeks, -25 Energy, -15 Morale.",
        "    Many events (3-4). Fastest but brutal.",
        "    3+ consecutive adds extra -5 Morale per segment.",
        "",
        "WORK-LIFE BALANCE (how you recover):",
        "",
        "  Generous PTO: -10 Morale drain, +5 Energy recovery.",
        "    Slows reputation gains from events.",
        "",
        "  Standard Hours: No modifiers. Balanced.",
        "",
        "  All-In: +10 Morale drain, -5 Energy.",
        "    Boosts reputation gains from events.",
    ]

    pages = [page1, page2]

    for page_idx, page_lines in enumerate(pages):
        # Fill entire screen with solid dark background
        window.screen.fill(bg_color)

        # Render the lines
        y_start = 40
        line_spacing = 24
        for i, line in enumerate(page_lines):
            if line.startswith("RULES") or line.startswith("PACE") or line.startswith("WORK-LIFE"):
                color = gold
            else:
                color = white
            text_surface = font.render(line, True, color)
            window.screen.blit(text_surface, (60, y_start + i * line_spacing))

        # Footer
        footer = f"Page {page_idx + 1} of {len(pages)} — Press SPACE BAR to continue"
        footer_surface = font.render(footer, True, gold)
        window.screen.blit(footer_surface, (60, 565))

        window.flip()
        input_handler.wait_for_key(window.screen)


# =============================================================================
# CHARACTER CREATION
# =============================================================================


def run_character_creation(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
) -> tuple[str, Education, str]:
    """Character creation flow. Returns (name, education, department)."""

    # Show commute scene for character creation
    commute_scene = scene_system.get_scene_for_context(
        {"type": "segment", "name": "commute"}
    )

    # Step 1: Get character name
    window.clear()
    window.render_scene(commute_scene)
    window.render_divider("CHARACTER CREATION")
    text_renderer.clear_text_area()
    text_renderer.render_text(
        "Welcome to MegaCorp Inc.! Let's set up your profile.",
        TextRenderer.DARK_NAVY,
        (20, 20),
    )
    text_renderer.render_text(
        "Enter your name:", TextRenderer.DARK_NAVY, (20, 50)
    )
    window.flip()

    name = input_handler.get_text_input(window.screen, text_renderer, max_length=20)

    # Step 2: Choose education
    window.clear()
    window.render_scene(commute_scene)
    window.render_divider("CHOOSE YOUR EDUCATION")
    text_renderer.clear_text_area()
    text_renderer.render_text(
        f"Nice to meet you, {name}! What's your background?",
        TextRenderer.DARK_NAVY,
        (20, 20),
    )
    text_renderer.render_text(
        "1. High School Diploma  (Hard mode: low stats, high scoring multiplier)",
        TextRenderer.DARK_NAVY,
        (20, 55),
    )
    text_renderer.render_text(
        "2. Associate Degree     (Medium-Hard: balanced stats)",
        TextRenderer.DARK_NAVY,
        (20, 80),
    )
    text_renderer.render_text(
        "3. Bachelor's Degree    (Standard: good starting stats)",
        TextRenderer.DARK_NAVY,
        (20, 105),
    )
    text_renderer.render_text(
        "4. Master's Degree      (Easy mode: start at Level 2, low score multiplier)",
        TextRenderer.DARK_NAVY,
        (20, 130),
    )
    window.flip()

    edu_choice = input_handler.get_numbered_choice(4, window.screen, text_renderer)
    education_map = {
        1: Education.HIGH_SCHOOL,
        2: Education.ASSOCIATE,
        3: Education.BACHELOR,
        4: Education.MASTER,
    }
    education = education_map[edu_choice]

    # Step 3: Choose department
    window.clear()
    window.render_scene(commute_scene)
    window.render_divider("CHOOSE YOUR DEPARTMENT")
    text_renderer.clear_text_area()
    text_renderer.render_text(
        "Which department will you join?", TextRenderer.DARK_NAVY, (20, 20)
    )
    text_renderer.render_text(
        "1. Engineering  (Technical challenges, high-stakes projects)",
        TextRenderer.DARK_NAVY,
        (20, 55),
    )
    text_renderer.render_text(
        "2. Marketing    (Social events, reputation-focused)",
        TextRenderer.DARK_NAVY,
        (20, 80),
    )
    text_renderer.render_text(
        "3. Sales        (High volatility, fast promotion opportunities)",
        TextRenderer.DARK_NAVY,
        (20, 105),
    )
    text_renderer.render_text(
        "4. Finance      (Budget management, organizational politics)",
        TextRenderer.DARK_NAVY,
        (20, 130),
    )
    window.flip()

    dept_choice = input_handler.get_numbered_choice(4, window.screen, text_renderer)
    department_map = {1: "Engineering", 2: "Marketing", 3: "Sales", 4: "Finance"}
    department = department_map[dept_choice]

    return name, education, department


def show_intro_screen(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
) -> None:
    """Display starting stats and intro narrative with larger, centered text."""
    state = engine.state
    commute_scene = scene_system.get_scene_for_context(
        {"type": "segment", "name": "commute"}
    )

    window.clear()
    window.render_scene(commute_scene)
    window.render_divider("YOUR CORPORATE JOURNEY BEGINS")
    text_renderer.clear_text_area()

    level_name = LEVEL_NAMES.get(state.career_level, "Employee")
    intro = INTRO_NARRATIVE.format(name=state.player_name, level_name=level_name)
    lines = intro.split("\n")

    # Use a larger font for the intro and render centered
    intro_font = pygame.font.Font(None, 24)
    text_area_rect = text_renderer.text_area_rect
    line_spacing = 24

    for i, line in enumerate(lines):
        if line.strip() == "":
            continue
        text_surface = intro_font.render(line, True, TextRenderer.DARK_NAVY)
        # Center horizontally in the text area
        text_x = text_area_rect.x + (text_area_rect.width - text_surface.get_width()) // 2
        text_y = text_area_rect.y + 10 + i * line_spacing
        window.screen.blit(text_surface, (text_x, text_y))

    # Show starting stats centered
    stats_y = text_area_rect.y + 10 + len(lines) * line_spacing + 10
    stats_text = (
        f"Morale: {state.resources.morale}  |  Energy: {state.resources.energy}  |  "
        f"Rep: {state.resources.reputation}  |  Network: {state.resources.network}  |  "
        f"Budget: {state.resources.budget}"
    )
    stats_surface = intro_font.render(stats_text, True, TextRenderer.DARK_NAVY)
    stats_x = text_area_rect.x + (text_area_rect.width - stats_surface.get_width()) // 2
    window.screen.blit(stats_surface, (stats_x, stats_y))

    # Press any key centered at bottom
    prompt_text = "Press SPACE BAR to begin..."
    prompt_surface = intro_font.render(prompt_text, True, TextRenderer.DARK_NAVY)
    prompt_x = text_area_rect.x + (text_area_rect.width - prompt_surface.get_width()) // 2
    window.screen.blit(prompt_surface, (prompt_x, stats_y + 40))

    window.flip()

    input_handler.wait_for_key(window.screen)


# =============================================================================
# MAIN GAME LOOP
# =============================================================================


def run_new_game(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    gameplay_text_renderer: TextRenderer,
    input_handler: InputHandler,
) -> None:
    """Run a new game from character creation to game over."""
    name, education, department = run_character_creation(
        window, scene_system, text_renderer, input_handler
    )

    engine = GameEngine()
    engine.start_new_game(name, education, department)

    show_intro_screen(window, scene_system, text_renderer, input_handler, engine)

    run_game_loop(window, scene_system, text_renderer, gameplay_text_renderer, input_handler, engine)


def run_resume_game(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    gameplay_text_renderer: TextRenderer,
    input_handler: InputHandler,
) -> None:
    """Attempt to load a saved game and resume."""
    state = load_game(SAVE_FILE)

    if state is None:
        # Show error
        window.clear()
        menu_scene = scene_system.get_scene_for_context({"type": "menu"})
        window.render_scene(menu_scene)
        window.render_divider("LOAD FAILED")
        text_renderer.clear_text_area()
        text_renderer.render_text(
            "No saved game found or save file is corrupted.",
            TextRenderer.DARK_NAVY,
            (20, 40),
        )
        text_renderer.render_text(
            "Press SPACE BAR to return to menu...",
            TextRenderer.DARK_NAVY,
            (20, 80),
        )
        window.flip()
        input_handler.wait_for_key(window.screen)
        return

    # Create engine and inject loaded state
    engine = GameEngine(seed=state.seed)
    engine.state = state

    run_game_loop(window, scene_system, text_renderer, gameplay_text_renderer, input_handler, engine)


def run_game_loop(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    gameplay_text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
) -> None:
    """Main game state machine loop."""
    state = engine.state

    while not state.game_over:
        # Check if we've arrived at a landmark (segments_remaining == 0)
        if state.segments_remaining <= 0:
            # Arrive at landmark
            arrived = handle_landmark(
                window, scene_system, gameplay_text_renderer, input_handler, engine
            )
            if arrived == "save_quit":
                return  # Return to menu
            if state.game_over:
                break
            continue

        # --- SEGMENT START ---
        result = handle_segment(
            window, scene_system, gameplay_text_renderer, input_handler, engine
        )
        if result == "quit":
            # Player chose to quit (morale < 20 option)
            state.game_over = True
            state.ending_type = "quit"
            break
        if state.game_over:
            break

    # --- GAME OVER --- (uses full text area, no status bar)
    show_game_over(window, scene_system, text_renderer, input_handler, engine)


# =============================================================================
# SEGMENT HANDLING
# =============================================================================


def handle_segment(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
) -> str:
    """Handle one segment: pace/WLB selection, events, resolution.

    Returns "quit" if player chose to quit, otherwise "continue".
    """
    state = engine.state

    # Show segment travel scene based on career level
    segment_scene = scene_system.get_scene_for_context(
        {"type": "segment", "level": state.career_level}
    )

    # Check if quit option should be offered (morale < 20)
    offer_quit = should_offer_quit(state)

    # Show pace choices (status bar is always visible via render_game_screen)
    window.render_game_screen(state, segment_scene, "CHOOSE YOUR PACE")

    y_offset = 10
    text_renderer.render_text(
        "How hard will you work this segment?",
        TextRenderer.DARK_NAVY,
        (20, y_offset),
    )
    y_offset += 30
    text_renderer.render_text(
        "1. Sustainable (4 weeks, low drain, fewer events)",
        TextRenderer.DARK_NAVY,
        (20, y_offset),
    )
    y_offset += 25
    text_renderer.render_text(
        "2. Hustle (3 weeks, moderate drain, more events)",
        TextRenderer.DARK_NAVY,
        (20, y_offset),
    )
    y_offset += 25
    text_renderer.render_text(
        "3. Crunch (2 weeks, heavy drain, many events)",
        TextRenderer.DARK_NAVY,
        (20, y_offset),
    )

    max_pace_choice = 3
    if offer_quit:
        y_offset += 25
        text_renderer.render_text(
            "4. Quit your job (morale is dangerously low)",
            TextRenderer.RED,
            (20, y_offset),
        )
        max_pace_choice = 4

    window.flip()

    pace_choice = input_handler.get_numbered_choice(
        max_pace_choice, window.screen, text_renderer
    )

    if pace_choice == 4 and offer_quit:
        return "quit"

    pace_map = {1: Pace.SUSTAINABLE, 2: Pace.HUSTLE, 3: Pace.CRUNCH}
    pace = pace_map[pace_choice]

    # Show WLB choices
    window.render_game_screen(state, segment_scene, "WORK-LIFE BALANCE")
    text_renderer.render_text(
        "Set your Work Life Balance:", TextRenderer.DARK_NAVY, (20, 10)
    )
    text_renderer.render_text(
        "1. Generous PTO (less morale drain, slower rep gains)",
        TextRenderer.DARK_NAVY,
        (20, 40),
    )
    text_renderer.render_text(
        "2. Standard Hours (balanced)", TextRenderer.DARK_NAVY, (20, 65)
    )
    text_renderer.render_text(
        "3. All-In (more morale drain, faster rep gains)",
        TextRenderer.DARK_NAVY,
        (20, 90),
    )
    window.flip()

    wlb_choice = input_handler.get_numbered_choice(3, window.screen, text_renderer)
    wlb_map = {
        1: WorkLifeBalance.GENEROUS_PTO,
        2: WorkLifeBalance.STANDARD,
        3: WorkLifeBalance.ALL_IN,
    }
    wlb = wlb_map[wlb_choice]

    # Execute segment
    segment_result = engine.begin_segment(pace, wlb)

    # Show segment summary
    window.render_game_screen(
        state, segment_scene,
        f"SEGMENT COMPLETE — {segment_result.weeks} weeks passed",
    )
    text_renderer.render_text(
        f"{segment_result.weeks} weeks passed. "
        f"Energy drain: -{segment_result.energy_drain}, "
        f"Morale drain: -{segment_result.morale_drain}",
        TextRenderer.DARK_NAVY,
        (20, 10),
    )

    if segment_result.forced_rest:
        text_renderer.render_text(
            "You collapsed from exhaustion! Forced 1-week rest.",
            TextRenderer.RED,
            (20, 35),
        )

    event_count = len(segment_result.events)
    if event_count > 1:
        text_renderer.render_text(
            f"{event_count} events fired this segment.",
            TextRenderer.DARK_NAVY,
            (20, 60),
        )
    elif event_count == 1:
        text_renderer.render_text(
            "1 event fired this segment.",
            TextRenderer.DARK_NAVY,
            (20, 60),
        )
    else:
        text_renderer.render_text(
            "A quiet segment. No events this time.",
            TextRenderer.DARK_NAVY,
            (20, 60),
        )

    text_renderer.render_text(
        "Press SPACE BAR to continue...", TextRenderer.DARK_NAVY, (20, 90)
    )
    window.flip()
    input_handler.wait_for_key(window.screen)

    # Process each event that fired
    for fired_event in segment_result.events:
        if state.game_over:
            break
        handle_event(
            window, scene_system, text_renderer, input_handler, engine, fired_event
        )

    return "continue"


def handle_event(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
    fired_event,
) -> None:
    """Handle a single fired event: show, get choice, resolve, show outcome."""
    state = engine.state
    event = fired_event.event

    # Show event scene
    event_scene = scene_system.get_scene_for_context(
        {"type": "event", "name": event.scene_key}
    )

    window.render_game_screen(state, event_scene, f"EVENT: {event.name}")

    # Show event description
    text_renderer.render_bordered_box(event.description, 10, 5, 760)

    window.flip()
    pygame.time.wait(500)

    # Get available choices (filtered by player state)
    available_choices = get_available_choices(event, state)

    if not available_choices:
        # Rare edge case: no choices available
        text_renderer.render_text(
            "No options available. The event passes without action.",
            TextRenderer.DARK_NAVY,
            (20, 200),
        )
        text_renderer.render_text(
            "Press SPACE BAR...", TextRenderer.DARK_NAVY, (20, 230)
        )
        window.flip()
        input_handler.wait_for_key(window.screen)
        return

    # Show choices
    window.render_game_screen(state, event_scene, f"EVENT: {event.name}")
    text_renderer.render_bordered_box(event.description, 10, 5, 760)

    choice_y = 110
    for i, choice in enumerate(available_choices):
        text_renderer.render_text(
            f"{i + 1}. {choice.description}",
            TextRenderer.DARK_NAVY,
            (20, choice_y + i * 25),
        )
    window.flip()

    # Get player choice
    choice_idx = input_handler.get_numbered_choice(
        len(available_choices), window.screen, text_renderer
    )

    # Find the original index in event.choices for resolve_event
    chosen = available_choices[choice_idx - 1]
    original_index = event.choices.index(chosen)

    # Resolve the event
    outcome = resolve_event(event, original_index, state, engine.rng)

    # Apply deltas to state resources
    for resource_name, delta in outcome.deltas.items():
        if hasattr(state.resources, resource_name):
            current = getattr(state.resources, resource_name)
            setattr(state.resources, resource_name, current + delta)
    state.resources.clamp()

    # Check loss conditions after event resolution
    from corporate_trail.engine.loss_conditions import check_loss_conditions
    loss = check_loss_conditions(state)
    if loss is not None:
        state.game_over = True
        state.ending_type = loss

    # Show outcome
    outcome_type = "Primary" if outcome.was_primary else "Secondary"
    window.render_game_screen(state, event_scene, f"OUTCOME ({outcome_type})")

    # Show narrative text above stat changes
    if outcome.was_primary:
        narrative = chosen.primary_narrative if chosen.primary_narrative else ""
    else:
        narrative = chosen.secondary_narrative if chosen.secondary_narrative else ""

    next_y = 10
    if narrative:
        text_renderer.render_bordered_box(narrative, 10, 5, 760)
        next_y = 70

    # Show stat changes
    if outcome.deltas:
        text_renderer.render_text(
            "Results:", TextRenderer.DARK_NAVY, (20, next_y)
        )
        delta_y = next_y + 25
        for resource_name, delta in outcome.deltas.items():
            if delta > 0:
                color = TextRenderer.GREEN
                indicator = f"  ▲ {resource_name.capitalize()}: +{delta}"
            elif delta < 0:
                color = TextRenderer.RED
                indicator = f"  ▼ {resource_name.capitalize()}: {delta}"
            else:
                color = TextRenderer.DARK_NAVY
                indicator = f"  = {resource_name.capitalize()}: 0"
            text_renderer.render_text(indicator, color, (20, delta_y))
            delta_y += 22
    else:
        text_renderer.render_text(
            "No stat changes this time.", TextRenderer.DARK_NAVY, (20, next_y)
        )

    text_renderer.render_text(
        "Press SPACE BAR to continue...", TextRenderer.DARK_NAVY, (20, 230)
    )
    window.flip()
    input_handler.wait_for_key(window.screen)


# =============================================================================
# LANDMARK HANDLING
# =============================================================================


def handle_landmark(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
) -> str:
    """Handle landmark arrival and menu. Returns 'save_quit' or 'continue'."""
    state = engine.state

    # Process arrival
    arrival = engine.arrive_at_landmark()

    # Show landmark scene
    landmark_scene = scene_system.get_scene_for_context(
        {"type": "landmark", "name": arrival.landmark_type}
    )

    window.render_game_screen(state, landmark_scene, f"ARRIVED: {arrival.landmark_name}")
    text_renderer.render_text(
        arrival.description, TextRenderer.DARK_NAVY, (20, 10)
    )
    text_renderer.render_text(
        "Press SPACE BAR to continue...", TextRenderer.DARK_NAVY, (20, 60)
    )
    window.flip()
    input_handler.wait_for_key(window.screen)

    # Handle mandatory challenge FIRST if present
    if arrival.has_challenge:
        handle_challenge(
            window, scene_system, text_renderer, input_handler, engine, arrival
        )
        if state.game_over:
            return "continue"

    # Landmark menu loop
    while True:
        result = show_landmark_menu(
            window, scene_system, text_renderer, input_handler, engine, arrival
        )
        if result == "continue":
            break
        elif result == "save_quit":
            return "save_quit"

    # Check if this is the final landmark of the level
    if arrival.is_final_landmark:
        handle_promotion_check(
            window, scene_system, text_renderer, input_handler, engine
        )

    return "continue"


def show_landmark_menu(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
    arrival,
) -> str:
    """Show landmark action menu. Returns action taken or 'continue'/'save_quit'."""
    state = engine.state

    landmark_scene = scene_system.get_scene_for_context(
        {"type": "landmark", "name": arrival.landmark_type}
    )

    window.render_game_screen(state, landmark_scene, f"{arrival.landmark_name} — ACTIONS")

    y = 10
    text_renderer.render_text(
        "What would you like to do?", TextRenderer.DARK_NAVY, (20, y)
    )
    y += 30
    text_renderer.render_text(
        "1. Network at Event (+1 Network, costs 1 week)",
        TextRenderer.DARK_NAVY, (20, y),
    )
    y += 25
    text_renderer.render_text(
        "2. Request Budget Increase (+15 Budget if Rep > 40)",
        TextRenderer.DARK_NAVY, (20, y),
    )
    y += 25
    text_renderer.render_text(
        "3. Take PTO (+20 Morale, +15 Energy, costs 2 weeks)",
        TextRenderer.DARK_NAVY, (20, y),
    )
    y += 25
    text_renderer.render_text(
        "4. Side Quest (optional activity)",
        TextRenderer.DARK_NAVY, (20, y),
    )
    y += 25
    text_renderer.render_text(
        "5. Talk to Coworker (free)", TextRenderer.DARK_NAVY, (20, y)
    )
    y += 25
    text_renderer.render_text(
        "6. Check Favor Exchange", TextRenderer.DARK_NAVY, (20, y)
    )
    y += 25
    text_renderer.render_text(
        "7. Save & Quit", TextRenderer.DARK_NAVY, (20, y)
    )
    y += 25
    text_renderer.render_text(
        "8. Continue to next segment", TextRenderer.DARK_NAVY, (20, y)
    )
    window.flip()

    choice = input_handler.get_numbered_choice(8, window.screen, text_renderer)

    if choice == 1:
        # Network at Event
        result = engine.execute_landmark_action("resupply", action="network")
        show_action_result(window, landmark_scene, text_renderer, input_handler, result, state)
        return "action"

    elif choice == 2:
        # Request Budget
        result = engine.execute_landmark_action("resupply", action="budget")
        show_action_result(window, landmark_scene, text_renderer, input_handler, result, state)
        return "action"

    elif choice == 3:
        # Take PTO
        result = engine.execute_landmark_action("resupply", action="pto")
        show_action_result(window, landmark_scene, text_renderer, input_handler, result, state)
        return "action"

    elif choice == 4:
        # Side Quest sub-menu
        handle_side_quest_menu(
            window, scene_system, text_renderer, input_handler, engine, landmark_scene
        )
        return "action"

    elif choice == 5:
        # Talk to Coworker
        result = engine.execute_landmark_action("coworker_advice")
        show_action_result(window, landmark_scene, text_renderer, input_handler, result, state)
        return "action"

    elif choice == 6:
        # Favor Exchange
        handle_favor_exchange(
            window, text_renderer, input_handler, engine, landmark_scene
        )
        return "action"

    elif choice == 7:
        # Save & Quit
        save_game(state, SAVE_FILE)
        window.render_game_screen(state, landmark_scene, "GAME SAVED")
        text_renderer.render_text(
            "Game saved successfully. Press SPACE BAR to return to menu...",
            TextRenderer.DARK_NAVY,
            (20, 40),
        )
        window.flip()
        input_handler.wait_for_key(window.screen)
        return "save_quit"

    elif choice == 8:
        return "continue"

    return "action"


def show_action_result(
    window: GameWindow,
    scene: pygame.Surface,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    result,
    state: GameState,
) -> None:
    """Display the result of a landmark action."""
    window.render_game_screen(state, scene, "ACTION RESULT")

    text_renderer.render_text(
        result.narrative, TextRenderer.DARK_NAVY, (20, 10)
    )

    if result.resource_changes:
        y = 60
        for resource_name, delta in result.resource_changes.items():
            if delta > 0:
                color = TextRenderer.GREEN
                text = f"  ▲ {resource_name.capitalize()}: +{delta}"
            elif delta < 0:
                color = TextRenderer.RED
                text = f"  ▼ {resource_name.capitalize()}: {delta}"
            else:
                continue
            text_renderer.render_text(text, color, (20, y))
            y += 22

    if result.time_cost > 0:
        weeks_word = "week" if result.time_cost == 1 else "weeks"
        text_renderer.render_text(
            f"  Time spent: {result.time_cost} {weeks_word}",
            TextRenderer.DARK_NAVY,
            (20, 180),
        )

    text_renderer.render_text(
        "Press SPACE BAR to continue...", TextRenderer.DARK_NAVY, (20, 230)
    )
    window.flip()
    input_handler.wait_for_key(window.screen)


def handle_side_quest_menu(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
    landmark_scene: pygame.Surface,
) -> None:
    """Show side quest sub-menu and execute chosen quest."""
    state = engine.state

    window.render_game_screen(state, landmark_scene, "SIDE QUESTS")

    text_renderer.render_text(
        "Choose a side quest:", TextRenderer.DARK_NAVY, (20, 10)
    )
    text_renderer.render_text(
        "1. Conference Talk (2 weeks, -10 Energy, +15 Rep, +2 Network)",
        TextRenderer.DARK_NAVY,
        (20, 40),
    )
    text_renderer.render_text(
        "2. Blog Post (1 week, +10 Rep)",
        TextRenderer.DARK_NAVY,
        (20, 65),
    )
    text_renderer.render_text(
        "3. Take a Course (2 weeks, -15 Budget, unlock options)",
        TextRenderer.DARK_NAVY,
        (20, 90),
    )
    text_renderer.render_text(
        "4. Mentor Someone (1 week, -5 Energy, +1 Network, +10 Morale)",
        TextRenderer.DARK_NAVY,
        (20, 115),
    )
    text_renderer.render_text(
        "5. Go Back", TextRenderer.DARK_NAVY, (20, 145)
    )
    window.flip()

    choice = input_handler.get_numbered_choice(5, window.screen, text_renderer)

    if choice == 5:
        return

    quest_map = {
        1: "conference_talk",
        2: "blog_post",
        3: "take_course",
        4: "mentor_someone",
    }
    quest_id = quest_map.get(choice, "")

    result = engine.execute_landmark_action("side_quest", quest_id=quest_id)
    show_action_result(window, landmark_scene, text_renderer, input_handler, result, state)


def handle_favor_exchange(
    window: GameWindow,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
    landmark_scene: pygame.Surface,
) -> None:
    """Handle the favor exchange interaction."""
    state = engine.state
    exchange = engine.get_favor_exchange()

    window.render_game_screen(state, landmark_scene, "FAVOR EXCHANGE")

    if exchange is None:
        text_renderer.render_text(
            "No one's offering any trades right now.",
            TextRenderer.DARK_NAVY,
            (20, 40),
        )
        text_renderer.render_text(
            "Press SPACE BAR to continue...", TextRenderer.DARK_NAVY, (20, 80)
        )
        window.flip()
        input_handler.wait_for_key(window.screen)
        return

    # Show the offer
    text_renderer.render_text(
        exchange.narrative, TextRenderer.DARK_NAVY, (20, 20)
    )
    text_renderer.render_text(
        "1. Accept the deal", TextRenderer.DARK_NAVY, (20, 80)
    )
    text_renderer.render_text(
        "2. Decline", TextRenderer.DARK_NAVY, (20, 105)
    )
    window.flip()

    choice = input_handler.get_numbered_choice(2, window.screen, text_renderer)

    if choice == 1:
        result = engine.execute_landmark_action("favor_exchange", exchange=exchange)
        show_action_result(window, landmark_scene, text_renderer, input_handler, result, state)
    # If declined, just return


def handle_challenge(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
    arrival,
) -> None:
    """Handle a mandatory landmark challenge using data from landmarks.json."""
    state = engine.state

    landmark_scene = scene_system.get_scene_for_context(
        {"type": "landmark", "name": arrival.landmark_type}
    )

    # Find the matching challenge from the landmarks data
    challenge_data = _get_challenge_for_landmark(engine, arrival.landmark_name)

    if challenge_data is None:
        # Fallback if no matching challenge found
        challenge_data = _get_random_challenge(engine)

    # Show challenge name and description
    window.render_game_screen(state, landmark_scene, f"CHALLENGE: {challenge_data['name']}")
    text_renderer.render_bordered_box(challenge_data["description"], 10, 5, 760)

    text_renderer.render_text(
        "Press SPACE BAR to see your options...", TextRenderer.DARK_NAVY, (20, 100)
    )
    window.flip()
    input_handler.wait_for_key(window.screen)

    # Show approaches
    approaches = challenge_data["approaches"]
    window.render_game_screen(state, landmark_scene, f"CHALLENGE: {challenge_data['name']}")
    text_renderer.render_text(
        "Choose your approach:", TextRenderer.DARK_NAVY, (20, 5)
    )

    y = 30
    for i, approach in enumerate(approaches):
        # Skip budget-gated options if player doesn't qualify
        if approach.get("requires_budget") and state.resources.budget < approach["requires_budget"]:
            text_renderer.render_text(
                f"{i + 1}. [LOCKED - Need Budget > {approach['requires_budget']}]",
                TextRenderer.RED,
                (20, y),
            )
        else:
            risk = approach.get("risk_level", "medium")
            text_renderer.render_text(
                f"{i + 1}. {approach['description']} [{risk} risk]",
                TextRenderer.DARK_NAVY,
                (20, y),
            )
        y += 22

    window.flip()

    # Get choice — validate budget-gated options
    while True:
        choice = input_handler.get_numbered_choice(len(approaches), window.screen, text_renderer)
        chosen_approach = approaches[choice - 1]
        if chosen_approach.get("requires_budget") and state.resources.budget < chosen_approach["requires_budget"]:
            # Re-render and re-prompt
            window.render_game_screen(state, landmark_scene, f"CHALLENGE: {challenge_data['name']}")
            text_renderer.render_text(
                "That option requires more Budget. Choose another:",
                TextRenderer.RED,
                (20, 5),
            )
            y = 30
            for i, approach in enumerate(approaches):
                if approach.get("requires_budget") and state.resources.budget < approach["requires_budget"]:
                    text_renderer.render_text(
                        f"{i + 1}. [LOCKED - Need Budget > {approach['requires_budget']}]",
                        TextRenderer.RED,
                        (20, y),
                    )
                else:
                    risk = approach.get("risk_level", "medium")
                    text_renderer.render_text(
                        f"{i + 1}. {approach['description']} [{risk} risk]",
                        TextRenderer.DARK_NAVY,
                        (20, y),
                    )
                y += 22
            window.flip()
        else:
            break

    result = engine.execute_landmark_action(
        "landmark_challenge", approach=chosen_approach
    )
    show_action_result(window, landmark_scene, text_renderer, input_handler, result, state)


def _get_challenge_for_landmark(engine: GameEngine, landmark_name: str) -> dict | None:
    """Look up the challenge data matching the current landmark."""
    import json
    from pathlib import Path

    data_dir = Path(__file__).resolve().parent / "data"
    landmarks_path = data_dir / "landmarks.json"

    if not landmarks_path.exists():
        return None

    with open(landmarks_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    challenges = data.get("challenges", [])

    # Try to match by landmark_id based on current state
    # The landmark_id in challenges maps to landmark IDs like "l1_2", "l2_2", etc.
    level = engine.state.career_level
    landmark_idx = engine.state.landmarks_at_level  # already incremented by arrive_at_landmark
    landmark_id = f"l{level}_{landmark_idx}"

    for challenge in challenges:
        if challenge.get("landmark_id") == landmark_id:
            return challenge

    # If no exact match, pick one appropriate for the career level
    level_challenges = [c for c in challenges if f"l{level}_" in c.get("landmark_id", "")]
    if level_challenges:
        return engine.rng.choice(level_challenges)

    # Final fallback: any challenge
    if challenges:
        return engine.rng.choice(challenges)

    return None


def _get_random_challenge(engine: GameEngine) -> dict:
    """Return a fallback challenge if no data match is found."""
    return {
        "name": "Corporate Crisis",
        "description": "An unexpected challenge has appeared. The stakes are high and leadership is watching. How will you handle it?",
        "approaches": [
            {
                "description": "Play it safe and minimize risk",
                "risk_level": "low",
                "resource_cost": {"energy": 5},
                "time_cost": 1,
                "base_failure_probability": 0.15,
                "success_reward": {"reputation": 5, "morale": 5},
                "failure_penalty": {"reputation": -5},
                "network_discount": False,
            },
            {
                "description": "Take a balanced approach",
                "risk_level": "medium",
                "resource_cost": {"energy": 10},
                "time_cost": 1,
                "base_failure_probability": 0.30,
                "success_reward": {"reputation": 10, "budget": 10},
                "failure_penalty": {"reputation": -10, "morale": -10},
                "network_discount": True,
            },
            {
                "description": "Go all in — high risk, high reward",
                "risk_level": "high",
                "resource_cost": {"energy": 15, "budget": 10},
                "time_cost": 2,
                "base_failure_probability": 0.50,
                "success_reward": {"reputation": 20, "network": 1, "morale": 10},
                "failure_penalty": {"reputation": -20, "morale": -15},
                "network_discount": True,
            },
        ],
    }


# =============================================================================
# PROMOTION CHECK
# =============================================================================


def handle_promotion_check(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
) -> None:
    """Evaluate promotion at end of a level."""
    state = engine.state
    promo_result = engine.evaluate_promotion()

    # Get a scene
    landmark_scene = scene_system.get_scene_for_context(
        {"type": "landmark", "name": "board_room"}
    )

    window.render_game_screen(state, landmark_scene, "PROMOTION REVIEW")

    if promo_result.promoted:
        if state.career_level == 4:
            # Final path choice! (career_level is still 4 because we haven't applied yet)
            handle_final_path(
                window, scene_system, text_renderer, input_handler, engine
            )
            return

        # Normal promotion
        level_name = LEVEL_NAMES.get(state.career_level, "Next Level")
        text_renderer.render_text(
            f"PROMOTED! You are now a {level_name}!",
            TextRenderer.GREEN,
            (20, 20),
        )
        text_renderer.render_text(
            "Bonus: +10 Morale, +5 Budget",
            TextRenderer.GREEN,
            (20, 50),
        )
        text_renderer.render_text(
            "The challenges ahead will be tougher, but so are you.",
            TextRenderer.DARK_NAVY,
            (20, 80),
        )
    else:
        text_renderer.render_text(
            "Promotion not granted this time.",
            TextRenderer.RED,
            (20, 20),
        )
        text_renderer.render_text(
            "Criteria check:", TextRenderer.DARK_NAVY, (20, 50)
        )
        rep_status = "✓" if promo_result.reputation_met else "✗"
        net_status = "✓" if promo_result.network_met else "✗"
        lm_status = "✓" if promo_result.landmarks_met else "✗"
        text_renderer.render_text(
            f"  {rep_status} Reputation > 60: {state.resources.reputation}",
            TextRenderer.DARK_NAVY,
            (20, 75),
        )
        text_renderer.render_text(
            f"  {net_status} Network >= 3: {state.resources.network}",
            TextRenderer.DARK_NAVY,
            (20, 97),
        )
        text_renderer.render_text(
            f"  {lm_status} Landmarks >= 3: {state.landmarks_at_level}",
            TextRenderer.DARK_NAVY,
            (20, 119),
        )
        text_renderer.render_text(
            "Keep working and try again next level cycle.",
            TextRenderer.DARK_NAVY,
            (20, 150),
        )

    text_renderer.render_text(
        "Press SPACE BAR to continue...", TextRenderer.DARK_NAVY, (20, 230)
    )
    window.flip()
    input_handler.wait_for_key(window.screen)


# =============================================================================
# FINAL PATH CHOICE (ENDGAME)
# =============================================================================


def handle_final_path(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
) -> None:
    """Handle the final path decision: Internal Promotion vs Jump Ship."""
    state = engine.state

    # Calculate jump ship probability for display
    jump_prob = calculate_jump_ship_probability(state)

    landmark_scene = scene_system.get_scene_for_context(
        {"type": "landmark", "name": "board_room"}
    )

    window.render_game_screen(state, landmark_scene, "THE FINAL PATH")

    text_renderer.render_text(
        "You've reached the final decision point in your career.",
        TextRenderer.DARK_NAVY,
        (20, 10),
    )
    text_renderer.render_text(
        "Two paths to the Executive role:", TextRenderer.DARK_NAVY, (20, 35)
    )

    # Path A: Internal Promotion
    text_renderer.render_text(
        "1. Internal Promotion (safe — criteria-based)",
        TextRenderer.DARK_NAVY,
        (20, 65),
    )
    text_renderer.render_text(
        f"   Requires: Rep > {INTERNAL_PROMOTION_REP_THRESHOLD}, "
        f"Network >= {INTERNAL_PROMOTION_NETWORK_THRESHOLD}, "
        f"Budget > {INTERNAL_PROMOTION_BUDGET_THRESHOLD}",
        TextRenderer.DARK_NAVY,
        (20, 87),
    )
    text_renderer.render_text(
        f"   Your stats: Rep={state.resources.reputation}, "
        f"Net={state.resources.network}, Budget={state.resources.budget}",
        TextRenderer.DARK_NAVY,
        (20, 109),
    )

    # Path B: Jump Ship
    text_renderer.render_text(
        "2. Jump Ship (risky — probability-based)",
        TextRenderer.DARK_NAVY,
        (20, 140),
    )
    text_renderer.render_text(
        f"   Success probability: {int(jump_prob * 100)}%",
        TextRenderer.DARK_NAVY,
        (20, 162),
    )
    text_renderer.render_text(
        "   Failure means: Left Without a Safety Net (game over)",
        TextRenderer.RED,
        (20, 184),
    )
    window.flip()

    choice = input_handler.get_numbered_choice(2, window.screen, text_renderer)

    if choice == 1:
        path_choice = "internal"
    else:
        path_choice = "jump_ship"

    success, ending = engine.evaluate_final_path(path_choice)

    # Show result
    window.render_game_screen(state, landmark_scene,
        "CONGRATULATIONS!" if success else "THE OUTCOME..."
    )

    state.game_over = True
    state.ending_type = ending

    narrative = ENDING_NARRATIVES.get(ending, "Your journey ends here.")
    # Word wrap the narrative manually
    words = narrative.split()
    lines = []
    current_line = ""
    for word in words:
        test = f"{current_line} {word}".strip()
        if len(test) < 80:
            current_line = test
        else:
            lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)

    for i, line in enumerate(lines):
        text_renderer.render_text(line, TextRenderer.DARK_NAVY, (20, 20 + i * 22))

    text_renderer.render_text(
        "Press SPACE BAR to continue...", TextRenderer.DARK_NAVY, (20, 230)
    )
    window.flip()
    input_handler.wait_for_key(window.screen)


# =============================================================================
# GAME OVER SCREEN
# =============================================================================


def show_game_over(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
    engine: GameEngine,
) -> None:
    """Display game over screen with ending narrative, score, and rating."""
    state = engine.state
    ending = state.ending_type

    # Determine scene
    win_endings = {"promoted_internally", "jumped_ship"}
    if ending in win_endings:
        scene_name = "victory"
    elif ending == "burnout":
        scene_name = "burned_out"
    elif ending == "fired":
        scene_name = "fired"
    elif ending == "laid_off":
        scene_name = "laid_off"
    elif ending == "quit":
        scene_name = "quit"
    elif ending == "left_without_safety_net":
        scene_name = "jump_ship"
    else:
        scene_name = "fired"

    ending_scene = scene_system.get_scene_for_context(
        {"type": "special", "name": scene_name}
    )

    window.clear()
    window.render_scene(ending_scene)

    is_win = ending in win_endings
    if is_win:
        window.render_divider("VICTORY!")
    else:
        window.render_divider("GAME OVER")

    text_renderer.clear_text_area()

    # Show ending narrative
    narrative = ENDING_NARRATIVES.get(ending, "Your corporate journey has ended.")
    words = narrative.split()
    lines = []
    current_line = ""
    for word in words:
        test = f"{current_line} {word}".strip()
        if len(test) < 85:
            current_line = test
        else:
            lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)

    for i, line in enumerate(lines[:5]):
        text_renderer.render_text(line, TextRenderer.DARK_NAVY, (20, 10 + i * 20))

    # Calculate and display score
    score_result = calculate_final_score(state)

    score_y = 120
    text_renderer.render_text(
        f"Final Score: {score_result.final_score}",
        TextRenderer.DARK_NAVY,
        (20, score_y),
    )
    text_renderer.render_text(
        f"Rating: {score_result.rating}",
        TextRenderer.DARK_NAVY,
        (20, score_y + 25),
    )
    text_renderer.render_text(
        f"Weeks played: {state.total_weeks}  |  "
        f"Landmarks: {state.landmarks_reached}  |  "
        f"Events survived: {state.events_survived}",
        TextRenderer.DARK_NAVY,
        (20, score_y + 50),
    )
    text_renderer.render_text(
        f"Education multiplier: {score_result.education_multiplier}x  |  "
        f"Base points: {score_result.base_points}",
        TextRenderer.DARK_NAVY,
        (20, score_y + 72),
    )

    # Add to leaderboard if win
    if is_win:
        add_to_leaderboard(
            LEADERBOARD_FILE,
            state.player_name,
            score_result.final_score,
            score_result.rating,
            state.education.value,
            state.total_weeks,
        )
        text_renderer.render_text(
            "Score added to leaderboard!",
            TextRenderer.GREEN,
            (20, score_y + 100),
        )

    text_renderer.render_text(
        "Press SPACE BAR to return to menu...",
        TextRenderer.DARK_NAVY,
        (20, 290),
    )
    window.flip()
    input_handler.wait_for_key(window.screen)


# =============================================================================
# LEADERBOARD
# =============================================================================


def show_leaderboard(
    window: GameWindow,
    scene_system: SceneSystem,
    text_renderer: TextRenderer,
    input_handler: InputHandler,
) -> None:
    """Display the top 10 leaderboard entries."""
    menu_scene = scene_system.get_scene_for_context({"type": "menu"})

    window.clear()
    window.render_scene(menu_scene)
    window.render_divider("LEADERBOARD — TOP 10")
    text_renderer.clear_text_area()

    entries = load_leaderboard(LEADERBOARD_FILE)

    if not entries:
        text_renderer.render_text(
            "No entries yet. Be the first to make it to Executive!",
            TextRenderer.DARK_NAVY,
            (20, 40),
        )
    else:
        # Header
        text_renderer.render_text(
            "Rank  Name               Score     Rating           Weeks",
            TextRenderer.DARK_NAVY,
            (20, 10),
        )
        text_renderer.render_text(
            "-" * 65, TextRenderer.DARK_NAVY, (20, 28)
        )

        for i, entry in enumerate(entries[:10]):
            name = entry.get("player_name", "???")[:15]
            score = entry.get("score", 0)
            rating = entry.get("rating", "???")[:16]
            weeks = entry.get("weeks_elapsed", 0)
            line = f" {i + 1:2d}.  {name:<18s} {score:>6d}    {rating:<16s} {weeks:>3d}w"
            text_renderer.render_text(
                line, TextRenderer.DARK_NAVY, (20, 45 + i * 22)
            )

    text_renderer.render_text(
        "Press SPACE BAR to return...", TextRenderer.DARK_NAVY, (20, 290)
    )
    window.flip()
    input_handler.wait_for_key(window.screen)


# =============================================================================
# ENTRY POINT
# =============================================================================


if __name__ == "__main__":
    main()
