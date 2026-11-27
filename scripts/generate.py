"""Generate Code Pet SVG assets and update README.md."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from fetch_github import fetch_github_profile
from render_svgs import (
    render_pet_about,
    render_pet_card,
    render_pet_device,
    render_pet_log,
    render_pet_stack,
)

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
START_MARKER = "<!-- CODE-PET:START -->"
END_MARKER = "<!-- CODE-PET:END -->"


def build_code_pet_block(data: dict) -> str:
    login = data["login"]
    name = data.get("name") or login
    repos = data.get("repos", [])

    repo_links = []
    for idx, repo in enumerate(repos[:4]):
        url = repo["url"]
        rname = repo["name"]
        desc = repo.get("description") or rname
        repo_links.append(
            f'<a href="{url}"><img src="./assets/pet-card-{idx}.svg" width="49%" alt="{rname}: {desc}" /></a>'
        )

    repos_block = "\n".join(repo_links)
    website_link = f" · [Website]({data['website']})" if data.get("website") else ""

    return f"""{START_MARKER}
<img src="./assets/pet-device.svg" width="100%" alt="{name}'s code pet" />

<sub>My pet grows with my real contributions: a 13-week streak fills its meter, a full year of weeks makes it glow, and two quiet weeks put it to sleep until my next commit.</sub>

<img src="./assets/pet-about.svg" width="100%" alt="About {name}" />

{repos_block}

<img src="./assets/pet-stack.svg" width="100%" alt="Top Languages" />

<img src="./assets/pet-log.svg" width="100%" alt="Contribution Care Log" />

[GitHub](https://github.com/{login}){website_link}

<sub>Code Pet · fed by real GitHub contributions · self-hosted via GitHub Actions</sub>
{END_MARKER}"""


def update_readme(readme_path: Path, block: str) -> None:
    if not readme_path.exists():
        readme_path.write_text(block + "\n", encoding="utf-8")
        return

    existing = readme_path.read_text(encoding="utf-8")
    if START_MARKER in existing and END_MARKER in existing:
        before = existing.split(START_MARKER, 1)[0]
        after = existing.split(END_MARKER, 1)[1]
        readme_path.write_text(f"{before}{block}{after}", encoding="utf-8")
    else:
        sep = "\n\n" if existing.strip() else ""
        readme_path.write_text(f"{block}{sep}{existing.lstrip()}", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Code Pet profile SVGs")
    parser.add_argument(
        "--username",
        default=os.environ.get("GITHUB_USERNAME")
        or os.environ.get("GITHUB_REPOSITORY_OWNER")
        or "",
        help="GitHub username",
    )
    args = parser.parse_args()
    if not args.username:
        raise SystemExit(
            "Error: provide --username or set GITHUB_USERNAME / GITHUB_REPOSITORY_OWNER."
        )

    data = fetch_github_profile(args.username)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    (ASSETS_DIR / "pet-device.svg").write_text(render_pet_device(data), encoding="utf-8")
    (ASSETS_DIR / "pet-about.svg").write_text(render_pet_about(data), encoding="utf-8")
    (ASSETS_DIR / "pet-stack.svg").write_text(render_pet_stack(data), encoding="utf-8")
    (ASSETS_DIR / "pet-log.svg").write_text(render_pet_log(data), encoding="utf-8")

    for idx, repo in enumerate(data.get("repos", [])[:4]):
        (ASSETS_DIR / f"pet-card-{idx}.svg").write_text(
            render_pet_card(repo, idx), encoding="utf-8"
        )

    update_readme(ROOT / "README.md", build_code_pet_block(data))
    print(f"Generated Code Pet assets for @{data['login']} in {ASSETS_DIR}")


if __name__ == "__main__":
    main()
