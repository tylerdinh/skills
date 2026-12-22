# Skills

My personal agent skills for Claude Code.

| Skill | What it does |
| --- | --- |
| [yoink](skills/yoink/SKILL.md) | Loops on the current product until it matches a reference exactly, apart from the changes you ask for, with a live board to watch |

## Install

Clone the repository, then link a skill into Claude Code from the repository root:

```sh
ln -s "$PWD/skills/yoink" ~/.claude/skills/yoink
```

`yoink` compares images with a Python script that runs through
[uv](https://docs.astral.sh/uv/).
