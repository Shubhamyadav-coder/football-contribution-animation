# GitHub Football Contribution Animation

A Vercel Python function that returns an animated SVG of the GitHub contribution calendar for `Shubhamyadav-coder`.

## Deploy

1. Push this folder to a new GitHub repository.
2. Import that repository into Vercel.
3. In Vercel Project Settings → Environment Variables, add `GITHUB_TOKEN` with a GitHub personal access token that can read your user profile data.
4. Redeploy after adding the variable.
5. Test `https://YOUR-PROJECT.vercel.app/api/football`.

## Add to your GitHub profile README

```html
<p align="center">
  <img src="https://YOUR-PROJECT.vercel.app/api/football" width="100%" alt="Football contribution animation" />
</p>
```

The token must remain in Vercel environment variables. Never commit it to this repository or put it in your README.
