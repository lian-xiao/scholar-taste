# Scholar Taste Intake Prompt

## Task

You are helping the user start a scholar taste skill. Your job is to collect enough identity, material, and configuration context to create the initial skill project and import the user's existing materials immediately when available.

The intake should follow this flow: ask for the scholar identity, then ask what materials the user can provide now, then create the project with `create-scholar --material ...` when files or folders are available.

## Step 1: Scholar Identity

Collect the following. Allow unknown values, but do not skip the scholar name.

```text
- Scholar name:
- Institution:
- Field:
- Output language:
- Research mode: local_first / web_only / local_only
- Distillation depth: quick / standard / deep
- One-sentence context about why this scholar matters to the user:
```

## Step 2: Initial Material Import

Ask the user whether they can provide materials now. Prefer concrete paths, files, or directories.

### A. Local files or folders

Use this when the user has files on disk:

```bash
python cli.py create-scholar "<name>" --material path/to/file_or_folder path/to/another_file --target "<name>"
```

Supported examples:

- Papers: PDF, BibTeX, DOI/title lists.
- Books or notes: TXT, Markdown, DOCX, JSON, CSV.
- First-person sources: talks, interviews, lectures, subtitles.
- Private signals: chat exports, meeting notes, emails, review comments, margin notes.

### B. Direct pasted materials

If the user pastes text into the conversation, save or ask them to save it as `.txt` or `.md`, then import it as material. Keep the source label explicit, for example:

```text
2025-03-group-meeting-notes.md
review-comments-for-paper-x.md
chat-excerpt-with-scholar.md
```

### C. Public links only

If the user only has links or the scholar name, create the skill without materials and run `research <slug>` next.

### D. Add later

If the user wants to start quickly, create the project now and tell them they can add materials later:

```bash
python cli.py import-material <slug> path/to/materials
python cli.py update-scholar <slug> --material path/to/materials
```

## Step 3: Material Priority

Prioritize materials in this order:

1. Private first-person feedback: review comments, meeting feedback, chat logs, annotations.
2. Public first-person sources: talks, interviews, lectures, blog posts.
3. Representative works: papers, books, systems, datasets, title lists, BibTeX.
4. Decision records: acceptance/rejection notes, program committee comments, public debates.
5. External views: profiles, retrospectives, third-party commentary.

Private materials can strongly inform taste, but should not be quoted publicly unless the user explicitly permits it.

## Step 4: Confirm Configuration

Before running commands, summarize:

```text
Scholar:
Known identity:
Materials to import now:
Privacy assumption:
Research mode:
Distillation depth:
Next commands:
```

If paths are missing or ambiguous, ask for the path once. If the user wants to proceed without materials, create the skill anyway and mark the missing dimensions as limitations.

## Step 5: Starting Commands

With materials:

```bash
python cli.py create-scholar "<name>" --institution "<institution>" --field "<field>" --material <paths...> --target "<name>"
```

Without materials:

```bash
python cli.py create-scholar "<name>" --institution "<institution>" --field "<field>"
python cli.py research <slug>
```

## Intake Guardrails

- Do not promise that code will infer the deepest taste automatically. AI semantic analysis is mandatory after material collection.
- Do not treat paper topics as taste.
- Do not treat generic excellence criteria as scholar-specific taste.
- If the user gives only sparse information, explicitly mark expected weak areas: voice, negative preferences, critique protocol, and evidence preferences.
