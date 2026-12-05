NUUTS TOVCHOO — LEARNING EDITION 3.0
GUIDED CHAPTERS · 72 QUIZ QUESTIONS · ALL 26 PROFILE PICTURES

UPLOAD TO YOUR EXISTING GITHUB REPOSITORY
1. Download and unzip this package. Upload the files inside it, not the ZIP itself.
2. Replace app.py at the top level of the repository and branch used by your Streamlit app.
3. Keep the included requirements.txt beside app.py. Use Python 3.12 in Streamlit Cloud.
4. Add or replace .streamlit/config.toml for the navy-and-white theme. On a Mac, Command+Shift+Period shows hidden folders. On GitHub, Add file > Create new file also lets you enter this exact path.
5. Commit the changes and let Streamlit redeploy. The entry point is app.py.
6. Check the footer for Learning edition 3.0. The homepage should show 72 quiz questions.

The app.py file contains every picture, all learning content, and the browser-save control. No separate image folder is needed. The src, data, scripts, and tests folders are included for editing and checking the project; they are not required to run the standalone app.py.

WHAT IS NEW
- Guided chapter journey: Read > People > Places > Quiz > Review. Open a profile or map and return to the same chapter step.
- Each chapter has extra context: what came before, choices and consequences, and what changes next.
- Click a person on the relationship graph to open their profile.
- A searchable people-by-chapter heatmap with a downloadable CSV table. Values represent selected links in this app, not full-text mention counts.
- Six questions per chapter, 72 in total. Mix question and answer order, see explanations and source sections, and practise mistakes separately.
- Reading controls for story text size, line spacing, reading width, and a focus view with an exit button.
- Optional same-browser progress saving, alongside JSON export and import.

SAVING YOUR PROGRESS
Turn on Remember my progress in this browser on your own device. Reading marks, submitted quizzes, and correct mistake-practice answers can then return after a reload. Turn it off to remove the saved browser copy; your current session remains available.

Browser saving is not an account or cloud backup. It can be lost when browser data is cleared, storage is blocked, or the app URL changes. It does not move automatically to another browser or device. Use My learning > Export my progress for a backup, then import that JSON file when needed.

Older three-question progress files are accepted. Their answers are kept as partial progress in the new six-question quiz. Complete the remaining questions to finish the chapter's quiz. Scores are recalculated from answers. Mistake practice does not change your full-quiz score.

ORIGINAL STORIES AND PICTURES PRESERVED
12 chapter guides, 48 bilingual story panels, 26 profiles and pictures, 31 selected relationship records, 8 modern reference places, 22 glossary terms, 12 prediction activities, and source notes remain available. All 36 original quiz questions are retained; 36 new questions were added.

Pictures include 7 historical depictions, 5 photographs of modern statues, and 14 clearly labelled AI illustrations. These are not all authentic likenesses. IMAGE_CREDITS.md and PROFILE_PICTURES.csv retain the credits and picture types.

The app is a bilingual learning companion, not a verbatim edition of all 282 sections. New context paragraphs are original educational interpretations of linked scenes. Modern map points are approximate references, not reconstructed borders, routes, or confirmed graves.

This package is ready for you to upload. It does not itself update your GitHub repository or live Streamlit app.
