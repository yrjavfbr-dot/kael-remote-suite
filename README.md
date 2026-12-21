# Kael Web Control

A static, browser-only device-dashboard simulation designed for GitHub Pages.

## What it is
- Responsive dark control-panel interface.
- Simulated device inventory with add/search/filter-style navigation.
- Local activity log and configurable dashboard preferences.
- Demo data stored only in the visitor's browser using localStorage.
- Automatic GitHub Pages deployment workflow.

## GitHub Pages deployment
1. Open the repository's **Settings → Pages**.
2. Under **Build and deployment**, choose **GitHub Actions** as the source.
3. The workflow in `.github/workflows/pages.yml` deploys the static site whenever you push to `main`.
4. Open the Pages URL shown in Settings → Pages after the workflow succeeds.

The website entry point is `index.html`; assets are in `assets/`.

## Important limitation
GitHub Pages serves static files only. This project is a visual and interactive demo, not a real remote-access tool. It cannot install agents, connect to devices, execute commands, capture screens, or control another computer. Device cards and events are simulated locally in the browser.

The earlier Python prototype files remain in the repository for reference, but they are not used by the GitHub Pages site.
