# GitHub Football Contribution Animation

A theme-adaptive animated SVG that turns a GitHub contribution calendar into a football scene: an illustrated footballer kicks animated balls toward active contribution days.

The card uses real contribution-calendar data for the selected GitHub account and is generated with Python and SVG. It is designed to run on GitHub Actions without a separate server.

## Preview

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-light.svg" />
  <img src="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-dark.svg" width="100%" alt="Animated football-themed GitHub contribution calendar" />
</picture>

## Features

- **Real contribution data:** displays a 53-week contribution calendar.
- **Dark and light themes:** separate SVG outputs are selected with the README `<picture>` element.
- **Animated football scene:** an illustrated player, footballs, and motion trails connect the visual to active contribution days.
- **Contribution summary:** includes calendar labels and contribution activity indicators generated from the fetched data.
- **No application server:** generation uses Python's standard library and SVG animation.
- **Automated updates:** GitHub Actions can regenerate the SVG on a daily schedule or through a manual workflow run.

## How it works

```text
GitHub Actions
     │
     ▼
GitHub GraphQL API
(fetch contribution calendar)
     │
     ▼
football.py
(generate themed SVG files)
     │
     ▼
dist/football-dark.svg
 dist/football-light.svg
     │
     ▼
GitHub profile README
```

The generated files are committed only when their contents change.

## Run locally

### 1. Clone the repository

```bash
git clone https://github.com/Shubhamyadav-coder/football-contribution-animation.git
cd football-contribution-animation
```

### 2. Provide a GitHub token

The script reads `GITHUB_TOKEN` when run locally. Create a token with the minimum permissions required to read the contribution data for the account you want to display, then set it in your shell.

**macOS / Linux**

```bash
export GITHUB_TOKEN="your_github_token"
```

**PowerShell**

```powershell
$env:GITHUB_TOKEN = "your_github_token"
```

Never commit a token or paste it into the source code.

### 3. Generate both themes

```bash
python3 football.py --username Shubhamyadav-coder --output-dir dist --theme both
```

The generated files are written to `dist/`.

## GitHub Actions authentication

The workflow uses GitHub Actions' built-in `GITHUB_TOKEN` with repository content-write permission to update generated files for public contribution data.

To include private contribution data, the repository supports an optional `CONTRIB_TOKEN` secret. Configure it only in the repository's Actions secrets, with the minimum `read:user` scope required by the project, and enable **Include private contributions on my profile** in GitHub settings. Do not store personal access tokens in tracked files.

## Embed the animation in a profile README

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-light.svg" />
  <img src="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-dark.svg" width="100%" alt="Football-themed GitHub contribution animation" />
</picture>
```

## Project files

| Path | Purpose |
| --- | --- |
| `football.py` | Fetches contribution data and generates the SVG cards |
| `.github/workflows/` | Scheduled and manually triggered automation |
| `dist/` | Generated dark and light SVG files |
| `football-preview.svg` | Preview asset |

## Notes

- The public card reflects the contribution data available to the workflow token.
- Private contributions require the optional token and the corresponding GitHub profile setting.
- GitHub Actions must have permission to write generated files back to the repository.
