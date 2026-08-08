---
name: godot-docs-search
description: Consult the local Godot documentation bundled in this skill BEFORE using web search. Use whenever the task needs Godot 4.x engine knowledge — looking up a Node/Resource class API (properties, methods, signals), verifying C# or GDScript patterns, checking how a system works (physics, navigation, animation, UI, save/load, input), or making engine-grounded architecture decisions.
---

# Godot Docs Search

Use this skill whenever the task depends on Godot knowledge that should be verified from the **local** docs first.

The skill bundles an offline, AI-friendly copy of the official Godot docs under `references/godot-docs/`. It is the primary source of truth — reach for the web only when local docs are insufficient.


## Doc Library Layout

`references/godot-docs/` is organized as:

| Folder | Content | ~Size |
|---|---|---|
| `classes/` | API reference for every built-in class | ~1079 |
| `tutorials/` | Topic guides: 2D/3D, physics, shaders, animation, UI, scripting, IO, navigation | ~398 |
| `getting_started/` | Step-by-step fundamentals (incl. `first_2d_game/`) | ~33 |
| `engine_details/` | Internals, file formats, build/API bindings | ~65 |
| `about/` | Intro, FAQ, licenses, release policy | ~7 |
| `index.md` | **Full navigation index** — every doc grouped by folder, with descriptions | — |

Run all search commands from the skill root so `references/godot-docs/` resolves cleanly.

## Query Workflow — Pick by Question Type

### A. Looking up a specific class / node / resource API  (most common)

Class docs follow a strict filename convention: **`classes/class_<lowercase_classname>.md`**.
PascalCase → all-lowercase, no separators.

| Class | File |
|---|---|
| `CharacterBody2D` | `classes/class_characterbody2d.md` |
| `NavigationAgent2D` | `classes/class_navigationagent2d.md` |
| `AnimationTree` | `classes/class_animationtree.md` |
| `HTTPRequest` | `classes/class_httprequest.md` |

So for an API question, **open the file directly** — no search needed:

```bash
# Read the class doc directly (fastest path)
cat references/godot-docs/classes/class_characterbody2d.md
```

Inside a class doc, jump to the relevant section:
- **Inherits** line — the type chain (find shared API upstream).
- **Description** — what the class is for and its caveats.
- **Properties / Methods / Signals / Enumerations / Constants** — exact API surface.
- **Tutorials** — cross-links to relevant guides in `tutorials/`.

If `class_<name>.md` does not exist (rare — enum/alias/non-class), fall back to:

```bash
# Find class files whose title matches, listing files only (-l) to cut noise
rg -l "^title: .*navigation" references/godot-docs/classes
```

### B. Asking about a concept, workflow, or "how do I…"

Start from `index.md` — it is a curated, Chinese-annotated table of contents:

```bash
# Find candidate doc paths in the index first, then open the file(s)
rg -i "save|persist|inventory" references/godot-docs/index.md
```

Then open the matched `.md` path(s) and read only what the task needs.

### C. Fuzzy / not sure of the exact term or filename

```bash
# List files that mention a term anywhere in the body (-l = files only, no noise)
rg -il "move_and_slide" references/godot-docs
```

`rg` tip: in a 1583-file library, always use **`-l` / `-i`** and prefer a precise term over a broad OR pattern (`a|b|c|d` returns hundreds of hits). Narrow first, then read.

### D. Web — last resort

Only if local docs are missing, outdated, or clearly incomplete. Say so explicitly before browsing.

## Search Commands

Primary tool: `rg` (fast, recursive, cross-platform). Fallback on Windows: PowerShell `Select-String`.

```powershell
# rg (preferred) — recurse, list matching files only
rg -il "<term>" references/godot-docs/<folder>

# Locate a class by its title (frontmatter)
rg -l "^title: <ClassName>$" references/godot-docs/classes

# PowerShell fallback when rg is unavailable
Get-ChildItem references/godot-docs/classes -Recurse -Filter *.md |
  Select-String -Pattern "<term>" -List
```

## Reliable Starting Points (verified paths)

Classes (open directly by name):
- `references/godot-docs/classes/class_characterbody2d.md`
- `references/godot-docs/classes/class_tilemap.md`
- `references/godot-docs/classes/class_navigationagent2d.md`
- `references/godot-docs/classes/class_animationtree.md`
- `references/godot-docs/classes/class_area2d.md`
- `references/godot-docs/classes/class_resource.md`

Tutorials:
- `references/godot-docs/tutorials/physics/using_character_body_2d.md`
- `references/godot-docs/tutorials/navigation/navigation_introduction_2d.md`
- `references/godot-docs/tutorials/scripting/resources.md`
- `references/godot-docs/tutorials/scripting/singletons_autoload.md`
- `references/godot-docs/tutorials/io/saving_games.md`
- `references/godot-docs/tutorials/ui/index.md`

Navigation: `references/godot-docs/index.md` (full TOC).

## Answering Rules

- Base answers on local docs when they cover the question.
- Cite the exact doc path(s) you relied on (prefer `references/godot-docs/...` paths — they survive folder migration).
- If local docs are incomplete, say so **before** switching to the web.
- Prefer Godot-native patterns over generic, engine-agnostic advice.
- Keep explanations practical and implementation-oriented.
- Match the language the user or project uses (C# or GDScript); do not mix them in one answer.

## Maintenance

- Docs are regenerated by `rst_to_md.py` from the upstream RST repo; never hand-edit files under `references/godot-docs/` — changes will be overwritten.
- The skill is a standalone folder: keep `SKILL.md` + `rst_to_md.py` together with `references/godot-docs/`. Do not assume a root-level `godot-docs/` exists at the destination.
