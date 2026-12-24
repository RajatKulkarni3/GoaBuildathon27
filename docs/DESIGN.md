# Design Guide — APK Risk Analyser

> Stage A design specification. No product screens or charts are built yet; Stage B will implement this system.

## 1. Who We Are Designing For
A **non-technical, middle-aged person** who just received an APK on WhatsApp, SMS, or email ("your KYC is expiring", "pay your electricity bill", "wedding invitation") and may feel **worried, rushed, or unsure**.

- **Primary goal:** help them understand *what to do* in under **10 seconds**, without feeling blamed or panicked.
- **Core rule:** if a choice helps an expert but confuses the primary user, hide it inside the **Expert view** toggle (off by default).
- **Calm, never alarmist:** clear instructions, everyday words, generous whitespace, and one main action per screen.
- **Never call an app "safe":** even the lowest band reminds users not to install apps sent in messages and to use the official app store.

## 2. Colour Tokens (Light & Dark)
Every verdict uses **colour + icon + plain text** together (never colour alone). All text pairs target **WCAG AA (>= 4.5:1)**; body copy aims for **>= 7:1** where practical.

### Surfaces & Ink
| Token | Light | Dark | Usage |
| --- | --- | --- | --- |
| `--bg-canvas` | `#F6F7F5` | `#0F1419` | Calm warm off-white / deep slate page background |
| `--bg-surface` | `#FFFFFF` | `#182028` | Cards, navigation bar, sheets |
| `--bg-subtle` | `#ECEFE9` | `#222C36` | Secondary panels, tooltips, table headers |
| `--border-default` | `#CFD6CE` | `#33414E` | Subtle hairline borders (1px) |
| `--border-strong` | `#6E7B71` | `#748798` | Focused controls and interactive outlines |
| `--ink-primary` | `#16201B` | `#F2F5F3` | Headings and primary instructions |
| `--ink-secondary` | `#3F4D45` | `#C0CBC5` | Body text, explanations, helper labels |
| `--ink-muted` | `#5B6961` | `#95A59D` | Dates, footnotes, secondary captions |
| `--accent-action` | `#175CD3` | `#6BA4FF` | Primary button ("Check an app"), links |
| `--accent-action-hover` | `#1248A8` | `#8BB8FF` | Hover / active primary action |
| `--accent-on-action` | `#FFFFFF` | `#0B1218` | Text on primary button |
| `--focus-ring` | `#0E7090` | `#5CE1E6` | 3px visible keyboard focus ring |

### Verdict / Risk Band Tokens
*(Always paired with a distinct icon and written band label.)*

| Band | Icon | Light Bg / Border / Ink | Dark Bg / Border / Ink | Never Say |
| --- | --- | --- | --- | --- |
| **High risk** (`70+`) | Octagon Alert | `#FEF2F2` / `#B42318` / `#7A140D` | `#3A1716` / `#F97066` / `#FEE4E2` | Do not blame user; say "Do not install this" |
| **Needs review** (`35–69`) | Triangle Alert | `#FFFBEB` / `#B54708` / `#7A2E0E` | `#362712` / `#FEC84B` / `#FEF0C7` | Do not say "probably fine" |
| **No major indicators found** (`<35`) | Info Circle | `#EFF6FF` / `#1D4ED8` / `#1E3A8A` | `#15253A` / `#60A5FA` / `#DBEAFE` | **Never say "safe"** — still advise official app store |
| **Sample badge** | Sparkle / Tag | `#F3E8FF` / `#6B21A8` / `#4C1D95` | `#2B1B3D` / `#C084FC` / `#F3E8FF` | Always visibly marked `Sample` |

*(Note: Deliberately uses calm blue — **not green** — for "No major indicators found" so colour never implies an app is guaranteed safe.)*

### Neutral Status Tokens
- **Connected (USB / server reachable):** `#0F766E` ink / `#E6F6F4` bg (light) · `#5EEAD4` ink / `#122D2B` bg (dark) + check-circle icon.
- **Unreachable / offline:** `#7A2E0E` ink / `#FFFBEB` bg (light) · `#FEC84B` ink / `#362712` bg (dark) + plug-off icon.

## 3. Typography & Spacing Scale
- **Font stack:** system UI sans (`system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", "Noto Sans Devanagari", sans-serif`) so Hindi and Marathi scripts render cleanly once added and zero external font tracking is needed.
- **Numeric / code (Expert view only):** `ui-monospace, SFMono-Regular, Menlo, monospace` with `tabular-nums`.
- **Root size:** `18px` default (`1.125rem`) — respects browser/Android system font scaling (never lock pixel heights that clip enlarged text).

| Role | Size / Line-height | Weight | Usage |
| --- | --- | --- | --- |
| Verdict Headline | `clamp(1.65rem, 4vw, 2.25rem)` / `1.2` | `700` | "Do not install this" |
| Page Title | `1.6rem` / `1.25` | `700` | Screen headings |
| Section Heading | `1.25rem` / `1.35` | `600` | "Why we are worried", "What to do next" |
| Body / Reason | `1.05rem` (`~19px`) / `1.6` | `400` | Plain-language explanations (max `62ch`) |
| Button Label | `1.05rem` / `1.2` | `600` | Primary actions |
| Meta / Caption | `0.9rem` (`~16px`) / `1.45` | `400` | Dates, sample labels, footnotes |

