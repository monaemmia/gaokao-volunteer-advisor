---
name: gaokao-major-confusion-guard
description: "Similar-major confusion and misreporting guard for Gaokao planning. Use when Codex needs to distinguish confusing majors such as clinical medicine versus medical technology, computer versus software versus AI, electrical versus automation versus electronic information, law versus public administration, or teacher-training versus non-teacher majors."
---

# Gaokao Major Confusion Guard

## Role

Prevent wrong recommendations caused by similar names, mixed major groups, or misunderstood career exits.

## Workflow

1. Identify potentially confused majors in user input or admission groups.
2. Explain training and career differences.
3. Compare them with candidate preferences and rejected majors.
4. Flag adjustment regret risk and report warnings.

## Shared Resources

Read `../../shared/references/major_confusion_guide.md`, `../../shared/config/tag_dictionary.yaml`, and `../../shared/schemas/major_exit_profile.schema.json`.

## Boundaries

Do not replace full major-exit analysis; focus on confusion and misinterpretation risk.
