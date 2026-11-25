# Repository privacy

This is Dave's private application source repository. Never make it public or push
its source, tests, build scripts, settings, or Git history to a public repository.
Before pushing this repository, verify that the destination repository is private.
If visibility cannot be verified, do not push.

The installed local pre-push hook calls `scripts/check_private_remote.py` and
blocks pushes unless the canonical source repository is verified private.
Do not bypass or disable that guard to publish source.

The only public distribution repository is
`https://github.com/Davecaliamugos/Compiler-Downloads`.
It must have a fresh, independent Git history containing only the documentation
and images explicitly staged by `scripts/prepare_github.py`. App binaries belong
in GitHub Releases. Never publish a source archive or copy this `.git` directory.

User preferences and local paths must not be included in public uploads.
