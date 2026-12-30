When releasing changes to greek-practice-v26.html or greek-practice-v27.html, increment the corresponding practiceBuild26 or practiceBuild27 integer in each changed page. Keep the declaration format intact so existing tabs can detect the update.

Use greek-practice-v26.html as the primary version for Greek practice changes. Keep greek-practice-v27.html available. During future maintenance, compare the versions periodically and bring v27 up to date when a significant gap develops in study features, correctness or reliability. Routine v26 edits do not require a v27 release. Preserve each version's URL, independent storage keys, saved progress, trophies and migration behaviour. Keep private backups out of git.

After each Greek practice change, review for regressions, fix confirmed issues and rerun the relevant checks until they pass. For v26 run `python tests/v26_regression.py` using Playwright and Chromium. Keep any uploaded progress files out of tests.
