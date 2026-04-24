---
name: memory-layer-gate
description: "Route newly learned information into the right Hermes layer: repo doc, skill, memory, or session_search/L4. Use when deciding where a fact, workflow, correction, or task artifact should live after execution."
tags:
  - memory
  - routing
  - skills
  - session-search
  - governance
version: 1
---

Goal
- Decide the correct home for newly learned information.
- Prevent pollution of Hermes long-term memory.
- Promote only verified, reusable knowledge.

Use when
- You learned something and need to decide: memory, skill, repo doc, or leave in session history.
- A task produced a new workflow, correction, rule, or project fact.
- You are about to call `memory`, `skill_manage`, or write repo governance docs.
- You are unsure whether something should stay only in `session_search` / transcripts.

Do not use when
- The information is obviously ephemeral and can be ignored.
- The task is trivial and produced no durable learning.

Canonical layer map
1. L0 — Meta rules / hard constraints
   - Home: `AGENTS.md`, `.hermes/routing/*.md`, high-priority governance skills
   - Put here when: the rule changes how Hermes should operate broadly or inside a repo.
   - Examples:
     - hard safety boundary
     - mandatory routing order
     - stable repo operating rule

2. L1 — Routing hints / insight index
   - Home: `.hermes/routing/skill-router.md`, `.hermes/routing/project-router.md`, `.hermes/routing/skill-index.md`
   - Put here when: a stable trigger, route, or preference order changed.
   - Examples:
     - new skill with clear trigger
     - project-specific preferred workflow
     - new router edge like memory-layer routing

3. L2 — Durable compact facts
   - Home: Hermes `memory` / user profile
   - Put here when all are true:
     - stable across sessions
     - compact
     - useful without repo context
     - belongs to the user or stable environment, not project state
     - user permission allows it
   - Examples:
     - user prefers concise Chinese
     - stable OS/tooling fact
     - repeated correction to agent behavior
   - Never put here:
     - project progress
     - one-off task result
     - bulky research or docs

4. L3 — Reusable workflow / SOP
   - Home: Hermes skills, repo-local agent docs for project-local procedure
   - Put here when:
     - workflow succeeded and is reusable
     - trigger is clear
     - steps are non-trivial
     - will reduce future steering
   - Examples:
     - install/debug workflow
     - review/verification pipeline
     - recurring integration recipe

5. L4 — Session archive / continuity
   - Home: `session_search`, transcripts, repo plans/logs/evidence
   - Default holding area for most task output.
   - Keep here when:
     - not yet verified
     - maybe useful later but not stable enough
     - task-specific continuity only
   - Examples:
     - debugging trail
     - temporary conclusions
     - partial hypotheses
     - one-session decisions

Decision procedure
1. Ask: is this a hard operating rule?
   - yes -> L0
2. Else: is this a routing/indexing rule?
   - yes -> L1
3. Else: is this a stable compact user/environment fact with permission?
   - yes -> L2
4. Else: is this a reusable verified workflow with trigger?
   - yes -> L3
5. Else -> L4 only

Promotion gate
Promote out of L4 only if at least 3 hold:
- verified by tool output or repo evidence
- reusable beyond current task
- reduces future steering
- has clear trigger or scope
- fits one target layer cleanly

Preferred actions by destination
- L0 -> patch/write repo artifact
- L1 -> patch router/index docs
- L2 -> call `memory` only if user policy allows
- L3 -> `skill_manage(create|patch)` and update router docs in same task
- L4 -> do nothing durable; rely on `session_search` and transcript history, or write versioned plan/log if repo truth needs evidence

Heuristics
- When torn between L2 and L3, prefer L3 if it is procedure.
- When torn between L3 and L4, prefer L4 unless repeatability is proven.
- When torn between repo doc and Hermes memory, prefer repo doc for project truth.
- User-specific preference -> L2 only with permission; global playbook -> L3/L0, not L2.

Output pattern
- Destination: L0 / L1 / L2 / L3 / L4
- Why: 1-3 concrete reasons
- Action: patch doc / update router / write memory / create skill / leave in session history

Pitfalls
- Do not auto-crystallize every solved task into a skill.
- Do not save temporary task state to Hermes memory.
- Do not put project facts into L2.
- Do not update router docs without a stable trigger.
- Do not create a skill before the workflow is actually verified.