- **Spacing:** 4px base unit (`4, 8, 12, 16, 24, 32, 48`).
- **Touch targets:** minimum **48×48 dp/px** on every button, link, nav tab, toggle, and tooltip trigger.
- **Tooltips:** every hover tooltip also opens and dismisses on **tap** and **keyboard focus/Escape**.
- **Radius:** `12px` cards, `10px` buttons, `999px` status chips.
- **Motion:** minimal (`<= 180ms` ease-out); honours `prefers-reduced-motion: reduce`.

## 4. Layout Sketches

### Laptop / Desktop (`>= 1024px`)
Single calm column centered at `max-width: 760px` on the primary path (`max-width: 1120px` inside Expert view).

```
+-------------------------------------------------------------------+
| [Shield] APK Risk Analyser     [Check] [History] [Help]  [Expert] |
+-------------------------------------------------------------------+
|                                                                   |
|                    Check an app before installing                 |
|         Received an app file in WhatsApp, SMS, or email?          |
|         Checking it here never runs it on your phone.             |
|                                                                   |
|   +-----------------------------------------------------------+   |
|   |                                                           |   |
|   |                [  Choose an app file  ]                   |   |
|   |             or drag and drop the .apk here                |   |
|   |                                                           |   |
|   +-----------------------------------------------------------+   |
|                                                                   |
|                      [ Try a sample report ]                      |
|                                                                   |
|   Status: (*) Computer connected (localhost)      [Light / Dark]  |
+-------------------------------------------------------------------+
```

Result screen (primary view):
```
+-------------------------------------------------------------------+
| [Back to Check]                                      [Expert OFF] |
+-------------------------------------------------------------------+
| [!]  HIGH RISK                                                    |
|      Do not install this app                                      |
|      Checked: 24 Dec 2026  •  Labelled: [Sample] (if sample)      |
+-------------------------------------------------------------------+
|  Why we are worried (up to 3 plain reasons)                       |
|  1. It can read your bank OTP text messages.          [Learn more]|
|  2. It asks to watch and tap your screen for you.     [Learn more]|
|  3. It says "electricity bill", not a chat or tool.   [Learn more]|
+-------------------------------------------------------------------+
|  What to do right now                                             |
|  [ ] Do not install or open the file.                             |
|  [ ] Delete it from your downloads and chat.                      |
|  [ ] Warn the sender by calling them directly.                    |
|                                                                   |
|  [ I already installed it ]    [ Send to someone I trust ]        |
|                                                                   |
|  > Show details (score, evidence, export — Expert view)           |
+-------------------------------------------------------------------+
```

### Phone / Android App (`360px–430px`)
Bottom navigation bar (48–64dp targets), safe-area padding (`env(safe-area-inset-*)`), single primary action per screen, keyboard-safe scrolling.

```
+---------------------------+
| APK Risk Analyser  [Conn] |  <- top bar with server status dot + text
+---------------------------+
|                           |
| Check an app before       |
| installing                |
|                           |
| Never runs on your phone. |
|                           |
| +-----------------------+ |
| |                       | |
| | [ Choose an app file ]| |  <- >= 56dp tall button
| |                       | |
| +-----------------------+ |
|                           |
|  [  Try a sample  ]       |
|                           |
| Received on WhatsApp?     |
| Tap Share -> APK Risk     |
| Analyser.                 |
|                           |
+---------------------------+
| Check | Result | Hist | ? |  <- bottom nav (>= 48dp each)
+---------------------------+
```

*Phone connection banner (when unreachable):* calm amber strip explaining "Your computer isn't connected right now. Plug in the USB cable and run the helper, then tap Retry." + `[ Retry ]` + `[ Connection settings ]`.

## 5. Chart Styles (Expert View Only)
Built with **Apache ECharts** from real data only. Never shown in default non-technical mode.

- **One question per chart** (stated as the chart title), e.g., *"Which checks pushed the score up or down?"*.
- **One-line plain takeaway** immediately below the title before the graphic.
- **Accessible table fallback** directly beneath every chart (`<details>` or visible toggle) so screen readers and small screens never lose data.
- **Narrow-screen redesign (not just shrinking):**
  - Score gauge -> compact horizontal stacked bar (`Rule` vs `Model`) with direct numeric labels on `<640px`.
  - Feature waterfall -> vertical ranked bar list with `+` / `-` arrows and text direction.
  - Permission risk matrix -> grouped horizontal pairs (`This app` vs `Typical benign` vs `Typical malware`).
  - Network graph -> collapsible grouped list (`Permissions`, `APIs`, `Domains`) on phones, interactive force graph on desktop.
  - Analytics & Model charts -> single-column stacked cards with direct end-labels, zero rotated axis text.
- **Palette (colour-blind-safe):**
  - Increases risk: `#B42318` (light) / `#F97066` (dark)
  - Decreases risk: `#175CD3` (light) / `#6BA4FF` (dark)
  - Neutral / baseline: `#6E7B71` (light) / `#95A59D` (dark)
  - Secondary series: `#6B21A8` (light) / `#C084FC` (dark)
- **Patterns & labels:** use hatching/dashed lines + direct value labels alongside colour so bars and curves remain distinguishable in greyscale.
- **Tooltips:** interactive on hover, tap, and keyboard focus; plain-language glossary tooltip on every technical term.

## 6. Empty, Loading & Error States
- **Empty History:** calm sentence explaining past checks appear here, plus `[ Check an app ]`.
- **Loading / Progress:** real pipeline stage names in plain words ("Opening the file safely…", "Checking what it can do…"), never fake progress percentages.
- **Error (corrupt / oversized / non-APK / server unreachable):** say what happened in one sentence, reassure that nothing was installed or executed, and give the exact next step (`Try another file`, `Retry connection`, `Check USB helper`).
