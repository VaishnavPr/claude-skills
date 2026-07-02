# Contributing to Skill Showcase

Thank you for contributing a demo! Your examples help others understand and adopt skills effectively.

## Creating a New Demo

### Step 1: Copy the Template

From the repository root:

```bash
cp -r demos/_template demos/your-skill-name
```

### Step 2: Record Your Conversation

Create a real conversation demonstrating the skill. Tips:

- **Start with Skill Reference**: Always begin with "Look at the **[skill-name]** skill in `skills/[category]/[skill-name]/` and apply its guidance."
- **Show Key Behaviors**: Highlight what makes this skill unique
- **Include Follow-ups**: Multi-turn conversations show skill consistency
- **Keep It Focused**: 2-4 exchanges is usually enough

### Step 3: Fill in chat.md

```markdown
# Demo: [Skill Name]

## Scenario
Brief description of what we're building/solving.

## Conversation

### Prompt 1
> Look at the **[skill-name]** skill in `skills/[category]/[skill-name]/` and apply its guidance.
>
> User's initial request describing what they want to accomplish...

**Screenshot**: `screenshots/01-initial-prompt.png`

### Response 1
Claude's response demonstrating the skill in action...

**Screenshot**: `screenshots/02-response.png`

### Prompt 2 (if needed)
> Follow-up...

### Response 2
...
```

### Step 4: Write result.md

```markdown
# Results: [Skill Name]

## What Was Produced
- List of artifacts created
- Code files, configs, etc.

## Skill Behaviors Demonstrated
- Specific patterns the skill enabled
- How it differed from baseline Claude

## Key Takeaways
- What users should learn from this demo
```

### Step 5: Add Screenshots (Optional but Recommended)

Screenshots help visual learners and provide quick scanning.

- Name sequentially: `01-initial-prompt.png`, `02-response.png`, etc.
- Capture the relevant portion of Claude Code terminal
- Highlight key sections if helpful
- Keep file sizes reasonable (compress if > 500KB)

### Step 6: Include Output Artifacts (Optional)

If the skill generated code or configs, include them in `output/`:

```
output/
├── deployment.yaml
├── main.py
└── test_main.py
```

## Quality Checklist

Before submitting:

- [ ] chat.md has a clear scenario description
- [ ] Conversation demonstrates key skill behaviors
- [ ] result.md summarizes what was produced
- [ ] Screenshots match the referenced names (if included)
- [ ] Output files are real (not fabricated examples)
- [ ] No sensitive data (API keys, internal URLs, etc.)

## Demo Categories

Organize demos by their skill's tier:

| Tier | Skills |
|------|--------|
| Tier 1 | Workflow methodology, API & security design |
| Tier 2 | Akamai-specific (EAA, KMI) |
| Tier 3 | Platform, infrastructure, development |

## Updating Existing Demos

Improvements welcome! You can:

- Add missing screenshots
- Improve conversation clarity
- Add output artifacts
- Fix typos or formatting

## Need Help?

- Use `demos/_template/` as a starting point
- Look at completed demos for examples
- Ask in the skills channel for guidance
