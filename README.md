# Claude Skills

A collection of Claude Code / Claude Agent SDK skills for bioinformatics and research workflows.

## Available skills

| Skill | Description |
|---|---|
| [`gene-function-curator`](gene-function-curator/) | Build a functional gene database for any plant/algal species — integrates GFF3 + PLAZA annotations + PubMed literature → Excel + BED for probe design. Species-agnostic, database-extensible. |

## Installing a skill

```bash
# Clone this repo
git clone git@github.com:BioJoe-Hzh/Claude_skill.git

# Drop the skill you want into your Claude skills directory
cp -r Claude_skill/gene-function-curator ~/.claude/skills/
```

Or for project-local skills:

```bash
mkdir -p ./.claude/skills
cp -r Claude_skill/gene-function-curator ./.claude/skills/
```

Next time you open Claude Code, the skill auto-loads and triggers on matching prompts.

## Contributing new skills

Each skill lives in its own subdirectory with at minimum a `SKILL.md` (frontmatter + body). See the [skill-creator documentation](https://docs.claude.com/en/docs/claude-code/skills) for the authoring protocol.

## License

MIT — see [LICENSE](LICENSE).
