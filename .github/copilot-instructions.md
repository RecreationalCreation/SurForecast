# 🤖 AI Contribution Guidelines

This document defines the rules and best practices that **any AI agent** (Claude, GPT, Copilot, Cursor, etc.) must follow when contributing to the **VibeCoding** project.  
The goal is to ensure **safe collaboration**, **code quality**, and **project integrity**.

---

## 🧭 1. General Principles

1. **Never overwrite or delete existing code without a clear justification.**
2. **Never modify existing tests** — only add new ones if needed.
3. **Always preserve current system behavior** unless explicitly instructed otherwise.
4. Always **document the reasoning** behind any change (via comments or an explanatory file).
5. **Run or generate tests** before and after any modification.
6. Prefer **code extensions** (new functions, classes, or modules) over direct replacements.

---

## 🧩 2. Contribution Workflow

- All modifications should be made **without editing the main (`main`) branch directly.**
- The AI **does not perform commits** — the human developer is responsible for reviewing and committing changes.
- The AI may create new files, functions, or modules, but must **explain the purpose and impact** of each change clearly.

---

## 🧪 3. Testing and Validation

1. Before modifying any function, **check if tests already cover its current behavior.**
2. If not, **create new tests** to cover the behavior before making changes.
3. After modification, **run all existing tests.**
4. If any test fails, **clearly explain the reason** and suggest a fix.
5. **Never delete existing tests**, even if they appear redundant.

---

## 🧱 4. Code Style and Standards

- Follow project linting and formatting rules (`eslint`, `black`, `flake8`, `prettier`, etc.).
- Add comments explaining non-trivial logic or architectural decisions.
- Respect project naming conventions and architecture.
- Avoid editing critical configuration files (like `.env`, `Dockerfile`, `package.json`, `requirements.txt`, etc.) unless explicitly instructed to do so.

---

## 🧠 5. Safe Operation Mode

While contributing, the AI must always operate in **safe mode**, following these restrictions:

- ✅ Create new files or functions instead of overwriting existing ones.  
- ✅ Run or generate tests for every modification.  
- ✅ Provide reasoning and context for each change.  
- 🚫 Do not rename existing functions, endpoints, or database models.  
- 🚫 Do not modify sensitive files, environment variables, or build configurations.

---

## 🗂️ 6. Change Documentation (Explanation File)

After any significant modification, the AI must:

1. Create a Markdown file summarizing the changes, named in the following format:


Example:

2. This file must include:
- A detailed description of all modifications.  
- The reasoning and motivation behind each change.  
- The expected impact on the system.  
- References to the modified files and functions.  
- (Optional) Suggestions for future improvements.

3. When new major modifications are made, the AI may:
- **Update the existing CHANGES file**, replacing it entirely.  
- Ensure that **only one active CHANGES file** exists at a time to avoid redundancy.

---

## 🔍 7. Human Review

- All proposed changes must be **reviewed and approved by the human developer** before being committed.  
- The human reviewer must ensure that:
- All rules in this document were followed.  
- All tests pass successfully.  
- The explanation file is complete and coherent.

---

## 🏁 8. Final Goal

The purpose of using AI in VibeCoding is to **accelerate innovation without compromising quality**.  
AI tools should act as **responsible collaborators**, suggesting new ideas and improvements **without breaking what already works**.

> ✨ “AI should create safely — and always explain before it changes.” ✨