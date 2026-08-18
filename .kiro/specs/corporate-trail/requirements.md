# Requirements Document

## Introduction

Corporate Trail is a text-based strategy game inspired by Oregon Trail, reimagined for the modern corporate world. Instead of traveling the frontier, the player navigates a career from Junior Employee to Executive, facing random corporate events that test their resources and decision-making. The game captures the humor, absurdity, and challenge of corporate life through a hybrid graphical window with pixel art scenes and keyboard-driven text gameplay, rendered in a retro Apple II aesthetic using Python and pygame, designed for later porting to iOS.

## Glossary

- **Game_Engine**: The core system that manages game state, event processing, turn progression, and win/loss conditions
- **Event_System**: The subsystem responsible for selecting, presenting, and resolving random corporate events each turn
- **Player**: The in-game character representing the user, with stats and resources that change over time
- **Game_Window**: The hybrid graphical window that renders pixel art scenes in the top portion and text-based gameplay in the bottom portion, inspired by the Apple II Oregon Trail aesthetic
- **Scene_System**: The subsystem responsible for selecting and displaying pixel art scene images in the Game_Window based on the current game context (landmark type, event type, segment travel)
- **Career_Track**: The progression path from Junior Employee to Executive, representing the "trail" the player travels
- **Education_Level**: The player's educational background chosen at game start, affecting starting stats, Career_Track position, and available event responses — High School Diploma, Associate Degree, Bachelor's Degree, or Master's Degree or higher
- **Corporate_Event**: A random occurrence that affects the player's stats and requires decision-making
- **Morale**: A player resource representing emotional well-being and motivation (equivalent to health)
- **Energy**: A player resource representing capacity to take on work and make decisions (equivalent to stamina)
- **Reputation**: A player resource representing how the player is perceived by peers and leadership (equivalent to trail standing)
- **Network**: A player resource representing professional connections and allies (equivalent to party members)
- **Budget**: A player resource representing access to team resources and headcount (equivalent to supplies/money)
- **Turn**: A single unit of game progression representing one week of corporate life
- **Landmark**: A major corporate milestone that the player travels toward (quarterly reviews, product launches, all-hands, reorgs) — equivalent to forts and landmarks on the Oregon Trail
- **Segment**: The period of travel (weeks of work) between two consecutive Landmarks where random events fire
- **Pace**: The player's chosen work intensity for a Segment — Sustainable, Hustle, or Crunch — affecting travel speed, Energy drain, and event frequency
- **Resupply**: An action available at Landmarks where the player can restore resources (network, request budget, take PTO) before continuing
- **Event_Category**: One of six categories that Corporate_Events belong to: Leadership, Social, Project, HR, Political, and Organizational — each with an independent fire probability per Segment
- **Base_Fire_Probability**: The default chance (0.0 to 1.0) that an event from a given Event_Category will trigger during a Segment, before state modifiers are applied
- **Landmark_Challenge**: A mandatory high-stakes encounter at certain Landmarks offering three to five approach options with varying risk, cost, and time trade-offs — inspired by Oregon Trail river crossings
- **Side_Quest**: An optional time-spending activity available at Landmarks that yields resources in exchange for time — inspired by the Oregon Trail hunting mini-game
- **Coworker_Advice**: A free-action dialogue system at Landmarks where the player can talk to a coworker for contextual hints, gossip, or strategy advice — inspired by Oregon Trail's TALK.LIB
- **Work_Life_Balance**: A player-configurable setting with three tiers (Generous PTO Use, Standard Hours, All-In) that affects Morale drain rate and Energy recovery independently from Pace
- **Favor_Exchange**: A take-it-or-leave-it resource trade offered by a random coworker at Landmarks, with randomized exchange rates that may or may not be favorable — inspired by Oregon Trail's TRADE.LIB
- **Score**: The numeric point total calculated at the end of a winning run, based on remaining resources, progress milestones, speed bonuses, and side activities, multiplied by an education difficulty multiplier
- **Corporate_Rating**: A humorous title assigned to the player based on their final Score thresholds, ranging from "Unpaid Intern" (lowest) to "C-Suite Legend" (highest)
- **Final_Promotion_Path**: The endgame choice between two paths to the executive role: Internal Promotion (safe, criteria-based) or Jump Ship (risky, probability-based) — inspired by the Columbia River vs Barlow Toll Road split

## Requirements

### Requirement 1: Game Initialization

**User Story:** As a player, I want to start a new game with a character, education level, and starting conditions, so that I can begin my corporate journey with a chosen background and difficulty.

#### Acceptance Criteria

