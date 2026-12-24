# Tests

Run from this folder against a local build (`python -m http.server 8771` in the repo root). The first argument is the path to the file holding the trip key; the key is never put in a URL.

- `python map3d-test.py <key-file> http://localhost:8771/` : 3D map at iPad and phone size. Opens a real browser window, because headless Chromium cannot render the map.
- `python regress.py <key-file>` : every tab of the live site and of the local build must show the same text, apart from the buttons listed in `ADDED`.
