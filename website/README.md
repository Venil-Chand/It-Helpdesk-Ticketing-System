# website/

The project website: one static page that presents the IT Helpdesk, with
an in-browser simulation of its three roles. GitHub Pages serves it at
`https://venil-chand.github.io/it-helpdesk-ticketing-system/` once Pages is
switched on (see [Publishing](#publishing)).

The website is separate from the application on purpose:

- The helpdesk never reads this folder. Flask serves only `templates/` and
  `static/`, and Caddy only forwards requests to Gunicorn.
- `docs/` stays the Markdown documentation. Only `website/public/` is
  published, by its own workflow, so the documentation and the application
  do not change when the website does.
- The website cannot reach the helpdesk. The showcase is a simulation
  written in JavaScript: it has no server, sends nothing anywhere, and
  forgets everything when the page is reloaded.

## What is here

```text
website/
├── public/                 Published as it is: everything in here is public
│   ├── index.html          The page
│   ├── 404.html            Shown by GitHub Pages for any missing address
│   └── assets/
│       ├── css/site.css    All styles, with the light and dark colour tokens
│       ├── js/theme.js     Applies the saved theme before the page is drawn
│       ├── js/site.js      Menu, theme switch, hero clock, screenshot tabs
│       ├── js/showcase.js  The simulation (fictional data, the application's rules)
│       ├── fonts/          Atkinson Hyperlegible Next and Mono, with their licences
│       └── img/            Screenshots (WebP), share image, icons
└── tools/                  Never published
    ├── preview.py          Serve public/ locally the way GitHub Pages does
    ├── check_site.py       The checks that run before anything is published
    ├── stamp_assets.py     Give stylesheet and script links their ?v= version
    ├── test_check_site.py  Tests for those checks
    ├── test_site_browser.py  Browser tests (Playwright, headless Chromium)
    ├── optimize_images.py  Make the WebP screenshots from docs/screenshots/
    ├── make_social_card.py Render the share image and the home-screen icon
    └── social-card.html, apple-touch-icon.html  Their templates
```

There is no build step and no framework: the files in `public/` are the
website.

## Preview it on your own computer

From the repository folder, with the project's virtual environment (any
Python 3 works, because only the standard library is used):

```bash
python3 website/tools/preview.py
```

Open <http://127.0.0.1:8000/it-helpdesk-ticketing-system/>. The preview
uses the same path as GitHub Pages and shows `404.html` for missing
addresses, so links behave as they will online. It listens on `127.0.0.1`
only. Stop it with Ctrl+C. In VS Code, run the task **Website: preview**;
VS Code forwards the port from WSL to your Windows browser.

## Check it before you commit

```bash
python3 website/tools/check_site.py                                          # what will be published
python3 -m unittest discover -s website/tools -p "test_check_site.py"        # the checker's own tests
python3 -m unittest discover -s website/tools -p "test_site_browser.py"     # browser tests
```

The browser tests need Playwright and Chromium, the same as the
application's browser tests (`pip install -r e2e/requirements.txt` and
`python -m playwright install --with-deps --only-shell chromium`). The
VS Code tasks **Website: check what will be published** and **Tests:
website in the browser** run the same commands.

`check_site.py` fails if `public/` contains anything that should not be
published or that would be broken:

- a file type other than HTML, CSS, JavaScript, SVG, PNG, WebP, JPEG,
  WOFF2 and text; a hidden file; a file no page uses; a file over 400 KiB
- something that looks like a secret or private key, a path from a
  developer's computer, an email address outside `example.com/.org/.net`,
  or an IP address outside the documentation ranges
- a page without a language, title, description or Content Security
  Policy; more than one `h1` or a skipped heading level; an image without
  alt text or dimensions; an inline script, style or event handler
- a broken link, image, stylesheet or `#anchor`; a link outside the
  folder; a root-relative link (it would break under
  `/it-helpdesk-ticketing-system/`); `http:`; a host other than
  `github.com` and the site itself
- a script that makes network requests, uses `eval` or inserts HTML

The browser tests load the page at seven widths from 320 to 1440 pixels
and check:

- **Nothing breaks:** no sideways scrolling, every image loads, no console
  errors, and no request leaves the site.
- **Keyboard and preferences:** the menu, the skip link, visible focus, the
  theme switch and the system dark mode, and reduced motion.
