---
name: zensical-ci-pages
description: Configure GitHub Pages hosting and GitHub Actions CI/CD pipelines for Zensical documentation sites. Use when setting up automated Zensical builds, PR validation checks, lychee internal and external link checking, uv dependency caching, GitHub Pages artifact deployments, or multi-version documentation with mike.
---

# Zensical CI & GitHub Pages

Set up fast, deterministic GitHub Actions workflows to validate pull requests, catch broken links with `lychee`, build Zensical sites, and deploy to GitHub Pages (single-version or multi-version with `mike`).

## When to Use

- Adding `.github/workflows/docs.yml` to build and publish a Zensical site to GitHub Pages.
- Creating a PR validation workflow that catches broken builds and broken internal links before merge.
- Setting up scheduled external link checking with `lycheeverse/lychee-action@v2` and `.lycheecache` caching.
- Setting up versioned documentation (`latest`, `dev`, `v1.x`, `v2.x`) using `mike` on `gh-pages`.
- Troubleshooting GitHub Pages permissions, `site_url` base-path mismatches, or `uv` installation issues in CI.

## Steps

### 1. Select the Deployment & Validation Patterns

Choose templates from `templates/` based on the repository's release and quality-gate needs:

- **Standard continuous deployment (`templates/github-pages.yml`):** Builds on PRs (validation only) and deploys `main` directly to GitHub Pages via official `actions/upload-pages-artifact` + `actions/deploy-pages`. Recommended default for most repositories.
- **Dedicated PR check + internal link gate (`templates/pr-preview.yml`):** Builds the site on PRs, runs `lychee` in `--offline` mode against built `site/` HTML to fail on broken internal links/anchors without flaking on external servers, and uploads `site/` as a downloadable preview artifact.
- **Scheduled external link check (`templates/link-check.yml` + `templates/lychee.toml.txt`):** Runs weekly (and on `workflow_dispatch`) to check all external URLs, DOIs, and NOAA/GitHub links in the built site with `.lycheecache` caching (`--cache --max-cache-age 1d`).
- **Versioned documentation (`templates/versioned-mike.yml`):** Uses `mike` to publish versioned snapshots on git tags (`v*`) and `dev` on `main` pushes to the `gh-pages` branch.

### 2. Configure Repository & `zensical.toml` Settings

1. **Set `site_url` in `zensical.toml`:**
   - Project site: `site_url = "https://<org>.github.io/<repo>/"`
   - Custom domain: `site_url = "https://docs.example.org/"` (also add `docs/CNAME` containing `docs.example.org`).
2. **Enable GitHub Pages in repo settings:**
   - For `github-pages.yml`: **Settings -> Pages -> Build and deployment -> Source: GitHub Actions**.
   - For `versioned-mike.yml`: **Settings -> Pages -> Source: Deploy from a branch (`gh-pages` / `/ (root)`)**.
3. **Path filtering:** Scope workflow `paths:` triggers to `docs/**`, `zensical.toml`, `mkdocs.yml`, and `.github/workflows/docs.yml` (plus `src/**` if `mkdocstrings` or Doxygen extracts API docs from source code).
4. **Copy `templates/lychee.toml.txt` to `lychee.toml`:** Customize `exclude` regexes for internal-only HPC URLs, localhost examples, or publisher domains that block automated bots.

### 3. Configure Two-Tier Link Checking with `lychee`

Separate internal link checks from external link checks so PRs never fail due to transient upstream outages:

1. **On every PR (`--offline`):** Run `lycheeverse/lychee-action@v2` after `zensical build` with `--offline --root-dir "$(pwd)/site" 'site/**/*.html'`. This verifies every relative page link, image path, and generated API link locally in seconds.
2. **On weekly schedule (external URLs):** Run `lycheeverse/lychee-action@v2` with `--config lychee.toml --cache --max-cache-age 1d --root-dir "$(pwd)/site" 'site/**/*.html'`, paired with `actions/cache/restore@v4` and `actions/cache/save@v4` on `.lycheecache`.

### 4. Install Zensical Cleanly in CI

- Prefer `pip install zensical` or `uv pip install --system zensical` (with `UV_LINK_MODE: copy`, because Zensical does not support `uv`'s symlink installation mode).
- Pin a compatible version range in `pyproject.toml` (`[dependency-groups] docs = ["zensical>=0.1"]`) so local and CI builds match.

### 5. Verify Permissions and Concurrency

- Always declare minimal `permissions:` (`contents: read`, `pages: write`, `id-token: write` for Actions-based Pages; `contents: write` for `mike` branch pushes).
- Set `concurrency:` with `cancel-in-progress: false` on the deployment job so in-flight production deployments are never aborted mid-publish.

## Gotchas

- **Use `--root-dir`, not `--base` in `lychee`:** Recent versions of `lychee` (0.23+ / `lychee-action@v2`) deprecated `--base` in favor of `--root-dir "$(pwd)/site"`.
- **Don't gate PRs on live external URLs:** Scientific publishers (DOI resolvers, AMS, Wiley, Elsevier) frequently return HTTP 403/429 to GitHub Actions IPs. Run `--offline` on PRs and full external checks on a scheduled workflow with `lychee.toml` exclusions.
- **No `mkdocs gh-deploy` in Zensical:** Use official GitHub Pages Actions (`actions/deploy-pages@v4`) instead of branch-pushing scripts, unless you specifically need multi-versioning via `mike`.
- **`uv` symlink mode failure:** If using `astral-sh/setup-uv` in CI, set `UV_LINK_MODE: copy` in job `env:` to avoid theme asset resolution errors.
- **Broken asset paths on project pages:** Missing the trailing slash or repo subpath in `site_url` breaks instant navigation and custom 404 pages on `<org>.github.io/<repo>/`.
