# Contributing to TITUS

Start with the behavior you want to change. Add the smallest failing test using disposable files and generated test data.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,browser]"
make lint
make test
make native
```

The interpreter and compiler share `titus/syntax.py` and `titus/sql.py`. Keep changes there when the rules apply to both. The compiler packages C units from `titus/native/`. Native tests require SQLite and OpenSSL 3.5+ development files. Use `make sanitize` on Linux. See [the manual](MANUAL.md) for differences between the engines.

For changes to the demo, install Node.js 22+ and Chromium with `python -m playwright install chromium`. Run `make browser`. The generated `site/` is disposable. Edit `playground/` and commit its lockfile when changing dependencies.

Before submitting, run `make package`, update examples and describe the observed outputs. Discuss security reports through [SECURITY.md](SECURITY.md). Keep private files and generated keys out of commits.
