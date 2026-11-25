"""Fail closed before pushing this application's source to a GitHub remote."""

import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

SOURCE_REPOSITORY = "Davecaliamugos/TextCompiler"


def repository_from_url(url):
    if url.startswith("git@github.com:"):
        repository = url.removeprefix("git@github.com:")
    else:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != "github.com":
            raise ValueError("Only the verified private GitHub source repository is allowed.")
        repository = parsed.path.lstrip("/")
    repository = repository.removesuffix(".git").rstrip("/")
    if repository.lower() != SOURCE_REPOSITORY.lower():
        raise ValueError("Source pushes are allowed only to the private TextCompiler repository.")
    return repository


def main():
    try:
        if len(sys.argv) != 3:
            raise ValueError("A remote name and URL are required.")
        repository = repository_from_url(sys.argv[2])
        env = os.environ.copy()
        env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never")
        credential = subprocess.run(
            ["git", "-c", "credential.interactive=false", "credential", "fill"],
            input="protocol=https\nhost=github.com\nusername=Davecaliamugos\n\n",
            capture_output=True, text=True, env=env, timeout=30,
        )
        values = dict(line.split("=", 1) for line in credential.stdout.splitlines() if "=" in line)
        token = values.get("password") if credential.returncode == 0 else None
        if not token:
            raise ValueError("Cannot verify repository privacy with the saved GitHub account.")
        request = urllib.request.Request(
            "https://api.github.com/repos/" + repository,
            headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2026-03-10", "User-Agent": "CodebaseCompiler-Private-Push-Guard"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            metadata = json.load(response)
        if metadata.get("private") is not True or metadata.get("full_name", "").lower() != SOURCE_REPOSITORY.lower():
            raise ValueError("Destination is not the verified private source repository.")
        print("Source push privacy check passed: TextCompiler is private.")
        return 0
    except (ValueError, OSError, subprocess.SubprocessError):
        print("SOURCE PUSH BLOCKED: destination privacy could not be verified. Keep source private and check the remote and GitHub sign-in.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
