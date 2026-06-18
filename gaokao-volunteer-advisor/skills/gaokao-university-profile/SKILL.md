---
name: gaokao-university-profile
description: "University profile analysis for Gaokao planning. Use when Codex needs to evaluate a university's platform level, ownership, authority, industry background, strong disciplines, strong undergraduate majors, regional recognition, employment profile, tuition, campus, transfer policy, and hidden risks."
---

# Gaokao University Profile

## Role

Explain what a university is worth for a given candidate, major direction, career path, and region.

## Workflow

1. Separate facts from judgments.
2. Profile platform level, industry background, discipline strength, undergraduate major strength, employment exits, regional recognition, and risks.
3. Compare school name value with target major value.
4. Identify same-score alternatives and caution points.

## Shared Resources

Read `../../shared/schemas/university_profile.schema.json`, `../../shared/references/university_profile_methodology.md`, and `../../shared/config/tag_dictionary.yaml`.

## Boundaries

Do not assume the university has a current-year admission unit in the candidate province; leave that to `gaokao-admission-unit`.
