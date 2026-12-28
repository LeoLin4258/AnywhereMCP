# Desktop console design

Status: draft for owner approval on 2026-12-28. This is the design system and
wireframe pass for D8 (issue #8). It does not replace the frozen owner API
contract in `docs/OWNER-API.md`. Desktop UI work in D1 starts only after the
pages here are approved.

The editable Figma file is [AnywhereMCP Desktop Console](https://www.figma.com/design/uOsgTxoDulRnYte71utC2k), created 2026-12-28. The Foundations page holds the light and dark tokens, typography, controls, ledger states and screen index. The Screens page holds the 13 frames laid out in a two-column review grid, including the dark approvals view, the channels tab and the Add connection drawer. Frames are 1440 px wide; long pages extend past 900 px so the full content can be edited, while the desktop viewport stays 1440 x 900 with native window chrome. Review and refinement happen in that file; implementation waits for owner approval.

The HTML review artifact is [`docs/design/console.html`](design/console.html). Open
it in a browser to switch pages, toggle the theme, and open the Add connection
sheet. Static captures for GitHub review live in `docs/design/shots/`. The HTML
is a design file, not production code; the Svelte console in `web/` stays as it
is until D1 and D2.

## What came from where

- The private `konten` notes were read as a preference check only. No private
  file, image, Figma frame or copy was copied into this repository.
- The Geist font file was copied from the existing `web/` npm dependency with
  its license into `docs/design/fonts/`. Icons are the Lucide paths already
  used by `web/`.
- Workspace name, tokens, requests, jobs and notes in the wireframes are
  invented sample data. They do not describe a real machine or account.
- The HTML uses the same feature set and field names as the owner API snapshot.
  Where a page shows something the API does not have today, it is marked in the
  page notes below and must not be built until it exists.

## Dials

VARIANCE 5, MOTION 2, DENSITY 8.

The console is a working desk, not a landing page. It stays left aligned, uses
asymmetric splits when one side carries more weight, and spends density on
ledger rows, hairline rules and monospace metadata. Motion is limited to press
feedback and short state changes. There are no entrance animations.

## Atmosphere

Calm paper surfaces, forest green ink and a dark green rail. The owner sees
status and evidence first; decoration stays out of the way. Warnings are amber
only while a request is pending, and brick red appears only for rejected,
failed, locked or destructive states. Everything else is quiet.

The dark sidebar keeps the brand mark's orange. That orange is a logo colour,
not an interactive accent. The single interface accent is the forest green
family.

## Signature element: the decision ledger

Every approval, recorded run, connection row, workflow run and suggested chat
tool uses one ledger entry: a narrow state rail on the left, a mono metadata
line for actor and time, the plain-language action, inline evidence such as a
diff or arguments, and the decision controls at the end of the entry. The same
shape carries through Overview, Approvals, Connections, Policies, Workflows,
Activity and Chat.

This is the object the product is about: an agent asks, the owner decides, and
the outcome stays on record. It is sustained across the console instead of
being one decorative hero.

## Palette and roles

| Token | Light | Dark | Role |
| --- | --- | --- | --- |
| `--paper` | `#f2f1ea` | `#101612` | app background |
| `--surface` | `#fbfbf8` | `#161e19` | ledgers and panels |
| `--surface-2` | `#ffffff` | `#1b241f` | raised controls and diff body |
| `--ink` | `#18211b` | `#edf2eb` | primary text |
| `--muted` | `#5c685f` | `#a4b2a8` | supporting text and metadata |
| `--line` | `#d8ddd2` | `#28352e` | hairlines and borders |
| `--accent` | `#1e5b44` | `#7ac7a1` | primary action, allowed, active |
| `--accent-tint` | `#e3eee7` | `#1f352a` | approved and informational tint |
| `--attention` | `#a96510` | `#edb25f` | pending approvals and leases |
| `--danger` | `#a53d30` | `#f08c78` | reject, destructive, locked |
| `--rail` | `#111a16` | `#0d1310` | navigation rail |
| `--brand` | `#f07b45` | `#f07b45` | logo mark only |

Rules: no pure `#000000`, no purple or neon gradients, no glow shadows, no
third decorative accent. Status always has a label, not colour alone. Contrast
is checked when the tokens move into `web/src/style.css` during D1.

## Typography

- Interface and headings: Geist variable, already a `web/` dependency.
- Data, IDs, tool names, timestamps, diff lines: monospace. The wireframe falls
  back to system monospace because Geist Mono is not a current dependency. Add
  the matching Geist Mono package in D1 or keep the documented fallback.
- Scale: page title 24/1.25 at 650; section title 15/1.35 at 620; body 13.5;
  supporting copy 12; metadata 11 in mono. No oversized H1 and no tracked
  uppercase eyebrow labels.
- Numbers in stat strips and token metadata use tabular monospace so counts do
  not jump when the snapshot refreshes.

## Layout and window

- Native Tauri window chrome. The app does not draw its own traffic lights or
  window buttons. The in-app top bar is 56 px: workspace crumb on the left,
  sync state, refresh, theme and Kill switch on the right.
- Left rail is 232 px and stays fixed on desktop. It holds the workspace name
  and state, three nav groups (Gateway, Workspace, Automate), Settings, and the
  version and loopback endpoints at the bottom.
- Content is capped at 1120 px inside the remaining area. Sections use top
  rules and spacing instead of wrapping every block in a card. Panels appear
  only where a form, endpoint or evidence block needs grouping.
- The mock targets 1440 x 900 and a practical minimum window of 1024 x 700.
  Below 980 px paired columns collapse; below 760 px the rail becomes a top
  navigation band. No horizontal scrolling at the tested widths.

## Desktop behaviour (proposal for D1)

- The app opens already signed in by reading `admin.key` from the user-only
  state directory. It never asks for the key again unless the file is missing
  or rejected. In that case the empty screen shows the state path and the
  command `anywheremcp admin-key`, matching the current sign-in help.
- If no gateway is running, the app offers to start one for the remembered
  workspace or attach to the configured loopback port. The owner API stays on
  loopback.
- Tray menu: Open console, Pause access (or Resume access), Kill switch,
  Quit. Tooltip: `AnywhereMCP · Gateway running · 2 pending` (state changes to
  paused or locked). Closing the window keeps the tray process alive when the
  setting in Settings is on.
- The Kill switch keeps its confirmation dialog and states what will be
  revoked. The locked state shows an unlock control and explains that access
  stays paused until resumed.

## Components and states

- Buttons: primary forest solid, secondary outline, ghost for low-risk
  actions, danger outline or tint for reject, revoke and rollback. Press moves
  the control down 1 px. Minimum height 34 px on desktop, 44 px for primary
  mobile tap targets after collapse.
- Inputs: label above, helper below, error below in danger colour. Focus ring
  uses the accent tint plus border. No floating labels.
- Ledger entry: 3 px state rail (grey neutral, amber pending, green approved,
  brick denied), tool or item name, state tag, mono timestamp or countdown,
  evidence block, then decision controls right aligned.
- Diff block: monospace, green additions and brick deletions, context muted.
  Large diffs collapse to a summary line with the full arguments behind a
  disclosure.
- Notices: green for state/success, amber for attention, brick for danger.
  Errors are inline and name the failed operation and next step.
- Save bars stick above the content while a form is dirty and say what saving
  affects. Models and Policies show Discard and Save together.
- Loading: skeleton rows keep the height and rhythm of ledger entries. No
  spinner in the page body. Offline state shows a top banner with Retry and
  the last successful sync time.
- Empty states name the next action: no connections, no pending approvals, no
  memory entries, no chat model, no jobs registered, no runs matching a filter.
- Paused and locked: a slim amber banner while paused; a full banner above the
  page while locked, with Unlock gateway and a note that tokens and schedules
  stay disabled.
- Token creation: the Add connection sheet closes into a one-time reveal block
  with Copy and a warning that the token cannot be retrieved again.

## Pages

### Overview (kept as the landing page)

The issue list for D8 names nine pages and omits Overview, which exists in the
console today. This draft keeps it as the home screen: endpoint copy, a single
stat strip for active connections, pending decisions and memory entries, and a
recent decision ledger. If the owner prefers Connections as the landing page,
Overview folds into it without changing the other pages.

### Connections

Endpoint block, allowed tunnel hostnames with limit awareness, and active
tokens as ledger rows. Each row shows name and id, access mode, lease or "no
lease until revoked", scope, and Revoke. Add connection opens a right sheet
with name, access, lifetime, lease minutes and an optional tool/job scope.
That sheet and token reveal are the only creation path.

### Approvals

Tabs for the queue and channels. Pending entries show tool, agent, request id,
countdown, a plain summary, diff or arguments, channel delivery status and
Reject / Approve once. Resolved entries stay in a quieter recently-decided
list. The Channels tab lists Telegram, WhatsApp Business, signed webhook and
ntfy with configured and enabled states, setup environment variable snippets
and the privacy note about paths. The current console mixes both on one page;
the tab split keeps review focused.

### Policies

Connection defaults, tool permissions, and concurrent access. Tool rules are
rows with a three-way Allow / Ask / Deny control and a short description. The
concurrency block includes active slots with Release slot. A sticky save bar
states that saving expires open approvals and does not change existing token
lifetimes. Saving a local draft never overwrites a newer policy without a
reload prompt.

### Memory

Search with Keyword / Hybrid / Semantic mode, New entry composer for a note or
handoff, export, and a ledger of shared entries. Each entry shows kind, author,
time, text and delete. The wireframe shows similarity only when a search has
run. The empty and no-results states offer clearing the search or creating the
first note.

### Chat

Model header with endpoint and local badge, transcript, shared-context
disclosure, and suggested tool calls in a ledger proposal block. A tool
proposal needs an agent token before Submit request or Resume request, so tool
access still uses a scoped token and policy. The composer holds the message,
"Use shared memory", "Suggest tools" and Send. If chat is off, the page shows a
single setup panel linking to Models.

### Workflows

Workflow rows show name, schedule, state, step count and the ordered step list,
with Run, Duplicate, Edit and Delete. New workflow opens the editor with a
name, repeat minutes (0 for manual), up to 12 ordered job steps with reorder
and remove, and a warning when a schedule runs without further approval.
Registered jobs from `jobs.toml` are listed read-only with command, timeout and
current rule. A failed step stops the workflow and its schedule.

### Models

Paired Chat and Embeddings panels: provider, endpoint, model name, Find models,
Test model, remote-endpoint consent when applicable, and inline test outcome.
The Memory index block holds default search mode, minimum similarity, retention
in days, indexed count with progress, Clear index and Rebuild. Changing the
embedding model clears vectors and keeps notes; the copy says so before save.

### Activity

Tool runs with filter by connection and Export activity, then File recovery
with checkpoints and Roll back, then the event log. Multi-column numbers stay
monospace. Outcome tags reuse approved, pending and denied colours. Export
wording states that arguments and results are excluded.

### Settings

Desktop app truth block (key loaded from `admin.key`, workspace and endpoints,
version), tray behaviour, appearance theme, connectors from the vault, and the
Virtual desktop controls. Approval channel setup stays under Approvals because
it is part of the decision flow. Desktop-only capabilities that do not exist
in the API yet, such as "close window keeps tray alive", are proposals for D1
and need backend support before they appear in the shipped app.

## Motion and accessibility

- Only state changes use motion: 120 to 160 ms on opacity and transform for
  notices, sheet slide-in and pressed buttons. All motion sits inside
  `prefers-reduced-motion: no-preference`.
- Focus rings are always visible. Ledger actions are real buttons, not row
  clicks. The drawer traps focus and Escape closes it. The current console
  reuses native selects and checkboxes; keep them reachable by keyboard.
- Status is never colour alone: tags carry words, counts have labels, icons
  have accessible names.

## Approval needed

1. Direction: keep the existing paper and forest-green console, tightened
   around the decision ledger, or explore an alternate visual direction first.
2. Overview stays as the home screen, or Connections becomes home.
3. Settings grouping: connectors and virtual desktop move there, approval
   channels stay under Approvals.
4. Defaults: theme default (Light or System) and whether the tray setting
   starts on.
5. Whether to add Geist Mono as a dependency or keep system monospace.
6. Min window 1024 x 700 and native window chrome are acceptable.
7. Figma: this repository holds the HTML prototype and PNG captures. Import
   into the owner's Figma can happen after the direction is approved, or the
   owner can review these files directly and sign off.

When these are answered and the nine pages (plus Overview) are approved, D8 is
done and D1 desktop UI work can start against `docs/OWNER-API.md`.