- **The page's own features:** the hero clock and its pause button, the
  screenshot tabs, the "Get it" links, the AI-assistance note in the footer
  and the 404 page.
- **Without JavaScript:** the page is still readable.
- **The showcase:** a ticket's whole journey across the three roles.
  Typed text is shown as text, never run as HTML.

## Update it

**Text.** Edit `public/index.html`. Keep the rules below. The page is a
product page for visitors: what the helpdesk does, the showcase, the
screenshots and where to get it. Technical detail belongs in the
documentation, not here. When a new version is released, update the
hero's facts list, the "Download version" link in **Get it**, and
`"version"` in the structured data at the top of the page.

**Styles and scripts.** After changing any file in `public/assets/css/`
or `public/assets/js/`, run:

```bash
python3 website/tools/stamp_assets.py
```

Each stylesheet and script link carries `?v=` and the first 10 hex
digits of the file's SHA-256 hash. GitHub Pages lets browsers keep files
for 10 minutes, so without it a returning visitor can get the new page
with the old stylesheet, and the layout breaks until the cache expires.
A new version gives the file a new address, which the browser has never
cached. `check_site.py` refuses a link whose version does not match its
file, so the workflow will not publish a page that was not stamped.

**Screenshots.** The page shows six of the eight screenshots in
`docs/screenshots/`. After those change, regenerate the WebP files (this
needs Pillow, which only this tool uses):

```bash
uv run --with pillow python website/tools/optimize_images.py
```

**Share image and icon.** After changing the templates, the fonts or the
technician screenshot:

```bash
python website/tools/make_social_card.py
```

**The showcase.** Its fictional people and tickets are those of the
application's public demo (`helpdesk/demo_data.py`), and it copies the
application's rules: the SLA targets (`sla.py`), what counts as a first
response, who can be assigned, and who is notified with which message
(`notifications/`). If those rules change, change `showcase.js` to match.

### Rules for everything in `public/`

- Static files only. The page makes no request to any other site: no CDN,
  no web fonts from elsewhere, no analytics, no embeds.
- Relative links only (`assets/...`, `#get-it`), except in `404.html`,
  which GitHub Pages serves at any depth and therefore starts every link
  with `/it-helpdesk-ticketing-system/`.
- No inline `<script>`, `<style>` or `style=""`: the page's Content
  Security Policy blocks them. Put styles in `site.css` and behaviour in
  the scripts. The structured data block (`application/ld+json`) is the
  only inline script, and it is data, not code.
- Insert text with `textContent`, never `innerHTML`.
- Fictional data only. People, tickets and addresses come from the demo
  data; email addresses use `example.com`, IP addresses the documentation
  ranges.
- Colours come from the tokens at the top of `site.css`. Each token is
  defined for both themes, and text keeps a contrast of at least 4.5:1
  in both themes.

## Publishing

`.github/workflows/pages.yml` does the publishing:

- **On a pull request** that touches `website/` or the workflow, it runs
  the checks and the browser tests. Nothing is published.
- **On a push to `main`** (or a manual run on `main`), it runs the same
  checks. If they pass, it uploads only `website/public` and deploys it
  through the `github-pages` environment. Only the deploy job may write to
  Pages, and it cannot change the repository.

Switching GitHub Pages on is a one-time repository setting, done by the
repository owner:

1. On GitHub, open **Settings > Pages**.
2. Under **Build and deployment > Source**, choose **GitHub Actions**.
   Nothing is published by this alone. GitHub creates the `github-pages`
   environment, which accepts deployments from `main` only.
3. Publish: merge a change under `website/` into `main`, or run the
   workflow from **Actions > Website (GitHub Pages) > Run workflow** on
   `main`.
4. Open the address shown in the deploy job, and check it from a device
   outside your own network.

The site address is
`https://venil-chand.github.io/it-helpdesk-ticketing-system/`. GitHub
Pages builds it from the repository's exact name, and the path is
case-sensitive: the same name with different capital letters is a
different address, and it does not exist. The page's canonical link, share image
(`og:image`) and structured data use the address, and `404.html` starts
its links with the path. If the repository is renamed or gets a custom
domain, update those, `BASE_PATH` in `tools/check_site.py` and `BASE` in
`tools/preview.py`. The workflow gives the checker the repository's
name, so a path that no longer matches fails the check before anything
is published.

To take the site down, choose **Unpublish site** under **Settings > Pages**.
