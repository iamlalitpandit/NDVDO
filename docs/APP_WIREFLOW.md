# 2 Min News — Consumer App Wireflow

> Wireframe-level (text + Mermaid) flows for the core journeys: **onboarding → finite brief → breaking → "story so far."** Design principle: *respect time, build trust, create a daily habit through utility — not infinite-scroll addiction.*

---

## 0. Navigation map (top level)

```mermaid
flowchart LR
    Splash --> Onboard[Onboarding]
    Onboard --> Brief[Daily Brief]
    Brief <--> Breaking[Breaking]
    Brief --> Story[Story Player]
    Story --> Timeline[Story So Far]
    Brief --> Explore
    Brief --> Search
    Brief --> Following
    Following --> Story
    Search --> Story
```

Bottom nav (4 tabs, deliberately minimal): **Brief · Breaking · Following · Search**.

---

## 1. Onboarding (< 30 seconds, value before friction)

**Goal:** language → topics → location, and show a great video *before* asking to register.

```mermaid
flowchart TD
    A[Open app] --> B[Pick language-s\nEN / HI / TA / MR ...]
    B --> C[Tap 5-8 topics\nNational, Sports, Tech, Business, Local...]
    C --> D[Set location\nfor local news - skippable]
    D --> E[Show ONE great sample video\nimmediately - no signup wall]
    E --> F{Like it?}
    F -->|Swipe up| G[Continue into Brief]
    F -->|Optional later| H[Soft register\nfor follow + sync]
```

Wireframe (Onboarding — topics step):
```
+--------------------------------------+
|  What do you want to know about?     |
|                                      |
|  [ National ]  [ World ]  [ Sports ] |
|  [ Business ]  [ Tech  ]  [ Local  ] |
|  [ Health   ]  [ Cinema]  [ Science] |
|                                      |
|  Pick at least 3                     |
|                                      |
|            [  Continue  ]            |
+--------------------------------------+
```

---

## 2. Daily Brief — the core screen (a feed that ENDS)

**Goal:** a finite, ranked set ("Your 2 Min News — 8 stories, ~12 min") that gives *closure*. Closure is what brings users back tomorrow. Infinite mode lives behind "Explore."

```mermaid
flowchart TD
    A[Open Brief] --> B[Fetch finite ranked set\nGET /app/v1/feed/brief]
    B --> C[Editorial importance floor\nbig story shown to everyone]
    C --> D[Vertical full-screen video #1]
    D -->|swipe up| E[Video #2 ... #N]
    E --> F{Reached end?}
    F -->|Yes| G[\"You're all caught up\"\nclosure screen]
    G --> H[Suggest: Explore / Following / set evening reminder]
    D -->|tap| I[Story actions:\nfollow entity, share, story-so-far]
```

Wireframe (Brief — video card):
```
+--------------------------------------+
|  *** LIVE *** (only if breaking)     |
|                                      |
|        [ vertical video 9:16 ]       |
|                                      |
|  Metro Phase 3 opens to public       |
|  National - 0:18 / 1:32              |
|  [CC] subtitles on                   |
|                                      |
|  (Follow +)  (Share)  (Story so far) |
|  --- swipe up for next ---           |
|  progress: o o o o * . . .  (4/8)    |
+--------------------------------------+
```

Wireframe (Brief — closure screen):
```
+--------------------------------------+
|        You're all caught up          |
|     8 stories - ~12 min today        |
|                                      |
|   [ Explore more ]  [ Following ]    |
|   Remind me for the evening wrap?    |
|            [ Yes ] [ No ]            |
+--------------------------------------+
```

---

## 3. Breaking News (distinct, trust-forward)

**Goal:** visually different treatment + push, with a **live verification status** that updates as the story firms up. Showing verification state in real time is a unique trust feature.

```mermaid
flowchart TD
    A[Breaking push notification] --> B[Breaking screen\nGET /app/v1/breaking]
    B --> C[Banner: BREAKING + verification badge]
    C --> D{verification_status}
    D -->|developing| E[Amber: \"Developing - verifying details\"]
    D -->|partially_verified| F[Blue: \"Partially verified\"]
    D -->|verified| G[Green: \"Verified\"]
    E --> H[Auto-refresh as Story Object updates]
    F --> H
    G --> H
    H --> I[Tap -> Story player + Story so far]
```

Wireframe (Breaking card):
```
+--------------------------------------+
|  !! BREAKING            [ Developing ]|
|                                      |
|        [ vertical video 9:16 ]       |
|                                      |
|  Court verdict on election petition  |
|  Updated 2 min ago                   |
|  Status: verifying details...        |
|                                      |
|  (Story so far)   (Share)            |
+--------------------------------------+
```

---

## 4. "Story So Far" — catch up on any ongoing story in 2 minutes

**Goal:** auto-assembled timeline from the Story Object history. The retention weapon — the only place to instantly understand an evolving story.

```mermaid
flowchart TD
    A[Tap \"Story so far\"] --> B[GET /app/v1/story/:id/timeline]
    B --> C[Show headline + current status]
    C --> D[Vertical timeline of events\nnewest first, each 1-line + ts]
    D --> E[Optional: 60s recap video of the whole arc]
    E --> F[Follow this story -> push on next update]
```

Wireframe (Story So Far):
```
+--------------------------------------+
|  Story so far: Election petition     |
|  Status: Verified                    |
|                                      |
|  o  Today 14:02  Verdict delivered   |
|  |                                   |
|  o  Today 09:10  Hearing concluded   |
|  |                                   |
|  o  Yesterday    Petition filed      |
|                                      |
|  [ Watch 60s recap ]                 |
|  [ Follow this story ]               |
+--------------------------------------+
```

---

## 5. The daily-habit loop (why users open it 3+ times/day)

```mermaid
flowchart LR
    M[Morning brief\ncommute] --> N[Midday breaking\npush]
    N --> E[Evening wrap\nclosure]
    E --> M
    F[Entity follow\nteam/stock/politician] -.push.-> N
    L[Local news] -.pull.-> M
    S[Shareable explainers] -.organic growth.-> M
```

Three ritual moments (morning / midday / evening) + entity-follow pushes + local news + shareable explainers. **Notifications capped at 2–3/day by default** — discipline is a feature, over-notifying kills news apps.

---

## 6. Screen ↔ API map

| Screen | Endpoint (see [openapi.yaml](./api/openapi.yaml)) |
|---|---|
| Onboarding | `POST /app/v1/onboarding` |
| Daily Brief | `GET /app/v1/feed/brief` |
| Explore | `GET /app/v1/feed/explore` |
| Breaking | `GET /app/v1/breaking` |
| Follow topic/entity | `POST /app/v1/follow` |
| Story So Far | `GET /app/v1/story/{story_id}/timeline` |
| Search | `GET /app/v1/search` |
| Engagement (per-second) | `POST /app/v1/events` |

> Every screen emits per-second engagement events → the proprietary retention dataset (the moat). Completion rate by language & topic is the North Star.
