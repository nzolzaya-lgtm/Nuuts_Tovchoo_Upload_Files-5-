# Нууц Товчооны Аялал

A bilingual Streamlit reading companion for *The Secret History of the Mongols*.

**Purpose:** help students follow the story, understand changing relationships, find source sections, and check what they have learned. Learning edition **3.0** keeps the existing stories and pictures while adding a guided learning path.

## Run and deploy

Use Python 3.12. From this folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The entry point is the root `app.py`. It embeds all content and images, so it also runs without the source or data folders. The included `.streamlit/config.toml` sets the navy-and-white light theme. No API key or login is required.

For Streamlit Cloud, replace `app.py` and `requirements.txt` in the repository and branch already connected to the app. Include `.streamlit/config.toml`, select Python 3.12, and use `app.py` as the main file. See `READ_ME_FIRST.txt` for beginner instructions.

## Learning features

| Area | What a reader can do |
| --- | --- |
| Guided journey | Move through Read, People, Places, Quiz, and Review. Steps help navigation; completion is marked explicitly. |
| Chapter reading | Read four story panels, key ideas, three new context paragraphs, takeaways, and a discussion question. |
| Profiles and gallery | View all 26 pictures, profile stories, selected chapters, and source-linked connections. |
| Relationships | Filter by chapter or person, change the relationship view, and click a node to open its profile. |
| People by chapter | Filter a heatmap of selected profile–chapter links, open a profile, and export links as CSV. |
| Timeline and places | Follow story panels by numbered section and explore modern reference places. |
| Glossary | Search words and filter by chapter. |
| Quiz | Answer six questions, mix question and option order, read explanations, retake, and practise mistakes. |
| Reading controls | Adjust story text size, spacing, width, or hide the sidebar with focus mode and a visible exit. |
| My learning | See reading marks, full and partial quizzes, successful mistake practice, and JSON backup/restore. |

## Data and meaning

The collection contains 12 chapter guides, 48 bilingual story panels, 26 profiles, 31 selected relationship records, 8 modern reference places, 22 glossary terms, 72 chapter questions, and 12 prediction activities. Each of the 282 section numbers links to its chapter guide; this is not a transcription of every section.

The linked Damdinsüren edition provides chapter boundaries and the primary reading reference. Existing scholarly, collection, and place references remain in **Sources & notes**. Story summaries, context paragraphs, and questions are original educational writing. New context explains linked scenes; it is not a separate historical source. Legend, narrative, and interpretation remain distinguished.

The heatmap is a binary table: **1 means a profile is linked to a chapter in this collection; 0 means no such link is recorded here.** A zero does not prove absence from the original text. The graph shows selected relationships, not every relationship or an objective ranking of importance. Timeline spacing follows section numbers rather than elapsed years. Map coordinates are approximate modern references, not exact historical borders, routes, or graves.

All original stories, people, relationships, places, glossary entries, sources, image metadata, image bytes, and 36 original questions are preserved. The added 36 questions refer to existing scenes and sections. `data/original_fingerprints.json` stores edition-2.2 baseline hashes for the preservation check.

## Pictures

Every profile has an embedded picture: **7 historical depictions, 5 modern statue photographs, and 14 labelled AI illustrations**. A later depiction or statue is not proof of exact appearance; AI illustrations are not authentic portraits. Keep `IMAGE_CREDITS.md` and `PROFILE_PICTURES.csv` with the project.

## Progress and privacy

Progress starts in the Streamlit session. **Remember my progress in this browser** is optional and off until enabled. It stores reading marks, submitted quiz answers, and successful mistake-practice IDs in that browser's local storage. There is no account, server progress database, or cross-device sync. Turning it off removes the saved browser copy while keeping the current session.

Local saving can be unavailable in restricted browsers and lost after storage is cleared or the app origin changes. Export JSON for backup or another device. Unsubmitted quiz selections and display settings are session preferences, not part of the exported learning record.

Version-1 and version-2 progress exports are validated. Older three-question attempts remain partial in the new six-question quiz. Imported scores are recomputed; invalid IDs and indices are rejected. Practice corrections never inflate the full-quiz score.

## Edit and verify

```bash
python scripts/build.py
python -m unittest discover -s tests -v
```

- `data/learning_data.json`: learning records.
- `data/image_bytes.json`: embedded visuals.
- `src/model.py`: pure data, progress, and graph helpers.
- `src/app_template.py`: native Streamlit pages.
- `src/learning_ui.py`: guided, heatmap, quiz, and save helpers.
- `src/browser_save.html`: small browser-save component with no external scripts.
- `scripts/build.py`: generates standalone `app.py` and removes module documentation strings from runtime rendering.
- `scripts/expand_content.py`: records the original content expansion with stable question IDs.
- `tests/`: data and Streamlit regression checks.

See `VERIFICATION.txt` for the 26-test result and observed browser checks. Bundled pictures do not require external image requests. Source links and the geographical base map need internet access. The package has been checked locally; uploading it does not itself update your GitHub repository or live app.
