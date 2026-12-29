# Build your own Android app

Make your own copy of the phone app: with your name, icon and package ID, built by GitHub. No PC is needed: a phone's browser is enough.

## 1. Put the code in your own repository

[Fork the repository](https://github.com/codeWithNitish01/OpenUltron/fork), or push a copy of it to a new one. Then open **Actions** there and press the green button that allows workflows.

!!! warning "In a fork, switch the desktop release workflows off"
    `autotag.yml` tags every push to `main` and starts the PyPI and desktop builds. You don't need them for the phone app, and they fail without the original project's secrets. In **Actions**, open **Auto-tag on main push**, then **⋯ > Disable workflow**.

## 2. Add a signing secret (once)

Android installs an update only when it is signed with the same key as the app on the phone.

1. Let a password manager make a random password of 40 characters or more, and **keep it there**. If you lose it, you have to uninstall the app before you can install the next version.
2. In your repository: **Settings > Secrets and variables > Actions > New repository secret**. The name is `ULTRON_SIGNING_PASSPHRASE`, the value is that password.

The workflow makes the key from it, the same one each time (`scripts/android_signing_key.py`). It isn't stored or printed.

Without the secret the build still works, but every build gets a key of its own: uninstall the old app before you install the next one. That deletes its keys, chats and tasks.

??? note "I already have a keystore"
    Set these secrets instead: `ULTRON_KEYSTORE_BASE64` (the file, from `base64 -w0 my.jks`), `ULTRON_KEYSTORE_PASSWORD`, `ULTRON_KEY_ALIAS`, and `ULTRON_KEY_PASSWORD` if the key has a password of its own.

## 3. Build and install

1. **Actions > Android APK > Run workflow**. Fill in what you want to change and press **Run workflow**.
2. When it has a green tick, open the run. The file is at the bottom under **Artifacts**. It is a `.zip` with the `.apk` in it: open it in your phone's Files app.
3. Tap the `.apk`, and allow the app you opened it from to install apps.

| Field | What it does |
|---|---|
| Version | Has to go up for the app to offer the update by itself |
| Name under the icon | Also the name in Android's settings |
| Package id | What Android knows the app by. A different one installs next to the original Ultron, with its own settings |
| Also publish it under Releases | Then the app finds the new version itself, in **Settings > About and help**. Only in a public repository. Needs the secret from step 2 |

## What else you can change

| What | Where |
|---|---|
| Icon | Upload a square PNG, 1024 × 1024, as `android/src-tauri/icons/my-icon.png`. The build makes every size from it |
| Colours | `ACCENTS` in `frontend/src/pages/UltronPage.tsx` for the core and the accents, `--warm` in `frontend/src/components/PhoneHud.tsx` for the gold |
| How it talks | `systemPrompt` in `frontend/src/pages/UltronPage.tsx` for the phone, `src/ultron/server/ultron_brain.py` for the PC |
| Which app gets a new name and version by default | `android/src-tauri/gen/android/app/build.gradle.kts` and `android/src-tauri/tauri.conf.json` |

Leave these as they are:

- The Kotlin package `com.ultron.phone` (`namespace` in `build.gradle.kts` and the folder of the same name). The parts of the app find each other by it. The package ID above is separate.
- The wake word and the name it calls itself are still "Ultron" after a new name under the icon. They are in the prompts, the speech patterns and the voice data.

## The licence

Ultron is under the Apache License 2.0. You may change it, rename it and give it to others, if you:

- keep [`LICENSE`](https://github.com/codeWithNitish01/OpenUltron/blob/main/LICENSE), [`NOTICE`](https://github.com/codeWithNitish01/OpenUltron/blob/main/NOTICE) and `android/CREDITS.md` with it,
- say that you changed it,
- don't use the original project's name or logo as if your version came from it.

"Ultron" is also the name of a Marvel character, and the licence gives you no right to that name. Choose a name of your own before you put a version in a store or advertise it.
