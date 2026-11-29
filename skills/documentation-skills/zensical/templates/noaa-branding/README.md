# NOAA / NWS OMD branding template

Use for OMD documentation when this branding is requested or mandated by repository policy. Preserve an existing approved design when it differs. The two PNGs were cropped from the NOAA/NWS image supplied with the branding request; replace them with approved official originals when available. Do not substitute approximations or imply that a blocked download succeeded.

1. Copy `main.html` to `overrides/main.html`, `extra.css` to `docs/assets/stylesheets/extra.css`, and `assets/images/` to `docs/assets/images/`. Merge with existing overrides or CSS rather than overwrite them.
2. Add `extra_css = ["assets/stylesheets/extra.css"]` under `[project]` and `custom_dir = "overrides"` under `[project.theme]`, preserving existing entries.
3. Build with `zensical build --strict`. In a browser verify the landing page has the hero above the navigation and no slim bar; each inner page has the slim bar above the navigation and no hero. Check both logos load and remain visible at desktop and mobile widths. Test direct page loads and navigation between home and inner pages, including instant navigation if enabled.
4. Include `overrides/**` and `docs/assets/**` in documentation CI path filters so banner changes trigger a build.
5. The template targets the Zensical MiniJinja `page.url` values observed in 0.1.4. Confirm home and subpage output against the installed version; a clean build alone cannot verify this conditional. If URLs or theme blocks differ, adapt the conditional or override to that version.

The banner is repository-neutral: the theme navigation already supplies the site name. The asset files are raster crops with white backgrounds, not official source SVG files. Respect applicable agency logo permissions and repository policy.
