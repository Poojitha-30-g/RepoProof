from urllib.parse import urlparse


def parse_repository_input(value):
    """Return (owner, repo); repo is None when the input is a username."""
    value = value.strip().rstrip("/")
    if not value:
        raise ValueError("Enter a GitHub username or repository URL.")

    if "://" not in value and "/" not in value:
        if value.startswith("@"):
            value = value[1:]
        if not value or any(char.isspace() for char in value):
            raise ValueError("Enter a valid GitHub username.")
        return value, None

    candidate = value if "://" in value else f"https://github.com/{value}"
    parsed = urlparse(candidate)
    if parsed.netloc.lower() not in {"github.com", "www.github.com"}:
        raise ValueError("Use a github.com repository URL or owner/repository.")
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) < 2:
        raise ValueError("Repository URL should look like https://github.com/owner/repository.")
    owner, repo = parts[0], parts[1]
    if repo.endswith(".git"):
        repo = repo[:-4]
    if not owner or not repo or any(char.isspace() for char in owner + repo):
        raise ValueError("That repository address does not look valid.")
    return owner, repo
