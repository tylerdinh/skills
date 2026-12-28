# Skills

My personal agent skills for Claude Code: one skill per job, one name per skill.

## Mine

| Skill | What it does |
| --- | --- |
| [yoink](skills/yoink/SKILL.md) | Loops on the current product until it matches a reference exactly, apart from the changes you ask for, with a live board to watch |

## Curated

Picked from [mattpocock/skills](https://github.com/mattpocock/skills),
[emilkowalski/skills](https://github.com/emilkowalski/skills),
[addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) and
[getsentry/skills](https://github.com/getsentry/skills).

| Stage | Skills |
| --- | --- |
| Shape the idea | `/grill-with-docs` (runs `grilling` and `domain-modeling`), `/wayfinder` for very large efforts |
| Answer open questions | `/prototype`, `/research`, `/ui-research` |
| Plan | `/to-spec`, `/to-tickets` |
| Build | `/implement` for one ticket, `/implement-spec` for a whole spec, `/tdd`, `/codebase-design` |
| Build UI | `/emil-design-eng`, `/choreograph`, `/gestures`, `/pick-ui-library` |
| Other platforms | `/animate-expo`, `/write-swift` |
| Check | `/code-review`, `/find-bugs`, `/security-and-hardening`, `/performance-optimization` |
| Check UI | `/break-ui`, `/improve-animations`, `/fix-layout-shift`, `/mobile-native` |
| Ship and run | `/pr`, `/shipping-and-launch`, `/observability-and-instrumentation`, `/deprecation-and-migration` |
| Learn | `/retro`, `/learn-taste` |
| Upkeep | `/triage`, `/diagnosing-bugs`, `/improve-codebase-architecture`, `/wizard`, `/writing-for-agents` |

Run `/setup-matt-pocock-skills` once in each new repo that uses the issue tracker skills.

`/code-review` replaces Claude Code's built-in skill of the same name. It checks
standards and spec; `/find-bugs` covers bugs and security. `/implement` and
`/implement-spec` run both.

## Install

Clone the repository, then link every skill into Claude Code from the repository root:

```sh
./link.sh
```

Edits and `git pull` take effect through the links. Run it again after adding a skill.
It never overwrites or deletes anything, so if you remove a skill here, delete its old
link yourself.

`yoink` compares images with a Python script that runs through
[uv](https://docs.astral.sh/uv/).

## Sources

My own work here, including `yoink`, is under the [MIT License](LICENSE). The curated
skills keep their original licences: `getsentry/skills` is Apache 2.0 and the others are
MIT; see [licenses](licenses).

- `mattpocock/skills` at `558baad`: every curated skill not listed below
- `emilkowalski/skills` at `3ee2f06`: `animate-expo`, `break-ui`, `choreograph`,
  `emil-design-eng`, `fix-layout-shift`, `gestures`, `improve-animations`, `learn-taste`,
  `mobile-native`, `pick-ui-library`, `ui-research`, `write-swift`
- `addyosmani/agent-skills` at `702dac3`: `deprecation-and-migration`,
  `observability-and-instrumentation`, `performance-optimization`,
  `security-and-hardening`, `shipping-and-launch`
- `getsentry/skills` at `6bc9c0e`: `find-bugs`

Changes from upstream:

- `implement` and `implement-spec` also run `find-bugs`.
- `ui-research` and the `addyosmani/agent-skills` skills no longer point to skills that
  aren't included here.
