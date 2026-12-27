"""Update a source version and all its publisher checksums in one change."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


def download(url):
    return subprocess.check_output(
        ["curl", "--fail", "--silent", "--show-error", "--location",
         "--proto", "=https", "--retry", "3", "--max-time", "120", url]
    )


def verified_digest(url, expected):
    if not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Missing or malformed SHA256")
    if hashlib.sha256(download(url)).hexdigest() != expected:
        raise ValueError(f"Archive checksum mismatch at {url}")
    return expected


def replace(text, pattern, value, count=1):
    updated, matches = re.subn(pattern, lambda m: m[1] + value, text)
    if matches != count:
        raise ValueError(f"Expected {count} matches for {pattern}, found {matches}")
    return updated


def version_tuple(version):
    if not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", version):
        raise ValueError("Expected a stable three-part version")
    return tuple(map(int, version.split(".")))


def update(app):
    directory = Path("apps") / app
    bake = directory / "docker-bake.hcl"
    image = directory / "Dockerfile"
    hcl, docker = bake.read_text(), image.read_text()
    if app == "postgresql":
        release = json.loads(subprocess.check_output(
            ["gh", "api", "repos/timescale/pg_textsearch/releases/latest"]
        ))
        version = release["tag_name"].removeprefix("v")
        variable = "PG_TEXTSEARCH_VERSION"
    elif app == "moodle-php-apache":
        release = json.loads(download("https://www.php.net/releases/index.php?json&version=8.4"))
        version = release["version"]
        variable = "VERSION"
    else:
        raise ValueError("Unknown application")

    pattern = rf'(variable "{variable}" [{{][^}}]*?default\s*=\s*")([0-9.]+)'
    current = re.search(pattern, hcl)[2]
    new, old = version_tuple(version), version_tuple(current)
    if new[0] != old[0] or (app == "moodle-php-apache" and new[:2] != (8, 4)):
        raise ValueError("Unsupported release line")
    if new < old:
        raise ValueError("Refusing downgrade")
    hcl = replace(hcl, pattern, version)
    if app == "postgresql":
        major = re.search(r'variable "VERSION" [{][^}]*?default\s*=\s*"(\d+)', hcl)[1]
        assets = {a["name"]: a["digest"] for a in release["assets"]}
        for arch in ("amd64", "arm64"):
            name = f"pg-textsearch-v{version}-pg{major}-{arch}.zip"
            url = f"https://github.com/timescale/pg_textsearch/releases/download/v{version}/{name}"
            sha = verified_digest(url, assets[name].removeprefix("sha256:"))
            docker = replace(docker, rf'({arch}\) sha256=")[a-f0-9]{{64}}', sha)
    else:
        name = f"php-{version}.tar.xz"
        source = next(s for s in release["source"] if s["filename"] == name)
        sha = verified_digest(f"https://www.php.net/distributions/{name}", source["sha256"])
        hcl = replace(hcl, r'(variable "PHP_SOURCE_SHA256" [{]\s*default = ")[a-f0-9]{64}', sha)
        docker = replace(docker, r"(ARG VERSION=)[0-9.]+", version, 2)
        docker = replace(docker, r"(ARG PHP_SOURCE_SHA256=)[a-f0-9]{64}", sha, 2)
    if new == old and (hcl != bake.read_text() or docker != image.read_text()):
        raise ValueError("Published checksum changed for an existing version. Review manually.")
    bake.write_text(hcl)
    image.write_text(docker)
    print(f"{app} verified {version}")


if __name__ == "__main__":
    update(sys.argv[1])