1. WHEN the player starts a new game, THE Game_Engine SHALL prompt the player to enter a character name, select an education level, and select a starting department
2. WHEN the player selects an education level, THE Game_Engine SHALL offer four choices: High School Diploma, Associate Degree, Bachelor's Degree, and Master's Degree or higher
3. WHEN the player selects High School Diploma, THE Game_Engine SHALL set starting Career_Track to Level 1 with starting Reputation at thirty, Network at one, and Budget at forty, but grant a bonus of fifteen to Energy (representing hustle and grit)
4. WHEN the player selects Associate Degree, THE Game_Engine SHALL set starting Career_Track to Level 1 with starting Reputation at forty, Network at two, and Budget at fifty
5. WHEN the player selects Bachelor's Degree, THE Game_Engine SHALL set starting Career_Track to Level 1 with starting Reputation at fifty, Network at three, and Budget at sixty
6. WHEN the player selects Master's Degree or higher, THE Game_Engine SHALL set starting Career_Track to Level 2 with starting Reputation at sixty, Network at four, and Budget at forty (lower budget representing student debt), but unlock additional response options for technical and strategic events
7. WHEN the player selects a department, THE Game_Engine SHALL offer department choices of Engineering, Marketing, Sales, and Finance with higher volatility event pools and faster promotion opportunities
8. WHEN a new game begins, THE Game_Engine SHALL set the Career_Track target to Level 5 (Executive)
9. THE Game_Engine SHALL display the player's initial stats, education background, and a narrative introduction to the corporate world

### Requirement 2: Landmark-Driven Progression

**User Story:** As a player, I want to travel between major corporate milestones, so that I experience a structured career journey with meaningful waypoints like the Oregon Trail's landmark system.

#### Acceptance Criteria

1. THE Game_Engine SHALL organize each Career_Track level as a sequence of four Landmarks that the player must reach in order before becoming eligible for promotion
2. THE Game_Engine SHALL define Landmark types including: Quarterly Planning, Product Launch, Mid-Year Review, Annual Performance Review, Board Presentation, Reorg Announcement, Company All-Hands, and Offsite Retreat
3. WHEN the player arrives at a Landmark, THE Game_Engine SHALL display the Landmark name, a narrative description, and the player's current stats
4. WHEN the player arrives at the final Landmark of a Career_Track level, THE Game_Engine SHALL evaluate promotion criteria
5. WHILE the player has not reached Level 5 and has not triggered a loss condition, THE Game_Engine SHALL continue advancing the player toward the next Landmark
6. THE Game_Engine SHALL track the total number of weeks elapsed as the primary time counter, with fiscal quarters derived from every thirteen weeks

### Requirement 11: Segment Travel and Work Pace

**User Story:** As a player, I want to choose my work intensity between milestones, so that I can balance speed of advancement against resource drain — mirroring Oregon Trail's pace system.

#### Acceptance Criteria

1. WHEN a Segment begins (after leaving a Landmark or starting the game), THE Game_Engine SHALL prompt the player to choose a Pace: Sustainable, Hustle, or Crunch
2. WHEN the player selects Sustainable pace, THE Game_Engine SHALL advance time at four weeks per Segment, drain Energy by five points, drain Morale by zero points, and set Base_Fire_Probability multiplier to one (average one to two events per Segment)
3. WHEN the player selects Hustle pace, THE Game_Engine SHALL advance time at three weeks per Segment, drain Energy by fifteen points, drain Morale by five points, and set Base_Fire_Probability multiplier to one point five (average two to three events per Segment)
4. WHEN the player selects Crunch pace, THE Game_Engine SHALL advance time at two weeks per Segment, drain Energy by twenty-five points, drain Morale by fifteen points, and set Base_Fire_Probability multiplier to two (average three to four events per Segment)
5. WHILE a Segment is in progress, THE Event_System SHALL evaluate each Event_Category's fire probability independently using the Pace multiplier applied to the Base_Fire_Probability
6. WHEN the player completes a Segment, THE Game_Engine SHALL display the number of weeks passed, resources consumed, and distance remaining to the next Landmark expressed as Segments remaining
7. IF the player's Energy reaches zero during a Segment, THEN THE Game_Engine SHALL force a one-week rest period (adding one week to transit time) and restore Energy to fifteen before continuing
8. WHILE the player is on Crunch pace for three or more consecutive Segments, THE Game_Engine SHALL apply an additional Morale penalty of five points per Segment to represent sustained overwork

### Requirement 12: Landmark Resupply

**User Story:** As a player, I want to restore my resources at major corporate milestones, so that I can recover and prepare for the next stretch — mirroring Oregon Trail's supply stops at forts.

#### Acceptance Criteria

