# GitHub Football Contribution Animation ⚽

A GitHub-native, theme-adaptive (dark & light) animated contribution card for [`Shubhamyadav-coder`](https://github.com/Shubhamyadav-coder): an articulated footballer stands on the left touchline and strikes spinning 3D footballs with luminous parabolic comet trails into every active day on your real 53-week GitHub contribution calendar.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-light.svg" />
    <img src="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-dark.svg" width="100%" alt="GitHub Football Contribution Animation" />
  </picture>
</p>

## Highlights

- **Theme-adaptive Dark & Light cards** using native `<picture>` (`prefers-color-scheme`) so it blends seamlessly with both GitHub Dark and GitHub Light.
- **Real GitHub calendar telemetry:** 53-week grid with month & weekday labels, real contribution count, active days, peak day, and synchronized matchday progress bar.
- **Zero-server, zero-dependency architecture:** Pure Python 3 standard library + SMIL SVG updated automatically via GitHub Actions.

## Architecture

```text
GitHub Actions (daily schedule + workflow_dispatch)
        │
        ▼
GitHub GraphQL API (fetches 53-week contribution calendar)
        │
        ▼
football.py (zero-dependency Python 3 dual-theme SVG generator)
        │
        ▼
dist/football-dark.svg & dist/football-light.svg (committed only when changed)
        │
        ▼
GitHub Profile README (Shubhamyadav-coder/Shubhamyadav-coder)
```

## Authentication & Secrets

- **Default (zero setup required):** Uses GitHub Actions' built-in `secrets.GITHUB_TOKEN` with `contents: write` permission (works automatically for public contributions).
- **Optional (`CONTRIB_TOKEN`):** To also include private repository contributions (with "Include private contributions on my profile" enabled in GitHub settings), add a repository secret named `CONTRIB_TOKEN` with a Personal Access Token having minimum scope `read:user`.

Never commit tokens or credentials to this repository.

## Running Locally

```bash
export GITHUB_TOKEN="your_github_token"
python3 football.py --username Shubhamyadav-coder --output-dir dist --theme both
```

## Embedding in a GitHub Profile README

```html
### MY GITHUB ACTIVITY ⚽

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-dark.svg" />
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-light.svg" />
    <img src="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-dark.svg" width="100%" alt="GitHub Football Contribution Animation" />
  </picture>
</p>
```
