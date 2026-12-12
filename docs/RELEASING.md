# Releasing Binder

Binder's first independent release is **1.0.0**, Android version code **48**.
The visible version restarts independently of Gander; internal codes stay above
inherited code 47 and increase for every future release. Use MAJOR.MINOR.PATCH.

This guide is manual. The signing helper builds and verifies locally; it does not
commit, push, tag, upload, or publish anything. CI still produces unsigned release
builds when no private signing configuration is supplied.

## 1. Keep the signing identity safe

The initial key was generated outside the repository in the sibling directory:

```text
../Keys/Binder/binder-release.p12
../Keys/Binder/signing.properties
../Keys/Binder/binder-release-certificate.pem
```

The keystore is PKCS12, alias `binder`, RSA 3072, with 10,000 days of validity.
The owner is `shashwat42`. The key and signing properties have owner-only permissions.
The properties file contains a randomly generated password and these four fields:

```text
BINDER_KEYSTORE_PATH
BINDER_KEYSTORE_TYPE
BINDER_STORE_PASSWORD
BINDER_KEY_PASSWORD
```

Back up the keystore and password securely in an encrypted backup separate from this
computer. Keep the password available in your password manager. Do not upload the key
or properties file to the repository or attach them to a release. The certificate is
public and contains no private key. Android requires the signing identity for future
updates; see [Android's signing documentation](https://developer.android.com/studio/publish/app-signing).

Expected public signing certificate SHA-256:

```text
AE:C8:C0:CB:27:EF:D5:23:50:49:79:43:40:CF:78:3E:22:23:59:AA:38:85:C8:61:7B:D7:F3:AC:B6:DE:B2:F4
```

Validate the key without building:

```sh
python3 scripts/build-signed-release.py ../Keys/Binder/signing.properties --check
```

The helper passes passwords through process environment variables, not command arguments.
It never prints passwords or copies the key into the repository.

## 2. Review, commit, and merge the preparation

The local preparation is on `feature/binder-1.0.0`. Review its diff, release date in
`CHANGELOG.md`, version numbers, store changelog `48.txt`, and signing configuration.
These changes and the approved logo exports must be reviewed, committed and merged
through a pull request before publishing. Check every listed file before staging.

From the repository root, after reviewing the diff:

```sh
git diff --check
git diff
git add -A
git commit -m "Prepare Binder 1.0.0"
git push -u origin feature/binder-1.0.0
```

Open a pull request from `feature/binder-1.0.0` to `main` on GitHub. Wait for both the
Android build and viewer jobs to pass, then merge it and wait for `main` CI to pass.
No signing secrets need to be added to GitHub for this manual release process.

## 3. Configure the local build tools

Install JDK 21 and Android SDK platform 36 with Android SDK build-tools. Android Studio's
SDK Manager can install the SDK. Set `JAVA_HOME` to JDK 21, and set `ANDROID_HOME` to the SDK
or configure `sdk.dir` in the ignored `local.properties` file. Ensure `java` and `keytool`
on PATH come from the selected JDK. The helper also needs Python 3.9 or later.

Check that `java -version` reports 21. The machine used to prepare this guide currently
has Java 25 and no configured Android SDK, so a signed APK has not been built here.
The keystore itself has been opened and verified successfully.

## 4. Build the merged source and verify it

```sh
git switch main
git pull --ff-only origin main
git status --short
python3 scripts/build-signed-release.py ../Keys/Binder/signing.properties
```

Start from a clean working tree. The helper cleans old build outputs, builds the release,
verifies its signature using SDK `apksigner`, checks that its certificate matches the
private key's public certificate, and checks the APK package and version with `aapt2`.
It only reports success after all checks pass. It creates:

```text
app/build/outputs/binder/release/Binder-1.0.0.apk
app/build/outputs/binder/release/SHA256SUMS
```

Do not distribute `-debug.apk` or `-unsigned.apk` as the production release.
The signed APK must identify itself as `io.github.shashwat42.binder`, version `1.0.0`,
version code `48`, and use the public certificate fingerprint above.

Verify the checksum independently if desired:

```sh
cd app/build/outputs/binder/release
sha256sum -c SHA256SUMS
```

## 5. Test the signed APK

Install `Binder-1.0.0.apk` on your phone and test the release build, not just the previous
debug APK: branding, file picker and folders, supported file formats, large-file behavior,
sharing/printing, and errors. Release shrinking differs from debug builds.

The debug package ends in `.debug`, so the debug APK and production Binder can coexist.
Their app data and grants are separate. Gander also remains a separate application.
Future Binder releases should additionally be tested as upgrades over the previous
signed production APK, keeping app data intact.

## 6. Tag the exact tested commit

Return to the repository root, confirm the clean `main` checkout still matches the commit
you built and tested, then create and push the tag yourself:

```sh
git status --short
git log -1 --oneline
git tag -a v1.0.0 -m "Binder 1.0.0"
git push origin v1.0.0
```

Do not reuse or move an existing tag. Pushing a `v*` tag triggers the repository's Device
tests workflow. Wait for both device jobs to pass before publishing. If a tag run fails,
resolve the problem before releasing; do not silently publish an APK from different source.

## 7. Publish on GitHub yourself

1. Open [Binder Releases](https://github.com/shashwat42/Binder/releases).
2. Choose **Draft a new release**.
3. Select the existing tag **v1.0.0**.
4. Set the title to **Binder 1.0.0**.
5. Write the release notes below, or adapt them after reviewing the final changes.
6. Attach **Binder-1.0.0.apk** and **SHA256SUMS** from the verified build output.
7. Mark it as the latest release and leave the pre-release option off for the stable release.
8. Save the draft, review the tag, notes and two assets, then click **Publish release** yourself.

These steps follow [GitHub's release instructions](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).
Do not attach the keystore or signing properties. A GitHub Actions artifact ZIP is not the
production APK release asset; attach the signed `.apk` itself.

Suggested release notes:

> First independent Binder release, maintained by shashwat42.
>
> - Blue-and-white goose-in-a-spiral-binder identity.
> - Fully offline Android viewing for documents, books, spreadsheets, presentations,
>   images, audio/video, ZIP archives, STL models and text DXF drawings.
> - Based on Gander, with its original attribution and third-party licenses preserved.
> - Android 8.0 or later. Some formats require a recent Android System WebView.
>
> Download Binder-1.0.0.apk below. SHA256SUMS contains its checksum.
> Binder installs separately from Gander and Binder debug builds.

After publishing, download the release asset once and verify its checksum against the
locally generated file. Future releases reuse this key, increment the internal version
code, update the semantic version and changelogs, and repeat the verification steps.
