# Google sign-in and cloud backup setup

Parents sign in with their own Google (Gmail) account. Each child's progress is then saved in a
**hidden app folder inside that parent's own Google Drive**. If the parent signs in with the same
account on another phone, tablet or computer, the child carries on exactly where they stopped.

- The data stays in the parent's Drive, not on a server we run. There is no Firebase, no database
  and no monthly bill.
- The game can see only its own hidden folder. It cannot see the parent's photos, documents or any
  other file in their Drive.
- The game works fully offline. The backup is optional and starts only after a parent agrees.

Google requires every app that signs people in to be registered once by its developer. That is the
only step this guide asks you to do (about 10 minutes, free). Until you do it, the game works
normally and *Parents > Account* says that cloud backup is not set up.

## 1. Register the app with Google (one time)

Use your own Gmail account, the one you want to appear as the app's developer.

1. Open <https://console.cloud.google.com/> and sign in.
2. Create a project: click the project list at the top, choose **New project**, name it
   `Cognitive Adventure`, then **Create**. Make sure it is selected.
3. Turn on Google Drive: open **APIs & Services > Library**, search for **Google Drive API**,
   open it and click **Enable**.
4. Set up the sign-in screen: open **Google Auth Platform** (in older consoles: **APIs & Services >
   OAuth consent screen**) and click **Get started**.
   - App name: `Cognitive Adventure`. User support email: your email.
   - Audience: **External**.
   - Contact information: your email. Agree to the policy and click **Create**.
