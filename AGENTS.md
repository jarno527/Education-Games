When releasing changes to greek-practice-v26.html or greek-practice-v27.html, increment the corresponding practiceBuild26 or practiceBuild27 integer in each changed page. Keep the declaration format intact so existing tabs can detect the update.

Make Greek practice changes in greek-practice-v27-test.html first. Increment practiceBuild27Test for each test release. Do not change live v26, v27 or their shared assets until the user explicitly approves promotion. Port only the approved changes, retaining production storage keys, migration, URLs and build numbers with their own increments. Keep test data and private backups out of git.

After each Greek practice change, review for regressions, fix confirmed issues and rerun the relevant checks until they pass. For v26 run `python tests/v26_regression.py` using Playwright and Chromium. Keep any uploaded progress files out of tests.