1. WHEN the player arrives at a Landmark, THE Game_Engine SHALL present a Resupply menu with available actions before continuing to the next Segment
2. WHEN the player selects "Network at Event," THE Game_Engine SHALL increase Network by one contact (up to the maximum of ten) and consume one week of time
3. WHEN the player selects "Request Budget Increase," THE Game_Engine SHALL increase Budget by fifteen points (up to the maximum of one hundred) if Reputation is above forty, or display a denial message if Reputation is at or below forty
4. WHEN the player selects "Take PTO," THE Game_Engine SHALL restore Morale by twenty points and Energy by fifteen points (up to their maximums) and consume two weeks of time
5. WHEN the player selects "Skip — Continue Working," THE Game_Engine SHALL proceed directly to the next Segment without resource changes or time cost
6. THE Game_Engine SHALL allow the player to take multiple Resupply actions, Side_Quests, Favor_Exchange, and Coworker_Advice interactions at a single Landmark, with cumulative time costs for actions that consume time

### Requirement 3: Corporate Events

**User Story:** As a player, I want to encounter random corporate events that challenge me, so that the game feels unpredictable and humorous.

#### Acceptance Criteria

1. THE Event_System SHALL maintain a shared pool of at least fifteen Corporate_Events covering Event_Categories: Leadership (manager leaves, new director arrives, skip-level meeting), Social (off-sites, team building, holiday party), Project (project canceled, deadline moved up, scope creep), and HR (performance review, mandatory training, open enrollment confusion)
2. THE Event_System SHALL maintain an additional event pool of at least ten events covering Event_Categories: Organizational (reorgs, layoffs, acquisitions, mergers, pivot to new strategy) and Political (credit stolen, thrown under bus, invited to secret Slack channel, asked to present to board, startup poaches your team)
3. WHEN a Segment begins, THE Event_System SHALL perform an independent probability check for each Event_Category by comparing a random value against that category's current fire probability
4. WHEN a probability check succeeds for an Event_Category, THE Event_System SHALL select one event from that category's pool and present it to the player
5. THE Event_System SHALL prevent more than one event from the same Event_Category from firing within a single Segment
6. WHEN a Corporate_Event is presented, THE Event_System SHALL display a narrative description of the event with humor and corporate satire
7. WHEN a Corporate_Event is presented, THE Event_System SHALL offer the player two to four response choices, each with distinct trade-offs
8. WHEN the player selects a response, THE Event_System SHALL apply stat modifications to the player's resources based on the chosen response
9. THE Event_System SHALL scale event difficulty based on the player's current Career_Track level
10. IF the same Corporate_Event has occurred within the last three Segments, THEN THE Event_System SHALL select a different event from that category's pool

### Requirement 4: Player Stats and Resources

**User Story:** As a player, I want to manage corporate resources that affect my success, so that my decisions have meaningful consequences.

#### Acceptance Criteria

1. THE Game_Engine SHALL track five player resources: Morale (0-100), Energy (0-100), Reputation (0-100), Network (0-10 contacts), and Budget (0-100 resource units)
2. WHEN any resource reaches zero, THE Game_Engine SHALL trigger a specific consequence: Morale at zero triggers burnout (game over), Energy at zero triggers forced leave (skip one Segment with a one-week rest), Reputation at zero triggers termination (game over), Network at zero limits event response options to two choices maximum, Budget at zero prevents the player from selecting resource-spending responses
3. WHILE all resources are above fifty percent of their maximum, THE Game_Engine SHALL apply a "thriving" bonus that increases stat gains from positive events by twenty-five percent
4. THE Game_Engine SHALL display resource changes after each event resolution with narrative flavor text explaining the change

### Requirement 5: Decision-Making and Consequences

**User Story:** As a player, I want my choices to have meaningful and sometimes surprising outcomes, so that the game rewards strategic thinking.

#### Acceptance Criteria

1. WHEN the player selects an event response, THE Game_Engine SHALL resolve the outcome using a weighted probability system where each response has a primary outcome (seventy percent chance) and a secondary outcome (thirty percent chance)
2. THE Game_Engine SHALL ensure that no single response choice is universally optimal across all events, requiring trade-offs between resources
3. WHEN a response is resolved, THE Game_Engine SHALL display the outcome narrative, stat changes, and any triggered secondary effects
4. IF a player's Reputation is above seventy-five, THEN THE Event_System SHALL unlock bonus response options for political events that leverage high standing

### Requirement 6: Win and Loss Conditions

**User Story:** As a player, I want clear goals and failure states including being laid off, fired, or choosing to quit, so that I have motivation to play strategically and the game reflects real corporate risk.

#### Acceptance Criteria

