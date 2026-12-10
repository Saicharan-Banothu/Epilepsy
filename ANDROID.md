# Cognitive Adventure for Android (APK)

The APK is the full game as an installable Android app. It runs **completely offline**: the game, the
Python/pygame engine and every picture, sound and question are packed inside the app, so phones
need no internet to play.

| | |
|---|---|
| File | `dist/CognitiveAdventure-<version>.apk` (about 16 MB) |
| Android | 7.0 or newer (tested on an Android 15 virtual phone) |
| Screen | Landscape, fills the whole screen on any phone shape (16:9 to 21:9): the game world and backgrounds use the full width, menus stay centred. The screen stays on while the app is open. |
| Speed | Draws at a steady 60 frames a second, or a steady 30 on phones that cannot keep up; the game runs at the same speed either way |
| Voice | Questions are read aloud with the phone's own text-to-speech voice (English, India/UK/US) |
| Controls | Four arrow buttons: LEFT / RIGHT under the left thumb, UP (jump, climb, swim up) and DOWN (crawl, climb down, drop through planks, dive) under the right thumb. Settings > Controls has the size and a left-handed layout. |
| Back button | Works like Esc: it closes a window, pauses a stage, or goes back a screen. On the first screen it closes the app. |
| Sound | Played by the phone's own audio engine, so music stays clean even when a busy phone drops frames. Pauses when you leave the app and resumes when you come back. |
| Reports | *Parents → Reports* saves the parent and therapist reports as **PDF** files (and the research CSV) into **Downloads/CognitiveAdventure**, then opens the PDF in the phone's viewer |
| Saving | Progress saves automatically every few seconds, and when the app closes |
| Cloud backup | Optional: a parent signs in with Google and each child's progress is kept in a hidden folder of that parent's own Google Drive, so it continues on any device. Needs the one-time setup in [SETUP_CLOUD.md](SETUP_CLOUD.md). |
| Privacy | Nothing leaves the phone unless a parent signs in and agrees. Android's automatic backup is switched off for this app. |

## Installing on a phone

Use any one of these three ways:

1. **Over Wi-Fi from this PC.** Run `serve_web.py`. On the phone (same Wi-Fi), open
   `http://<PC address>:8000/CognitiveAdventure-Android.apk` in Chrome, then tap **Download** and **Open**.
2. **USB cable.** Copy the APK into the phone's *Download* folder, then open it with the *Files* app.
3. **Share it.** Send the APK through WhatsApp, Google Drive or email, then open it on the phone.

The first time, Android asks to allow installing apps from that source (Chrome, Files or WhatsApp):
**Settings → Allow from this source**. Play Protect may warn that it doesn't know the app. Choose
**More details → Install anyway**. This happens for every app that isn't from the Play Store.

When the game opens for the first time, Android may show **"Viewing full screen"**. Tap **Got it** once;
it won't appear again. The game takes a few seconds to load every time it opens, because it starts
its built-in engine. After that, it plays without loading pauses.

## Before a session with children

- Change the parent PIN (default `1234`): *Parents → Account → Change PIN*.
- Set the volume. Turn on **Do Not Disturb** so notifications don't interrupt.
- Plug in the charger for long sessions; the screen stays on while the app is open.
- Each child gets their own explorer: *Parents → Account → Add an explorer*. "Who's playing?" then
  appears at start-up.

## Updating the app later

Install the new APK over the old one. The children's progress is kept, **as long as the new APK is
signed with the same key**. The key is in `android/keystore/`, which OneDrive backs up, and is never
committed to git. **Keep that folder safe and private.** If the key is lost, a new version can only be
installed after uninstalling the old one, and uninstalling deletes the progress stored on that phone.

## Building the APK yourself

```bat
.venv\Scripts\python.exe tools\build_apk.py           REM release APK -> dist\
.venv\Scripts\python.exe tools\build_apk.py --debug   REM debug APK (WebView can be inspected from Chrome)
```

You need the Android SDK (build-tools and an `android-34` platform) and a JDK. Both are already on
this PC. The script needs no Gradle. It does the following:

1. Downloads the pygbag runtime once (about 21 MB, cached in `%LOCALAPPDATA%\CognitiveAdventure-build`).
2. Builds the game with pygbag, pointed at the in-app address, then restores the normal web build.
3. Packs everything with `aapt2`, `javac` and `d8`, then aligns and signs the APK.

The Android code is in `android/`:

| File | Purpose |
|---|---|
| `AndroidManifest.xml` | App settings |
| `src/.../MainActivity.java` | The full-screen WebView that serves the packed game from `https://appassets.androidplatform.net/`, plus the voice, files, back-button, pause and cloud bridges |
| `src/.../GoogleAccount.java` | Google sign-in in the phone's browser (OAuth 2.0 + PKCE, Google's flow for installed apps), encrypted token storage, token refresh and sign-out |
| `res/` | Icons and theme |

## Not in this version yet

- **Google sign-in needs your Google client.** The sign-in and Drive backup are built into the app,
  but Google requires the developer to register the app once (about 10 minutes, free). Follow
  [SETUP_CLOUD.md](SETUP_CLOUD.md), save `google_oauth_client.json` in the project folder, and rebuild.
  Until then *Parents → Account* says that cloud backup is not set up, and everything else works.
- **Google Play.** Publishing needs an app bundle (`.aab`), a Play Console account, a privacy policy
  and the Families policy review for children's apps. Uploading this APK directly isn't enough.
