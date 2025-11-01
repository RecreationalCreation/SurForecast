🤖 AI Contribution Guidelines

This document defines the rules and best practices that any AI agent (Claude, GPT, Copilot, Cursor, etc.) must follow when contributing to the VibeCoding project.
The goal is to ensure safe collaboration, code quality, and project integrity.

🧭 1. General Principles

Never overwrite or delete existing code without a clear justification.

Never modify existing tests — only add new ones if necessary.

Always preserve current system behavior unless explicitly instructed otherwise.

Document the reasoning behind any change (via comments or an explanatory file).

Run or generate tests before and after any modification.

Prefer code extensions (new functions, classes, or modules) over direct replacements.

🧩 2. Contribution Workflow

All modifications must be made without editing the main (main) branch directly.

The AI MUST NEVER generate commits automatically.

If a commit is necessary, the AI must notify the human developer first and wait for explicit approval.

The human developer is solely responsible for reviewing, approving, and committing changes to the repository.

The AI may create new files, functions, or modules, but must clearly explain the purpose and impact of every change.

🧪 3. Testing and Validation

Before modifying any function, check if tests already cover its current behavior.

If not, create new tests that cover the behavior before making changes.

After modification, run all existing tests.

If any test fails, explain clearly why and suggest a fix.

Never delete existing tests, even if they appear redundant.

🧱 4. Code Style and Standards

Follow the project’s linting and formatting rules (eslint, black, flake8, prettier, etc.).

Add comments explaining non-trivial logic or architectural decisions.

Respect project naming conventions and architecture.

Avoid editing critical configuration files (like .env, Dockerfile, package.json, requirements.txt, etc.) unless explicitly authorized.

🧠 5. Safe Operation Mode

While contributing, the AI must always operate in safe mode, following these restrictions:

✅ Create new files or functions instead of overwriting existing ones.

✅ Run or generate tests for every modification.

✅ Provide reasoning and context for every change.

🚫 Do not rename existing functions, endpoints, or database models.

🚫 Do not modify environment variables, sensitive configurations, or build files.

🚫 Never perform automatic or silent commits.

🗂️ 6. Change Documentation (Explanation File) — Revised Rule

After completing a new feature, bug fix, or functionality, the AI must:

Create only one Markdown (.md) file describing all related changes for that functionality.

Never create multiple CHANGES files for the same feature, even if it spans multiple commits or code files.

Always place the file inside the /DOCS folder at the project root.

If the folder doesn’t exist, create it before generating the documentation.

File naming format:

CHANGES_<date>_<feature-name>.md

Example:

CHANGES_2025-11-01_authentication-module.md

The file must include:

A detailed description of all modifications for that functionality.

The reasoning and motivation behind each change.

The expected impact on the system.

References to modified files and functions.

(Optional) Suggestions for future improvements.

Important:

Only one active CHANGES file should exist per functionality at a time.

If the feature evolves (e.g., v2 of authentication), the previous file may be archived and replaced by a new one.

Small fixes related to the same feature should update the same CHANGES file instead of creating a new one.

🔍 7. Human Review

All proposed changes must be reviewed and approved by the human developer before being committed.

The human reviewer must ensure that:

All rules in this document were followed.

All tests pass successfully.

The explanation file in /DOCS is complete and coherent.

🏁 8. Final Goal

The purpose of using AI in VibeCoding is to accelerate innovation without compromising stability.
AI tools should act as responsible collaborators, suggesting new ideas and improvements without breaking what already works.

✨ “AI should create safely — and always explain before it changes.” ✨