1. WHEN the player reaches Career_Track Level 5 (Executive), THE Game_Engine SHALL trigger the win condition and display a victory narrative with final stats summary
2. WHEN the player's Morale reaches zero, THE Game_Engine SHALL trigger a "Burnout/Quit" loss condition with a narrative about the player choosing to walk away from corporate life
3. WHEN the player's Reputation reaches zero, THE Game_Engine SHALL trigger a "Fired" loss condition with a narrative about being performance-managed out of the company
4. WHEN a layoff event is triggered during an organizational Corporate_Event (reorg, acquisition, or budget cuts), THE Game_Engine SHALL evaluate layoff survival based on the player's Network and Reputation scores, where combined scores below fifty result in a "Laid Off" loss condition
5. IF the player has elapsed eighty weeks without reaching Level 5, THEN THE Game_Engine SHALL trigger a "Career Plateau" loss condition with a narrative about the company being acquired and all mid-level positions being eliminated
6. WHILE the player has been at the same Career_Track level for more than the required Segments for promotion without meeting criteria, THE Event_System SHALL increase the frequency of negative events by introducing "stagnation events" (position backfilled above you, team reassigned, budget redirected) that make plateau feel like an external force rather than player failure
7. WHILE the player's Morale is below twenty, THE Game_Engine SHALL present a "Quit" option at the start of each Segment, allowing the player to voluntarily end the game with a "Resigned" ending
8. WHEN any end condition is triggered, THE Game_Engine SHALL display total weeks played, Landmarks reached, events survived, the final Score, the assigned Corporate_Rating, and the specific ending type (Promoted Internally, Jumped Ship Successfully, Burned Out, Fired, Laid Off, Quit, Left Without Safety Net, or Plateaued)

### Requirement 7: Promotion System

**User Story:** As a player, I want to earn promotions through accumulated success, so that I feel progression toward the goal.

#### Acceptance Criteria

1. WHEN the player arrives at the final Landmark of a Career_Track level, THE Game_Engine SHALL evaluate promotion criteria: Reputation above sixty, Network at three or more contacts, and at least three Landmarks completed at the current level
2. WHEN all promotion criteria are met, THE Game_Engine SHALL advance the player one Career_Track level and display a promotion narrative
3. WHEN the player is promoted, THE Game_Engine SHALL increase event difficulty for subsequent Segments by expanding the pool of high-difficulty events available
4. WHEN the player is promoted, THE Game_Engine SHALL grant a one-time stat bonus of ten points to Morale and five points to Budget

### Requirement 8: Game Window Interface Design

**User Story:** As a player, I want a hybrid graphical window with pixel art scenes and text-based gameplay inspired by the Apple II Oregon Trail, so that I experience retro visual immersion while interacting through familiar keyboard-driven menus and choices.

#### Acceptance Criteria

1. THE Game_Window SHALL render in a graphical window (using pygame or similar library) with the top portion (approximately forty percent of window height) displaying a pixel art scene image and the bottom portion (approximately sixty percent of window height) displaying text-based gameplay
2. THE Game_Window SHALL use a retro aesthetic inspired by the Apple II era, including pixel art imagery, a limited color palette, and bitmap or pixel-style fonts for all rendered text
3. THE Game_Window SHALL display a status bar in the text area at the start of each Segment showing: character name, current level, week number, next Landmark name, Segments remaining, and all five resource values with visual indicators
4. WHEN an event notification occurs, THE Game_Window SHALL display the notification in a bordered text box overlaid on the scene area, matching the original Oregon Trail notification style
5. WHEN presenting event choices, THE Game_Window SHALL number each option in the text area and accept only the displayed numeric values as valid keyboard input (for example, only 1, 2, 3, or 4 when four options are shown)
6. WHEN presenting yes-or-no prompts, THE Game_Window SHALL accept only "y" or "n" as valid keyboard input (case-insensitive)
7. WHEN presenting menu selections, THE Game_Window SHALL display the exact valid inputs in the text area and accept only those specific values via keyboard
8. IF the player enters any keyboard input that does not match the currently valid options, THEN THE Game_Window SHALL display the valid options again and re-prompt without advancing the game state or consuming game time
9. THE Game_Window SHALL never proceed to the next game action until a valid keyboard input is received from the player
10. THE Game_Window SHALL use clear visual separation between game sections (events, choices, outcomes, stat updates) in the text area using bordered boxes or whitespace
11. WHEN displaying stat changes, THE Game_Window SHALL use directional indicators (arrows or plus/minus symbols) to show increases and decreases
12. WHEN the game context changes (arriving at a Landmark, entering a Segment, encountering an event), THE Scene_System SHALL update the pixel art scene displayed in the top portion of the Game_Window to reflect the current context
13. THE Game_Window SHALL support all gameplay interaction exclusively through keyboard input (numbered choices, y/n prompts, text entry for character name) with no mouse interaction required

### Requirement 9: Game Persistence

**User Story:** As a player, I want to save and resume my game, so that I can play across multiple sessions.

#### Acceptance Criteria

