"""Build the two upstream releases for the PantsPlugins Dalamud repository."""

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile


REPOSITORY = "uiharuayako/PantsPlugins"
# Upstream repository, plugin project, include preview releases.
PLUGINS = (
    ("Dragonw233/XTeleport", "Teleport/Teleport.csproj", False),
    ("uiharuayako/XSkillSpeak", "Plugin/XSkillSpeak.csproj", True),
)


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def latest_release(repo, previews):
    endpoint = f"repos/{repo}/releases"
    if previews:
        pages = json.loads(subprocess.check_output(
            ["gh", "api", "--paginate", "--slurp", endpoint + "?per_page=100"]
        ))
        release = max(
            (r for page in pages for r in page if not r["draft"]),
            key=lambda r: r["published_at"],
        )
    else:
        release = json.loads(subprocess.check_output(["gh", "api", endpoint + "/latest"]))
    tag = release["tag_name"]
    if not re.fullmatch(r"v?\d+(?:\.\d+){1,3}(?:-[A-Za-z0-9.-]+)?", tag):
        raise ValueError(f"{repo}: unsupported version tag {tag!r}")
    return {"tag": tag, "published": release["published_at"], "preview": release["prerelease"]}


def asset_url(tag, internal):
    return f"https://github.com/{REPOSITORY}/releases/download/{tag}/{internal}.zip"


def plan(work):
    releases = {repo: latest_release(repo, previews) for repo, _, previews in PLUGINS}
    tag = "_".join(repo.split("/")[1] + "-" + release["tag"] for repo, release in releases.items())
    write_json(work / "plan.json", {"tag": tag, "releases": releases})
    catalog = json.loads(Path("pluginmaster.json").read_bytes())
    current = [(entry["InternalName"], entry["DownloadLinkInstall"]) for entry in catalog]
    names = [Path(project).stem for _, project, _ in PLUGINS]
    changed = current != [(name, asset_url(tag, name)) for name in names]
    print(f"{tag}: " + ("build required" if changed else "already published"))
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
            print(f"changed={str(changed).lower()}\ntag={tag}", file=stream)


def build(work):
    release_plan = json.loads((work / "plan.json").read_bytes())
    output = work / "dist"
    output.mkdir(exist_ok=True)
    catalog = []
    notes = []
    for repo, project, _ in PLUGINS:
        release = release_plan["releases"][repo]
        tag = release["tag"]
        version = tag.removeprefix("v").split("-")[0]
        internal = Path(project).stem
        with TemporaryDirectory() as tmp:
            source = Path(tmp)
            subprocess.run(["git", "clone", "--quiet", "--depth", "1", "--branch", tag,
                            f"https://github.com/{repo}.git", tmp], check=True)
            sha = subprocess.check_output(["git", "-C", tmp, "rev-parse", "HEAD"], text=True).strip()
            # The Teleport release tag carries the shipped version even when the csproj is older.
            subprocess.run(["dotnet", "build", project, "-c", "Release", f"-p:Version={version}",
                            f"-p:DalamudLibPath={Path(os.environ['DALAMUD_HOME']).as_posix()}/"],
                           cwd=source, check=True)
            package = source / Path(project).parent / "bin" / "Release" / internal / "latest.zip"
            asset = output / f"{internal}.zip"
            shutil.copyfile(package, asset)
            with ZipFile(asset, "a", compression=ZIP_DEFLATED) as archive:
                manifest = json.loads(archive.read(f"{internal}.json"))
                archive.getinfo(f"{internal}.dll")
                expected = version.split(".")
                expected.extend(["0"] * (4 - len(expected)))
                if manifest["InternalName"] != internal or manifest["AssemblyVersion"].split(".") != expected:
                    raise ValueError(f"{repo}: package identity/version disagrees with {tag}")
                if manifest["DalamudApiLevel"] != int(os.environ["DALAMUD_API_LEVEL"]):
                    raise ValueError(f"{repo}: package API level differs from the CN build references")
                if (source / "LICENSE").is_file() and "LICENSE" not in archive.namelist():
                    archive.write(source / "LICENSE", "LICENSE")
        url = asset_url(release_plan["tag"], internal)
        manifest.update(RepoUrl=f"https://github.com/{repo}", DownloadLinkInstall=url,
                        DownloadLinkUpdate=url, DownloadLinkTesting=url,
                        LastUpdate=str(int(datetime.fromisoformat(release["published"]).timestamp())))
        catalog.append(manifest)
        label = tag + ("（预览版）" if release["preview"] else "")
        notes.append(f"- [{repo} {label}](https://github.com/{repo}/tree/{sha})")
    write_json(output / "pluginmaster.json", catalog)
    (output / "notes.md").write_text("\n".join(notes) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("plan", "build"))
    parser.add_argument("work", type=Path, help="staging directory for this run")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    if args.command == "plan":
        plan(args.work)
    else:
        build(args.work)
