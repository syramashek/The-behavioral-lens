# The Behavioral Lens — December 2026 migration

This is the full eight-essay migration of Syra Mashek's published Canva blog. It uses a standard-library Python static-site generator and Pages CMS for editing.

- Netlify: build command `python3 build.py`, publish directory `dist`, configured in `netlify.toml`.
- Editor: sign in to https://app.pagescms.org with GitHub, open this repository, and edit articles and settings. Drafts do not enter the built output.
- See [START-HERE.txt](START-HERE.txt) for setup, editing, testing, search indexing, and migration notes.
- Run `python3 build.py` and `python3 tests/verify.py` for local checks.

The original academic PDF is preserved at `/assets/slave-marriage-original.pdf`, and the old `/links/` URL redirects to `/connect/`.