1. WHEN the player chooses to quit during a Segment or at a Landmark, THE Game_Engine SHALL offer to save the current game state to a local JSON file
2. WHEN the player starts the game, THE Game_Engine SHALL check for an existing save file and offer to resume the saved game
3. THE Game_Engine SHALL store all player stats, Career_Track position, current Landmark, current week number, Pace selection, Work_Life_Balance setting, event history, Side_Quest completion counts, and Coworker_Advice history in the save file
4. IF the save file is corrupted or unreadable, THEN THE Game_Engine SHALL display an error message and offer to start a new game

### Requirement 10: Randomness and Replayability

**User Story:** As a player, I want each playthrough to feel different, so that I am motivated to replay the game.

#### Acceptance Criteria

1. THE Event_System SHALL use a seeded random number generator that can be optionally seeded by the player for reproducible runs
2. THE Event_System SHALL weight event selection based on the player's current department, Career_Track level, and recent event history to create varied but coherent narratives
3. WHEN the player completes a game (win or loss), THE Game_Engine SHALL display a unique run summary with a seed value that can be shared for identical replays

### Requirement 13: Probability-Based Event System

**User Story:** As a player, I want event frequency to emerge from independent probability checks per category rather than a fixed count, so that each Segment feels organically unpredictable like the original Oregon Trail's hazard system.

#### Acceptance Criteria

1. THE Event_System SHALL define a Base_Fire_Probability for each of the six Event_Categories: Leadership at zero point two, Social at zero point one five, Project at zero point two five, HR at zero point one five, Political at zero point one, and Organizational at zero point one five
2. WHEN a Segment begins, THE Event_System SHALL iterate through each Event_Category and perform an independent random check against that category's modified fire probability
3. WHILE the player's Morale is below thirty, THE Event_System SHALL increase the HR category fire probability by zero point one five
4. WHILE the player's Budget is below twenty, THE Event_System SHALL increase the Organizational category fire probability by zero point one five
5. WHILE the player's Reputation is above seventy, THE Event_System SHALL increase the Political category fire probability by zero point one
6. WHILE the player's Energy is below twenty-five, THE Event_System SHALL increase the Project category fire probability by zero point one (representing inability to keep up with workload)
7. WHILE the player's Network is below three, THE Event_System SHALL increase the Leadership category fire probability by zero point one (representing vulnerability to management changes)
8. THE Event_System SHALL apply the Pace multiplier (Sustainable at one, Hustle at one point five, Crunch at two) to all Base_Fire_Probabilities before state modifiers are applied
9. THE Event_System SHALL cap each Event_Category's modified fire probability at zero point eight to prevent guaranteed event firing
10. THE Event_System SHALL tune Base_Fire_Probabilities so that on average one to two events fire per Segment at Sustainable pace, two to three at Hustle pace, and three to four at Crunch pace

### Requirement 14: High-Stakes Landmark Challenges

**User Story:** As a player, I want to face mandatory high-stakes challenges at certain Landmarks with multiple strategic approaches, so that the game has dramatic moments of risk and reward — mirroring Oregon Trail's river crossings.

#### Acceptance Criteria

1. THE Game_Engine SHALL designate approximately one Landmark_Challenge for every two to three Landmarks along the Career_Track
2. WHEN the player arrives at a Landmark with a designated Landmark_Challenge, THE Game_Engine SHALL present a mandatory challenge with three to five approach options before the player can proceed
3. WHEN presenting a Landmark_Challenge, THE Game_Engine SHALL display each approach option with a description of its risk level, resource cost, and time trade-off
4. WHILE the player's Network is above six, THE Game_Engine SHALL reduce the failure probability of network-dependent Landmark_Challenge approaches by thirty percent (representing having connections who can help, like the Indian guide at river crossings)
5. WHILE the player's Budget is above sixty, THE Game_Engine SHALL unlock a premium safe approach option for Landmark_Challenges that costs Budget but has low failure probability (like paying for the ferry)
6. WHEN a Landmark_Challenge approach fails, THE Event_System SHALL apply one of: resource loss (ten to thirty points from one or two stats), Reputation damage (five to twenty points), or in extreme cases a game-ending scenario (layoff or termination)
7. THE Game_Engine SHALL include Landmark_Challenges such as: navigating a reorg (lobby skip-level, wait it out, network to safety, hire executive coach), surviving budget review (present aggressively, pad numbers, get external validation, delay), and handling an acquisition (negotiate retention, look for new role, ride it out, leverage network)
8. WHEN a Landmark_Challenge approach succeeds, THE Game_Engine SHALL grant a stat bonus proportional to the risk taken (low-risk approaches grant five points, high-risk approaches grant fifteen to twenty points)
9. THE Game_Engine SHALL modify Landmark_Challenge failure probabilities based on the player's current Career_Track level, with higher levels facing tougher challenge parameters

