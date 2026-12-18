# GitHub Football Contribution Animation ⚽

A GitHub-native animated contribution graph for [`Shubhamyadav-coder`](https://github.com/Shubhamyadav-coder): a footballer stands in the left corner and kicks a football in an arc across every active day on the contribution calendar, popping each cell in a continuous loop.

<p align="center">
  <img src="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-contribution.svg" width="100%" alt="GitHub Football Contribution Animation" />
</p>

## Architecture

No external server or Vercel deployment is required. Everything runs natively on GitHub:

```text
GitHub Actions (daily schedule + manual workflow_dispatch)
        │
        ▼
GitHub GraphQL API (fetches real contribution calendar)
        │
        ▼
football.py (zero-dependency Python 3 SVG generator)
        │
        ▼
dist/football-contribution.svg (committed only when changed)
        │
        ▼
GitHub Profile README (Shubhamyadav-coder/Shubhamyadav-coder)
```

## Authentication & Secrets

- **Default (zero setup required):** The workflow uses GitHub Actions' built-in `secrets.GITHUB_TOKEN` with `contents: write` permission. This works automatically for public GitHub contributions.
- **Optional (`CONTRIB_TOKEN`):** If you also want **private repository contributions** counted (assuming "Include private contributions on my profile" is enabled in your GitHub profile settings), create a repository secret named `CONTRIB_TOKEN` with a Personal Access Token that has minimum scope `read:user`. The workflow automatically prefers `CONTRIB_TOKEN` when present and falls back to `GITHUB_TOKEN`.

Never commit tokens or credentials to this repository.

## Running Locally

```bash
export GITHUB_TOKEN="your_github_token"
python3 football.py --username Shubhamyadav-coder --output dist/football-contribution.svg
```

## Embedding in a GitHub Profile README

```markdown
### MY GITHUB ACTIVITY ⚽

<p align="center">
  <img src="https://raw.githubusercontent.com/Shubhamyadav-coder/football-contribution-animation/main/dist/football-contribution.svg" width="100%" alt="GitHub Football Contribution Animation" />
</p>
```
