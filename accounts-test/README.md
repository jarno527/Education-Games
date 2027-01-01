# Greek practice accounts test

Only greek-practice-v26-test.html loads this experiment. Run `python accounts-test/build.py` from the repository root to regenerate it, then `python tests/accounts_test.py` and `python tests/v26_regression.py`.

## Owner setup

1. Create a new dedicated project in the [Firebase console](https://console.firebase.google.com/). Stay on Spark, disable Analytics and never attach a billing account or enable Blaze. Skip any step requesting payment. Free quotas can interrupt service.
2. Register a Web app (the </> icon) without Firebase Hosting. Keep the public firebaseConfig object for the next step. Do not share passwords, private keys, service accounts or OAuth client secrets.
3. Under Authentication, enable Google as the only sign-in provider, choose a support email and add jarno527.github.io under Settings → Authorized domains.
4. Create the default Cloud Firestore database in Standard edition, production mode. Select a location suitable for your users. Under Rules, replace the initial rules with [firestore.rules](firestore.rules) and publish. Only use a fresh project. These rules are for private backups only.
5. Before enabling the client, use Rules Playground to confirm anonymous and other-user reads fail. A Google-authenticated owner should be able to read practiceTest/OWNER_UID/copies/SAMPLE_ID. No public ranking data should exist.
6. Replace null in config.js with the public Web config object. Keep export default. Review the git diff for secrets before publishing. No paid email, Functions, Cloud Storage or custom domain is required.
7. Test with disposable practice data. Save a copy, then sign in on a second browser and restore. Verify a different Google account sees no backups. Use the Firestore console to delete obsolete test copies and monitor free quota.

Google sign-in lasts for the loaded page. Local test records are shared by anyone using the same browser profile. Save and restore are manual. Each save creates a separate copy up to 900 KB. Older copies remain private. Restoring an unfinished backup resets its current streak under the game's normal import rules. Settings and unfinished questions are excluded. Use synthetic data during testing. GitHub Pages is public and all pages under this origin share a browser security boundary. Separate keys prevent accidental overlap, not access by other scripts on the origin.

Global rankings and team goals are local examples. Do not publish scores from browser saves. Real competition needs independently verified scoring, public profile consent and separate access rules. No invitations, public results or automatic uploads are enabled.