### Requirement 15: Side Quests (Networking Opportunities)

**User Story:** As a player, I want optional activities at Landmarks that let me spend time to gain resources, so that I face interesting trade-offs between advancing quickly and building strength — mirroring Oregon Trail's hunting mini-game.

#### Acceptance Criteria

1. WHEN the player arrives at a Landmark, THE Game_Engine SHALL present available Side_Quest options as part of the Landmark menu alongside Resupply actions
2. THE Game_Engine SHALL offer four Side_Quest types: give a conference talk (costs two weeks and ten Energy, grants fifteen Reputation and two Network), write a blog post (costs one week, grants ten Reputation), take a course (costs two weeks and fifteen Budget, unlocks one additional response option for future events), and mentor someone (costs one week and five Energy, grants one Network and ten Morale)
3. WHEN the player selects a Side_Quest, THE Game_Engine SHALL deduct the time cost (adding weeks to elapsed time) and the resource cost before granting the reward
4. WHILE the player has completed two or more Side_Quests of the same type within the current Career_Track level, THE Game_Engine SHALL reduce rewards from that Side_Quest type by fifty percent (representing diminishing returns)
5. WHILE the player has completed four or more Side_Quests of the same type within the current Career_Track level, THE Game_Engine SHALL disable that Side_Quest type and display a message that the player has exhausted that opportunity
6. THE Game_Engine SHALL display the time cost prominently when presenting Side_Quest options, making explicit the trade-off against the career plateau timer
7. IF the player's Energy is below the required Energy cost for a Side_Quest, THEN THE Game_Engine SHALL disable that option and display a message indicating insufficient Energy

### Requirement 16: Coworker Advice System

**User Story:** As a player, I want to talk to coworkers at Landmarks for contextual hints and humor, so that I get flavor, strategy guidance, and corporate dialogue — mirroring Oregon Trail's TALK.LIB system.

#### Acceptance Criteria

1. WHEN the player arrives at a Landmark, THE Game_Engine SHALL include a "Talk to a Coworker" option in the Landmark menu as a free action with no time cost
2. WHEN the player selects "Talk to a Coworker," THE Game_Engine SHALL display a randomly selected coworker name and a dialogue quote from the Coworker_Advice pool
3. THE Game_Engine SHALL maintain a Coworker_Advice pool of at least thirty dialogue entries organized by Career_Track level
4. THE Game_Engine SHALL select Coworker_Advice entries that are contextually relevant to the player's current Career_Track level and upcoming Landmark type
5. THE Game_Engine SHALL include Coworker_Advice entries that hint at upcoming challenges (foreshadowing Landmark_Challenges or high-probability events based on current state)
6. THE Game_Engine SHALL include Coworker_Advice entries that are intentionally misleading or humorous (at least twenty percent of entries) to create entertainment and simulate unreliable workplace gossip
7. THE Game_Engine SHALL allow the player to talk to multiple coworkers at the same Landmark without any resource or time cost
8. THE Game_Engine SHALL not repeat the same Coworker_Advice entry within three consecutive Landmark visits

### Requirement 17: Final Promotion Path Choice

**User Story:** As a player, I want to choose between two distinct paths to the executive role when approaching Level 5, so that the endgame has a dramatic branching decision — mirroring Oregon Trail's Columbia River vs Barlow Toll Road split.

#### Acceptance Criteria

1. WHEN the player completes the final Landmark of Career_Track Level 4 and meets promotion criteria, THE Game_Engine SHALL present the Final_Promotion_Path choice instead of a standard promotion
2. WHEN presenting the Final_Promotion_Path, THE Game_Engine SHALL offer two options: Path A "Internal Promotion" and Path B "Jump Ship"
3. WHEN the player selects Path A (Internal Promotion), THE Game_Engine SHALL evaluate success based on meeting all standard promotion criteria with Reputation above seventy, Network at five or more, and Budget above forty — guaranteeing promotion if all criteria are met
4. WHEN the player selects Path B (Jump Ship), THE Game_Engine SHALL evaluate success using a probability check where the base success rate is forty percent, modified by plus two percent per point of Network above five and plus one percent per point of Reputation above sixty (capped at eighty percent)
5. WHEN Path B succeeds, THE Game_Engine SHALL trigger a special victory narrative about being poached by a competitor or launching a successful venture, with a unique corporate title
6. WHEN Path B fails, THE Game_Engine SHALL trigger a "Left Without a Safety Net" loss condition with a narrative about the new opportunity falling through and being unable to return to the previous company
7. WHEN Path A succeeds, THE Game_Engine SHALL trigger the standard promotion victory narrative with a corporate title reflecting steady internal advancement
8. IF the player selects Path A but does not meet all criteria, THEN THE Game_Engine SHALL deny promotion and allow the player to continue working toward criteria at the risk of hitting the career plateau timer
9. THE Game_Engine SHALL display the risk assessment for each path, showing the player's current stats and how they affect success probability for Path B

