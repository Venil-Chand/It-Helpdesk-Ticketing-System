# website/

Reserved for the project's GitHub Pages showcase: a static page that
presents the helpdesk and links to the source, the documentation and the
public demo. **Nothing here is built or published yet.**

This folder is separate from the application on purpose:

- The helpdesk never reads it. Flask serves only `templates/` and
  `static/`, and Caddy only forwards requests to Gunicorn.
- `docs/` stays the Markdown documentation. The showcase will be published
  from this folder by its own GitHub Actions workflow, so neither the
  documentation nor the application changes when the site does.
- The same rules as the public demo apply: static files only, fictional
  data only (for example the screenshots in `docs/screenshots/`), and no
  secrets.

See [PROJECT_STRUCTURE.md](../docs/PROJECT_STRUCTURE.md) for how the
repository is organised.
