---
name: skill-routing-governance
description: >
  Use when Hermes skills have grown beyond a handful and need explicit routing, trigger governance, and maintenance. Activate when you want a central skill router, AGENTS.md routing table, auto-update discipline for newly created skills, and a repeatable way to decide which skill to load for which user request.
tags:
  - skills
  - routing
  - governance
  - agents
  - architecture
version: 1
---

Goal
- Turn a pile of skills into a routed system.
- Ensure Hermes loads the right skill early instead of vaguely knowing many skills exist.
- Keep AGENTS.md thin while making routing durable and updateable.

Use when
- The user wants broad routing coverage across many skills.
- New skills are being added and trigger rules are starting to drift.
- AGENTS.md needs a central routing table or references to routing docs.
- You want every non-trivial task type to have a preferred skill path.

Do not use when
- There are only a few skills and routing can remain implicit.

Core routing policy
1. Separate hard rules from routing tables.
2. Keep AGENTS.md compact:
   - global hard rules
   - graphify/project rules
   - one short mandatory skill-routing section
3. Put large routing catalogs in a dedicated markdown file.
4. Create one canonical router skill that explains:
   - how to choose a skill
   - which domains map to which skills
   - how to update routes when a new skill appears
5. New skill rule:
   - when creating a durable new skill, also update the central routing catalog if the skill has clear trigger conditions.

Routing design pattern
- Layer 1: universal priorities
  - security review before trusting external repos/tools/skills
  - project-specific mandatory skills before generic ones
  - compact/cheap paths before expansive ones
- Layer 2: domain router
  - software-development
  - github
  - research
  - productivity
  - media
  - apple
  - etc.
- Layer 3: task trigger phrases
  - concrete user intents, artifacts, file types, repo states, or failure modes that should activate a skill

Required outputs when applying this skill
1. Audit current skills.
2. Group them by domain and trigger condition.
3. Produce a canonical routing markdown file.
4. Produce a skill index (`.hermes/routing/skill-index.json` and/or `.md`) that records, at minimum, for each skill: grade (good/middling/bad), trigger phrases, priority, supersedes/overlaps, and whether security review is required first.
5. If working under `~`, also produce a local-project router at `.hermes/routing/project-router.md` covering high-value repos, nearest `AGENTS.md`/`CLAUDE.md`, project-specific command constraints, and preferred project-local skills.
6. If package-manager-installed workspaces are in play (Homebrew, npm global, npx cache, site-packages), also add package-prefix routing and, for npm global, a dedicated `.hermes/routing/npm-global-router.md` catalog when package count is non-trivial.
7. Update AGENTS.md with a thin routing rule that points to the canonical router and, for `~`, also to the project router.
8. Add thin global-routing backlink sections to high-value local project entry docs (`AGENTS.md` / `CLAUDE.md`) so repo-local instructions point back to the canonical global routers without copying their full contents.
9. If needed, create or patch a router skill so Hermes can explicitly load it.
10. State the maintenance rule: any new skill with stable triggers must also update routing docs; any newly identified high-value local project with stable workflow rules must update the project router in the same task; meaningful npm global package routes must update the npm-global router in the same task.

Recommended files
- `.hermes/routing/skill-router.md`
- top-level `AGENTS.md` with a short route-to-router rule
- optional skill: `skill-routing-governance`

Minimal AGENTS.md pattern
- Before choosing a workflow skill, read `.hermes/routing/skill-router.md` when the task is non-trivial, cross-domain, or likely covered by an existing skill.
- When creating a new durable skill, update `.hermes/routing/skill-router.md` in the same task.

Maintenance checklist
- Does each high-value skill have explicit trigger phrases?
- Are overlapping skills ordered by preference?
- Are project-specific skills preferred over generic skills where appropriate?
- Are stale or low-quality skills demoted in routing?
- Did a newly created skill get a routing entry?

External skill-system intake pattern
- For external "skill OS" / agent-runtime repos, prefer Learn + Absorb before Install.
- Treat host-target installers that write into real agent homes (`~/.codex`, `~/.claude`, `~/.cursor`, etc.) as security-sensitive; require isolated `--target-root` or equivalent before any install.
- Absorb governance contracts before runtime stacks: primary route before specialist dispatch, M/L/XL-style execution grades, promotion eligibility metadata, destructive-prompt blocks, replay-ledger-before-promotion, proof bundles, and workspace/shared-memory single-control-plane rules.
- If targeted verification exposes failing promotion gates, live degraded-result freeze failures, or host-path canonicalization mismatches (e.g. macOS `/private/var` vs `/var`), classify the repo as reference-only until fixed.

Pitfalls
- Do not dump all skill contents into AGENTS.md.
- Do not create vague routes like "use for coding".
- Do not leave routing implicit once skill count is large.
- Do not add a new skill without deciding whether it needs a router entry.
- Do not install polished external skill/runtime repos just because their README promises governance; verify installer side effects and at least one targeted gate.
