# App

FitRecipe is a website that also works as an app (PWA). The same code runs on phones, tablets and computers.

| Screen | Navigation |
|---|---|
| Phone | Tabs at the bottom |
| Tablet | Icon rail on the side |
| Computer | Sidebar with names |

## Install

- **Android and computers:** tap **Install app** at the top of the page, or use the option in the browser menu.
- **iPhone and iPad:** tap **Share** and then **Add to Home Screen**.

Installing requires the site to be on an HTTPS address. It also works on `127.0.0.1`, for testing.

## Offline

The heart keeps a recipe on this device, no account needed. With an [account](accounts.md), it goes to the others too. Saved recipes, recipes you already opened and photos you already saw open without internet. Search and the AI need a connection.

| File | What it does |
|---|---|
| `ui/manifest.pt.webmanifest`, `ui/manifest.en.webmanifest` | App name, icons and shortcuts in each language |
| `ui/sw.js` | Keeps the screen, recipes and photos. Change the `V` version when you change those files |
| `ui/icon-*.png` | Icons, with a maskable version for Android |

## Taking it to the Play Store

There is no need to rewrite the app. Android accepts an installable site inside an app, through [Trusted Web Activity](https://developer.chrome.com/docs/android/trusted-web-activity/quick-start).

1. Publish the site with HTTPS. See [Publishing](deploy.md).
2. Generate the app with Google's Bubblewrap:

   ```bash
   npm i -g @bubblewrap/cli
   bubblewrap init --manifest=https://your-domain.com/manifest.en.webmanifest
   bubblewrap build
   ```

3. Create `src/fitrecipe/ui/.well-known/assetlinks.json` with the package name and the SHA-256 fingerprint of the app key. The site already serves that folder. Without this file the app opens with the browser address bar.

   ```json
   [{"relation": ["delegate_permission/common.handle_all_urls"],
     "target": {"namespace": "android_app", "package_name": "com.yourdomain.fitrecipe",
                "sha256_cert_fingerprints": ["AA:BB:..."]}}]
   ```

   If the Play Store signs the app for you, use the fingerprint shown in the Play Console, not the one from your local key.
4. In the Play Console, upload the package, the store images and a privacy policy. Since the app creates accounts, the store [requires a way to delete them](https://support.google.com/googleplay/android-developer/answer/13327111) inside the app and through a link: use `https://your-domain.com/en/account`.

Personal accounts created after November 13, 2023 need a [closed test with 12 people for 14 days in a row](https://support.google.com/googleplay/android-developer/answer/14151465) before publishing. The rules change: check the page before you start.

:::{note}
The project has not been packaged for Android yet. These are the remaining steps.
:::