### Requirement 18: Work-Life Balance Setting

**User Story:** As a player, I want to set my work-life balance independently from pace, so that I have a separate dial for managing Morale drain and Energy recovery — mirroring Oregon Trail's rations system.

#### Acceptance Criteria

1. WHEN a Segment begins, THE Game_Engine SHALL prompt the player to choose a Work_Life_Balance setting after selecting Pace: Generous PTO Use, Standard Hours, or All-In
2. WHEN the player selects Generous PTO Use, THE Game_Engine SHALL reduce Morale drain by ten points per Segment, increase Energy recovery by five points per Segment, but reduce Reputation gain from events by twenty-five percent (representing being seen as less committed)
3. WHEN the player selects Standard Hours, THE Game_Engine SHALL apply no modifiers to Morale drain, Energy recovery, or Reputation gain (baseline behavior)
4. WHEN the player selects All-In, THE Game_Engine SHALL increase Morale drain by ten points per Segment, reduce Energy recovery by five points per Segment, but increase Reputation gain from events by twenty-five percent (representing being seen as highly dedicated)
5. THE Game_Engine SHALL apply Work_Life_Balance effects independently from and in addition to Pace effects, allowing the player to combine any Pace with any Work_Life_Balance setting
6. WHILE the player has Work_Life_Balance set to All-In for four or more consecutive Segments, THE Game_Engine SHALL increase the HR Event_Category fire probability by zero point one (representing HR concern about overwork patterns)
7. WHILE the player has Work_Life_Balance set to Generous PTO Use for four or more consecutive Segments, THE Game_Engine SHALL increase the Political Event_Category fire probability by zero point one (representing political vulnerability from perceived low commitment)
8. THE Game_Window SHALL display the current Work_Life_Balance setting alongside Pace in the Segment status bar

### Requirement 19: Favor Exchange System

**User Story:** As a player, I want a random coworker to occasionally offer me a take-it-or-leave-it resource trade at Landmarks, so that I face opportunistic decisions with uncertain value — mirroring Oregon Trail's TRADE.LIB barter system.

#### Acceptance Criteria

1. WHEN the player arrives at a Landmark, THE Game_Engine SHALL evaluate whether a Favor_Exchange opportunity is available by generating a random check with a base offer probability of ninety percent, modified upward by two percent per point of Network above three (capped at ninety-eight percent)
2. IF the random check fails (approximately ten percent base chance, reduced by high Network), THEN THE Game_Engine SHALL display a narrative indicating that no coworker has anything to offer at this Landmark
3. WHEN a Favor_Exchange opportunity is available, THE Game_Engine SHALL select a random source resource and a random target resource from the five player resources (Morale, Energy, Reputation, Network, Budget), ensuring the source and target are different
4. WHEN generating the exchange rate, THE Game_Engine SHALL calculate a base rate from the relative values of the two resources and apply a random multiplier between zero point five and two point zero, resulting in exchanges that may be favorable, neutral, or unfavorable to the player
5. WHILE the player's Network is above five, THE Game_Engine SHALL shift the random multiplier range to zero point seven through two point two, slightly favoring better deals for well-connected players
6. WHEN presenting the Favor_Exchange, THE Game_Engine SHALL display a named coworker with personality, a narrative description of the proposed trade, and the exact resource quantities involved (for example, "Danielle from Product says: 'I'll boost your Reputation by 15 if you spend 20 Budget helping my team launch.'")
7. WHEN presenting the Favor_Exchange, THE Game_Window SHALL offer exactly two options: accept or decline, with no negotiation or counter-offer available
8. WHEN the player accepts a Favor_Exchange, THE Game_Engine SHALL deduct the cost from the source resource and add the reward to the target resource
9. IF accepting a Favor_Exchange would cause the target resource to exceed its maximum value, THEN THE Game_Engine SHALL cap the target resource at its maximum and still deduct the full cost from the source resource
10. IF accepting a Favor_Exchange would reduce the source resource below zero, THEN THE Game_Engine SHALL disable the accept option and display a message indicating insufficient resources
11. THE Game_Engine SHALL offer at most one Favor_Exchange opportunity per Landmark visit, regardless of how many other actions the player takes at that Landmark
12. THE Game_Engine SHALL include the Favor_Exchange option in the Landmark menu alongside Resupply actions, Side_Quests, and Coworker_Advice

### Requirement 20: Scoring and Rating System

**User Story:** As a player, I want a scoring system that rewards difficult starting conditions, efficient play, and thorough exploration, so that I can compare runs and compete for high scores on a local leaderboard — mirroring Oregon Trail's MANAGEMENT.TXT high score system.

