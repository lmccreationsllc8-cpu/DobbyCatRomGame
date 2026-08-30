# Booth Blaster — Google Play (free v1)

Package id: `org.dobbycat.boothblaster`  
Version: see `version` in [`buildozer.spec`](../buildozer.spec)  
Artifact: **signed AAB** (`android.release_artifact = aab`)  
Tips / Play Billing: **not in v1**. Add later.

Privacy policy URL (after this repo is pushed and Pages deploys):

`https://lmccreationsllc8-cpu.github.io/DobbyCatRomGame/privacy.html`

Source: [`privacy.html`](privacy.html)

## Store listing files (upload in Console)

| Asset | Path | Spec |
|-------|------|------|
| High-res icon | [`assets/store/icon-512.png`](../assets/store/icon-512.png) | 512×512, 32-bit PNG with alpha |
| Feature graphic | [`assets/store/feature-graphic.png`](../assets/store/feature-graphic.png) | 1024×500 |
| Screenshot 1 | [`assets/store/screenshot-01-title.png`](../assets/store/screenshot-01-title.png) | 1080×1920 portrait |
| Screenshot 2 | [`assets/store/screenshot-02-play.png`](../assets/store/screenshot-02-play.png) | 1080×1920 portrait |

Regenerate after art changes:

```bash
.venv/bin/python tools/build_store_assets.py
```

## Listing copy (paste)

**Short description (max 80):**

```
Portrait arcade shooter. Dobby vs the comic-con crowd. Offline. Free. No ads.
```

**Full description:**

```
Booth Blaster is a portrait arcade shooter from Laser Monkey Collectables.

Play as Dobby the cat and clear the convention booth of boxes, selfie sticks,
and other con-crowd pests. Four waves, local high scores, optional practice
skins. Works offline. No accounts, no ads, no tracking.

Laser Monkey vs the Con Crowd.
```

**Category:** Games → Arcade  
**Target audience:** 13+ (not Designed for Families)  
**IARC:** answer honestly — cartoon / fantasy violence, no realistic blood. Maid cosplay is stylized.  
**Data safety:** no data collected / shared. Scores and mute stay on device.

## 1. Upload keystore (once, you type the passwords)

```bash
mkdir -p "$HOME/keystores"
keytool -genkey -v \
  -keystore "$HOME/keystores/boothblaster-upload.keystore" \
  -alias boothblaster \
  -keyalg RSA -keysize 2048 -validity 10000
```

Put the file and both passwords in a password manager. **Never commit** `.keystore` / `.jks`.

## 2. Signed AAB

Mac / Colima:

```bash
export P4A_RELEASE_KEYSTORE="$HOME/keystores/boothblaster-upload.keystore"
export P4A_RELEASE_KEYSTORE_PASSWD='…'
export P4A_RELEASE_KEYALIAS=boothblaster
export P4A_RELEASE_KEYALIAS_PASSWD='…'
./tools/docker_build_release.sh
```

WSL (same env vars), from the Linux copy of the repo:

```bash
buildozer android release
```

Output: `bin/boothblaster-<version>-*.aab`

## 3. Check the artifact

```bash
# After you have an AAB or a release APK:
# 16 KB zip alignment on an APK extracted from the bundle if needed
zipalign -c -P 16 -v 4 bin/boothblaster-*-arm64-v8a-*.apk
```

Confirm:

- [ ] not `application-debuggable`
- [ ] `native-code: 'arm64-v8a'`
- [ ] `targetSdkVersion:'36'` / `sdkVersion:'24'`
- [ ] no `INTERNET` (or any unexpected) permission

## 4. Play Console (first weekend)

- [ ] Create app **Booth Blaster**, free
- [ ] Enroll **Play App Signing** (upload key = step 1)
- [ ] Upload the AAB to **internal testing**
- [ ] Privacy policy URL above
- [ ] Data safety: no collection
- [ ] IARC questionnaire
- [ ] Listing assets + copy from this doc
- [ ] Target 13+
- [ ] Install on a phone **from the Play internal-test link**, not sideload

## 5. Device smoke (internal track)

- [ ] Cold start → title → start
- [ ] Drag to move / hold to fire
- [ ] Pause menu: continue / title / quit
- [ ] Game over → initials → leaderboard survives force-stop
- [ ] Back hold quits
- [ ] Mute still works
- [ ] No network permission prompt

## 6. Later (not v1)

- Dobby Treats via Play Billing
- MORE FROM LMC button
- Promote internal → closed → production
