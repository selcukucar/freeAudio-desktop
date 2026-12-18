# Installer scope verification

New installations default to administrative/all-users mode using {autopf}. Inno Setup's native override dialog offers current-user installation. Existing mode/directory reuse supports older Popen updaters that do not pass scope flags. New installed applications read install-mode.ini and pass /ALLUSERS or /CURRENTUSER explicitly. Portable profiles remain unchanged.

The setup loader must retain an asInvoker manifest so it can select a mode before Windows elevation. Setup never writes Roaming profile data. Uninstalling deletes `%APPDATA%\freeAudioDesktop` and the application's temporary files, in every Windows profile for an all-users installation, after one confirmation that says so. Recordings and downloads are never touched. Do not add AppMutex: silent in-app updates would wait for themselves. Opposite-scope installations for the current account are blocked rather than automatically uninstalled or duplicated. Scope changes require uninstall/reinstall; the conflict message tells users to back up their profile first.

Windows CI verifies legacy 1.2.0 per-user upgrade without a scope flag, explicit current-user upgrade, both cross-scope blocks, fresh default Program Files installation, machine-scope upgrade, and that both uninstall operations remove the profile and temporary files but keep a recording. These checks run only on disposable GitHub runners and refuse an unexpected existing installation. The normal desktop smoke check skips audio output on CI; actual audio is tested locally.

---

# Verified release publication

A push to main runs regression tests, builds packages, checks archive hashes and installs 1.1.3 followed by the new installer on a disposable Windows runner. Packaged startup must preserve settings, favourites, progress and a pre-upgrade backup. Only after these checks pass does the workflow publish a release for the source VERSION. Existing releases are preserved. Increment VERSION before preparing a new release. The versioned CHANGELOG section supplies release notes; the published source commit is tagged by GitHub CLI. Manual workflow_dispatch remains available.

In-app installation passes RESTARTAPP=1 to request launch after silent setup; ordinary silent installation does not unexpectedly open the application. Download and launch tests reject missing hashes, changed files and untrusted redirects. Installer integration uses isolated APPDATA on CI and refuses to run on an ordinary computer.

Packages are currently unsigned. SIGNING.md records the dependency-license obstacle to SignPath Foundation and the requirements for a future signing workflow. Never present checksum verification as publisher authentication.

---

# Desktop release process

The configured target is `selcukucar/freeAudio-desktop`. Remote publication status must be verified separately; configuration alone does not publish a repository or release.

1. Put the contents of this source directory at the root of the chosen repository.
2. Set `repository` in `release-channel.json` to the real `owner/repository` name. Keep `schema` equal to 1. Never point to the NVDA add-on release repository.
3. Set the version once in `desktop/version.py`; update `CHANGELOG.md` and the documentation.
4. Run the Windows tests with an actual audio output device, then `tools/live_checks.py` for current public-service checks.
5. Build with Python 3.14 x64 and Inno Setup using the command in README.md. Run `tools/verify_release.py` against the output directory.
6. Test both language profiles and the upgrade from the preceding installer. Confirm that favourites, credentials and media positions survive. Portable users retain their own `data` directory.
7. If a code-signing certificate is available, sign the application EXE before packaging and the installer after compilation; regenerate checksums after signing. This source includes no certificate, key or publisher identity.
8. Push the work to a branch and start the workflow there with `workflow_dispatch`. It runs every check and builds the packages without publishing. Try the resulting setup program.
9. Merge to `main` only when the version is ready: **a push to `main`, or a version tag, publishes the release immediately** if that version does not exist yet. The update checker follows the latest stable release, excluding drafts and prereleases.

Versions are `YEAR.MONTH`, for example 2026.12; a correction in the same month is 2026.12.1. Publish one release when a set of changes is complete rather than one per change.

`workflow_dispatch` builds packages without creating a release. The current workflow expects Inno Setup on the Windows runner. Audio output tests are explicitly skipped on a headless hosted runner; those checks must pass on a real Windows audio device before a public release.

The updater opens a trusted release page after user confirmation. It does not run a downloaded executable in the background. No release endpoint, signing certificate or unattended update server is invented by this source tree.