#### Acceptance Criteria

1. WHEN a winning run ends (player reaches Career_Track Level 5), THE Game_Engine SHALL calculate a base point total from remaining resources: two points per point of Morale, one point per point of Energy, three points per point of Reputation, fifty points per Network contact, and one point per point of Budget
2. WHEN calculating the base point total, THE Game_Engine SHALL add one hundred points per Landmark reached during the run
3. WHEN calculating the base point total, THE Game_Engine SHALL add five hundred points per Career_Track level achieved (Levels 1 through 5)
4. WHEN calculating the base point total, THE Game_Engine SHALL add twenty-five points per Side_Quest completed during the run
5. WHEN calculating the base point total, THE Game_Engine SHALL add seventy-five points per Landmark_Challenge survived during the run
6. WHEN calculating the base point total, THE Game_Engine SHALL add a speed bonus based on total weeks elapsed: five hundred bonus points if the run completes in under thirty weeks, three hundred bonus points if under forty weeks, one hundred bonus points if under fifty weeks, and zero bonus points otherwise
7. WHEN calculating the final Score, THE Game_Engine SHALL apply an education multiplier to the base point total: Master's Degree at one times, Bachelor's Degree at one point five times, Associate Degree at two times, and High School Diploma at three times
8. THE Game_Engine SHALL calculate the final Score as base points multiplied by education multiplier
10. WHEN the final Score is calculated, THE Game_Engine SHALL assign a Corporate_Rating based on score thresholds: "Unpaid Intern" for scores below one thousand, "Coffee Runner" for scores from one thousand to two thousand four hundred ninety-nine, "Cubicle Dweller" for scores from two thousand five hundred to four thousand nine hundred ninety-nine, "Middle Manager" for scores from five thousand to nine thousand nine hundred ninety-nine, "Vice President" for scores from ten thousand to nineteen thousand nine hundred ninety-nine, and "C-Suite Legend" for scores of twenty thousand or above
11. WHEN a winning run ends, THE Game_Engine SHALL store the player's name, final Score, Corporate_Rating, and education level in a local JSON leaderboard file
12. THE Game_Engine SHALL maintain a top ten leaderboard in the JSON file, sorted by Score in descending order, and discard entries below tenth place when a new entry is added
13. THE Game_Engine SHALL add entries to the leaderboard only for winning runs where the player reaches Career_Track Level 5
14. WHEN the player selects "View Leaderboard" from the main menu, THE Game_Window SHALL display the top ten entries showing rank, player name, Score, Corporate_Rating, and education level
15. IF the leaderboard file does not exist or is empty, THEN THE Game_Window SHALL display a message indicating no scores have been recorded yet
16. IF the leaderboard file is corrupted or unreadable, THEN THE Game_Engine SHALL display an error message, create a new empty leaderboard file, and continue without loss of game functionality

### Requirement 21: Visual Assets and Scene System

**User Story:** As a player, I want pixel art scene images that change based on my current location and situation, so that the game provides visual context and atmosphere like the original Apple II Oregon Trail's illustrated scenes.

#### Acceptance Criteria

1. THE Scene_System SHALL load pixel art scene images from a local assets directory in PNG format with a consistent resolution across all scene images
2. THE Scene_System SHALL maintain scene images organized into categories: Segment travel scenes (commute, office exterior, cubicle farm), Landmark scenes (conference room, boardroom, offsite venue, all-hands auditorium), and Event scenes (manager's office, HR meeting room, break room, server room)
3. WHEN the player enters a Segment, THE Scene_System SHALL display the appropriate travel scene based on the current Career_Track level
4. WHEN the player arrives at a Landmark, THE Scene_System SHALL display the scene image corresponding to that Landmark type (conference room for Quarterly Planning, boardroom for Board Presentation, auditorium for All-Hands, venue for Offsite Retreat)
5. WHEN a Corporate_Event is presented, THE Scene_System SHALL display the scene image corresponding to that event's context (manager's office for Leadership events, HR meeting room for HR events, break room for Social events, server room for Project events)
6. THE Scene_System SHALL support optional scene variations to reflect different corporate aesthetics (open floor plans, glass offices, modern skylines)
7. IF a scene image file is missing or unreadable, THEN THE Scene_System SHALL display a default fallback scene (generic office interior) without interrupting gameplay
8. THE Scene_System SHALL display scene images scaled to fit the top portion of the Game_Window without distortion, using nearest-neighbor scaling to preserve pixel art sharpness
9. THE Game_Engine SHALL provide the Scene_System with context data (current landmark type, event category, segment status) to determine which scene image to display
10. THE Scene_System SHALL support a minimum set of twelve distinct scene images: four Segment travel scenes, four Landmark scenes, and four Event scenes, with additional variants provided separately by the user
