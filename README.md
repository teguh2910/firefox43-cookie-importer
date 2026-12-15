# Firefox 43 Cookie Importer

Import Netscape-format `cookies.txt` files directly into legacy Firefox (including **43.0.1**) `cookies.sqlite` databases.

## Usage

1. **Close Firefox completely** before running the script.
2. Run:

```bash
python3 import_cookies_ff43.py /path/to/cookies.txt
```

Or specify a custom Firefox profile folder / `cookies.sqlite` path:

```bash
python3 import_cookies_ff43.py /path/to/cookies.txt /path/to/profile_or_cookies.sqlite
```

A backup (`cookies.sqlite.bak`) is created automatically before modifying the database.
