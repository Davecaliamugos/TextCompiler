# Publishing a release

[Back to README](../README.md)

Repository: [Davecaliamugos/Compiler](https://github.com/Davecaliamugos/Compiler)

This repository keeps source code separate from downloadable Windows builds. The README buttons use GitHub's [latest-release asset URLs](https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases).

## 1. Prepare the upload files

After building both editions and passing the installer lifecycle checks, run:

```powershell
python scripts/prepare_github.py
```

The script verifies the current executable and setup checksums, the packaged-app report, and the contents of the portable ZIP. It stages public source from an explicit list, keeping personal settings, exports, build caches, old binaries, and local tool downloads out of the source archive.

| Output | Purpose |
| --- | --- |
| `github/Codebase-Compiler-Source.zip` | Source files and docs to extract into a local checkout or upload using GitHub's web interface. |
| `github/release-assets/Codebase-Compiler-Setup.exe` | Installer asset for the primary download button. |
| `github/release-assets/Codebase-Compiler-Portable.zip` | Portable asset for the second download button. |
| `github/release-assets/SHA256SUMS.txt` | SHA-256 checksums for the two downloadable assets. |
| `github/RELEASE-NOTES.md` | Text to paste into the release description. |

The versioned local setup is copied to the stable filename above. Renaming the copy does not change its bytes or checksum. Do not attach personal preference JSON files to a release.

## 2. Upload the repository source

If the repository already has files, review and merge the prepared source into a local checkout. Keep any existing repository history and license decisions. If it is empty, extract the source archive into your checkout and commit it.

For the GitHub web interface, extract `Codebase-Compiler-Source.zip` first, then upload its files and folders. Do not upload only the ZIP as the repository's source: GitHub needs `README.md` at the repository root to display it.

The `.gitignore` excludes local settings and generated outputs. Choose and add a license if you want to grant reuse rights; a license has not been selected by this preparation step.

## 3. Create the release

1. Open the repository's [Releases](https://github.com/Davecaliamugos/Compiler/releases) page and choose **Draft a new release**.
2. Create tag **v1.4.0** on the commit containing the prepared source.
3. Use **Codebase Compiler 1.4.0** as the release title.
4. Paste the contents of `github/RELEASE-NOTES.md` into the description.
5. Attach all three files from `github/release-assets/`.
6. Publish as a normal release and make it the latest release.

The buttons become usable after the release is published with these exact asset names:

```text
Codebase-Compiler-Setup.exe
Codebase-Compiler-Portable.zip
SHA256SUMS.txt
```

The automatically generated **Source code** archives are for developers; they are separate from the app downloads.

## 4. Check the public downloads

Open each README button, confirm the expected filename downloads, and compare its hash with `SHA256SUMS.txt`. Review the user guide links and icon too.

For future releases, keep the three asset names above unchanged. Update the app versions, changelog, and release notes, rebuild and verify, run the staging script, then publish the newer release as latest. The download buttons do not need a version edit.

## Download counts

GitHub's [release-assets API](https://docs.github.com/en/rest/releases/assets) exposes `download_count` for each asset. These count asset downloads, not unique people or completed installations. No website or app telemetry is needed for those counts.
