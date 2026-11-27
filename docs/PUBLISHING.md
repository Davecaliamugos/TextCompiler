# Publishing app downloads

[Back to the private development README](../README.md)

**The application source repository must remain private. Never publish its files, Git history, tests, build scripts, preferences, or a source ZIP.**

Public downloads belong only in [Davecaliamugos/Compiler-Downloads](https://github.com/Davecaliamugos/Compiler-Downloads), which has an independent history containing public documentation and images.

## Prepare the public files

Build and verify both Windows editions as described in [Development](DEVELOPMENT.md), then run:

```powershell
python -B scripts/prepare_github.py
```

For existing verified downloads, specify their release folder if needed:

```powershell
python -B scripts/prepare_github.py --release-dir "C:\path\to\release-folder"
```

The script checks download hashes, validates the three-file portable ZIP, and stages only this approved public tree:

```text
repository/
  .gitignore
  README.md
  USER-GUIDE.md
  CHANGELOG.md
  assets/
    app.png
    download-installer.svg
    download-portable.svg
```

The public `.gitignore` ignores everything except these exact documentation and image files. No application source or private Git history is copied.

| Local output | Use |
| --- | --- |
| `github/repository/` | The only files to commit in the public downloads repository. |
| `github/Codebase-Compiler-Downloads.zip` | Archive of those seven public files only. |
| `github/release-assets/Codebase-Compiler-Setup.exe` | Installer release asset. |
| `github/release-assets/Codebase-Compiler-Portable.zip` | Portable release asset. |
| `github/release-assets/SHA256SUMS.txt` | Download checksums. |
| `github/RELEASE-NOTES.md` | Public release description. |

The script never creates a source archive. Move any old source archive out of the release-upload folder into private storage.

## Keep the repositories separate

The development repository and downloads repository must be separate Git repositories. Never change this source repository's remote to the public downloads repository, copy its `.git` folder, or push its branches/tags there.

Before pushing development commits, verify that the source remote points to the private repository and GitHub reports its visibility as private. If you cannot verify visibility, do not push.

For the public repository, initialize a fresh history from the seven approved files or clone the existing downloads repository and update those files only. Review the entire tracked file list before every public push. Keep installers and portable ZIPs in Releases rather than Git commits.

## Publish a release

1. Commit the seven approved public files to `Compiler-Downloads`.
2. Open its Releases page and create a release tag matching the built version (for example, `v1.5.1`) on that documentation commit.
3. Use **Codebase Compiler 1.5.1** as the title and paste `github/RELEASE-NOTES.md` into the description.
4. In the separate **Attach binaries** area, upload all three files from `github/release-assets/`.
5. Publish as a normal release and set it as latest.

Keep these filenames unchanged so the README's [latest-release download links](https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases) continue to work:

```text
Codebase-Compiler-Setup.exe
Codebase-Compiler-Portable.zip
SHA256SUMS.txt
```

GitHub's automatic **Source code** archives in this public repository will contain only its documentation. App source stays in the private development repository.

After publication, test both README buttons and compare downloaded hashes with `SHA256SUMS.txt`. GitHub's [release-assets API](https://docs.github.com/en/rest/releases/assets) provides asset download counts; these are not unique users or completed installations.