5. Add the permission the game needs: open **Data access > Add or remove scopes**, tick
   `.../auth/drive.appdata` ("See, create, and delete its own configuration data in your Google
   Drive"), and also `openid`, `.../auth/userinfo.email` and `.../auth/userinfo.profile`.
   Click **Update**, then **Save**.
   Google classifies `drive.appdata` as a recommended, non-sensitive permission, so no Google review
   is needed.
6. Decide who can sign in: open **Audience**.
   - **Start in Testing (works immediately).** Scroll to **Test users > Add users** and add your own
     Gmail and each parent's Gmail (up to 100). Only these accounts can sign in. In Testing, Google
     ends sign-ins after 7 days, so parents sign in again once a week. Progress on the phone is
     never affected.
   - **Publish later (any Gmail, no weekly sign-in).** Google greys out **Publish app** until the
     Branding page has a homepage link and a privacy policy link. Both pages are ready in the
     `website/` folder. Put them online for free with GitHub Pages:
     1. On <https://github.com/new> create a repository named `cognitive-adventure`, set it to
        **Public**, and click **Create repository**.
     2. Click **uploading an existing file**, drag in `website/index.html` and
        `website/privacy.html`, and click **Commit changes**.
     3. Open **Settings > Pages**. Under **Branch** choose `main` and `/ (root)`, then **Save**. After
        a minute or two the site is at `https://<your-github-name>.github.io/cognitive-adventure/`
        (the GitHub name in lower case).
     4. In Google Auth Platform open **Branding**. Set **Application home page** to that address,
        **Application privacy policy link** to the same address followed by `privacy.html`, and add
        `<your-github-name>.github.io` under **Authorised domains**. Click **Save**.
     5. Back in **Audience**, click **Publish app** and confirm.

     Do not upload an app logo. A logo makes Google review the app first, which takes weeks.
     Without a logo, publishing with these permissions needs no review.
7. Create the client the app uses: open **Clients > Create client**.
   - Application type: **Desktop app** (yes, also for the Android app: it signs in through the
     phone's browser exactly like a desktop app does).
   - Name: `Cognitive Adventure app`. Click **Create**.
   - Click **Download JSON** and save the file as **`google_oauth_client.json`** in the project
     folder (next to `README.md`). Google shows the secret only at this moment, so download it now.
8. Rebuild the Android app:

       .venv\Scripts\python.exe tools\build_apk.py

   The build reads `google_oauth_client.json`, builds Google sign-in into the APK and also fills
   in `cognitive_adventure/cloud_config.json`, so the desktop game can sign in too. Install the new
   APK over the old one; children's progress on the phone is kept.

`google_oauth_client.json` and `cloud_config.json` are listed in `.gitignore`. Google says the secret
of an installed app is not a real secret, but keep these files out of public repositories anyway.

## 2. What a parent sees

1. *Parents* (PIN) > *Account* > **Sign in with Google**.
2. The phone's browser opens Google's own sign-in page. The game never sees the password.
3. The parent picks their account and allows "See, create, and delete its own configuration data in
   your Google Drive".
4. The page says **Signed in** and returns to the game. On some phones the parent taps **Back to the
   game**.
5. The game explains what is saved and asks the parent to tick "I am the parent or legal guardian…"
   and tap **Agree & back up**.

On another device: the welcome screen's **I already play here** button (or *Parents > Account*)
signs in with the same account and shows the children saved in it.

## 3. Web version (optional)

The browser version uses a second client of type **Web application**:

1. **Clients > Create client > Web application**.
2. Under **Authorized JavaScript origins** add the address the game is served from, for example
   `https://your-site.example` or `http://localhost:8000`. Google does not accept local-network
   addresses such as `http://192.168.0.4:8000`, so the Wi-Fi link cannot use Google sign-in.
3. Copy the client ID into `cognitive_adventure/cloud_config.json` as `"web_client_id"`, then rebuild
   the web version (`build_web.bat`).

## 4. Troubleshooting

| What happens | Why, and what to do |
|---|---|
| *Account* says "Google sign-in is not set up in this version of the app" | The APK was built without `google_oauth_client.json`. Add the file (step 1.7) and rebuild. |
| Google shows "Error 403: access_denied" | The app is in Testing and this Gmail is not a test user. Add it (step 1.6) or publish the app. |
| Google shows "Error 401: invalid_client" or "deleted_client" | The client in `google_oauth_client.json` was deleted or mistyped. Download it again and rebuild. |
| The parent unticked the Drive permission | The game says "Please allow Cognitive Adventure to keep its save file in your Google Drive". Sign in again and leave the box ticked. |
| After signing in, the browser stays open | Tap **Back to the game** on the page, or switch back to the game. Sign-in has already finished. |
| "No internet right now" | Progress is safe on the phone. The backup catches up automatically when the phone is online. |

## 5. Who can open what (authorisation)

| Who | Can do |
|---|---|
| Child | Play, wardrobe, missions, their own profile, choose their explorer on "Who's playing?" |
| Grown-up with the PIN | Parents dashboard, research exports, add or remove explorers, account and cloud backup, delete cloud data |
| Signed-in parent (Google) | Read and write only this game's hidden folder in their own Drive |

On the phone the long-term Google sign-in is stored encrypted with a key held by the Android
Keystore. App backup is switched off (`allowBackup=false`). *Sign out* also tells Google to cancel the
app's access.

## 6. Privacy notes (DPDP Act 2023, India / COPPA / GDPR-K)

- **Consent before upload.** Nothing leaves the device until a parent or guardian, signed in with their
  own Google account, ticks "I am the parent or legal guardian … and I agree". The consent record
  (version, time, account) is stored on the device and in the family record in Drive.
- **Data minimisation and location.** The data goes only to the parent's own Google Drive. The
  developer has no copy and no server.
- **Purpose limitation.** The data is used only to back up and restore the child's own game. The
  adaptive engine runs on the device, and there are no ads, no analytics SDKs and no sharing.
- **Erasure.** *Account > Delete cloud data* removes every cloud copy and the consent, then signs out.
  Other devices notice the deletion and stop syncing. Parents can also remove the app's access at
  <https://myaccount.google.com/connections>, which deletes nothing on the phone.

## 7. How sync decides (for testers)

Drive layout (hidden app folder): `ca_user.json` holds the family record (consent, deletions), and
`ca_child_<id>.json` holds one child. Each child file carries `rev`, `updated` and `device` as file
properties, and a small summary as its description.

- Each device remembers the last revision it saw and a fingerprint of the progress it last uploaded.
- **New progress on this device, and the cloud is unchanged:** upload. If another device uploaded
  first, the upload is refused and sync looks again.
- **The cloud is newer, and this device has no new progress:** download.
- **Both have new progress:** a grown-up chooses which to keep. The other version stays on the device
  as `save_<id>.json.backup` or `.cloud_backup`.
- Sync runs only on menu screens, never during a stage, and retries with back-off when offline.

## 8. Testing without Google

`tools/mock_google.py` stands in for Google sign-in and Drive on this computer.

- Desktop: `set CA_TEST_BACKEND=gdrive` then `.venv\Scripts\python.exe tools\account_test.py`
  (sign-in, consent, backup, reinstall + restore, two devices, conflicts, offline, delete).
- Android emulator: run `.venv\Scripts\python.exe tools\mock_google.py 8765`, then build a test APK
  with `tools\build_apk.py --debug --google-test http://10.0.2.2:8765`. Never give that APK to anyone.
- `"backend": "mock"` in `cloud_config.json` gives a pretend cloud on one computer for trying the
  screens.

The game still contains an optional Firebase backend (`"backend": "firebase"`, files
`ca/cloud/rest.py` and `ca/cloud/web.py`). It is not needed for Google Drive backup.
