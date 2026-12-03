# Chaekgalpi Tools – EPUB Font Unlock

[한국어](README.md) · [中文](README.zh-CN.md) · [日本語](README.ja.md)

Removes hard-coded fonts, font sizes and line spacing from EPUB files so the font settings on your e-reader actually apply. Not a single character of the book's text is changed. No server (the new-version check is the one exception, and it can be turned off), no install, the original file is never modified.

> **DRM-protected EPUBs are not processed.** Most books bought from a store are. This tool neither removes nor works around DRM; it reports the file and skips it. Font **obfuscation**, which Sigil and InDesign apply when they embed a font, is not DRM, so those books are processed.

![Before and after](assets/before_after.png)

The same reader setting (Malgun Gothic, 21px, line spacing 2.0) applied to both sides. On the left the book's own CSS wins and the setting does nothing; on the right it gets through. The heading stays proportionally larger than the body text in both. Rendered from `samples/sample_epub2.epub` actually run through the tool; rebuild it with `python docs/make_before_after.py`.

## Download

- **Executable**: grab `epub-font-unlock.exe` from [Releases](https://github.com/microhan1/epub-font-unlock/releases) and double-click it. No installation.
- **From source**:

```bash
pip install -r requirements.txt
python main.py
```
- **Building the exe**: `build.bat` runs PyInstaller with `--onefile --windowed --splash assets/splash.png` and writes `dist\epub-font-unlock.exe`. The picture shown while it starts is `assets/splash.png` (redrawn with `python docs/make_splash.py`).

## Usage

1. Drop EPUB files or a folder onto the window.
2. **Analysis** shows what is pinned down first, like "3 fixed fonts, 12 absolute sizes, 4 absolute line heights".
3. Check what to release and press **Run**. `<name>_unlocked.epub` appears beside the original.

Font, size and line height are ticked by default. Margin cleanup and removing embedded font files are not.

```bash
python main.py book.epub --font --size --line-height
python main.py my-books --analyze-only
python main.py book.epub --font --size --line-height --margin --remove-font-files
```

`python main.py --help` prints the options in your OS language (한국어 · English · 中文 · 日本語).

## What is removed

| Item | Removed | Kept |
|---|---|---|
| Font | `font-family` | Embedded font files and `@font-face` (optional removal) |
| Font size | Absolute `font-size` in px, pt, cm and the like | Relative values: `em`, `%`, `rem`, `larger` |
| Line height | Absolute `line-height` | Unitless numbers, `%`, `em` |
| Margins (optional) | Absolute `margin`/`padding` on `p` and `div` | `0`, relative values, `auto` (centring), table and figure spacing |

A heading staying larger than the body text is a relative promise, and it survives. The same rules apply to CSS files, to `<style>` blocks inside XHTML, and to `style="..."` attributes on tags.

## Checking for a new version

To see whether a newer version exists, the program sends only its name and version to the chaekgalpi server (chaekgalpi.co.kr) when it starts. No file is sent, it asks at most once a day, and you can turn it off in the settings.

If there is a newer version, a single line appears at the bottom of the window. Untick "Check for updates" at the top of the window to stop it asking; the command line never asks.

## What it does not do

- It does not change the body text.
- It does not open DRM-protected EPUBs. It reports them and moves on. A `META-INF/encryption.xml` is treated as not-DRM only when everything listed in it is font obfuscation; one other kind of entry, or a file that cannot be read, and the book counts as DRM and is skipped.
- It does not convert between EPUB 2 and EPUB 3, or restructure the book.
- It does not touch the cover, the table of contents (NCX or nav), or the metadata (OPF). The one exception: when you remove embedded font files, the OPF manifest items and the `encryption.xml` entries pointing at those files go too, because an entry for a missing file fails epubcheck.
- It does not download or replace a new version automatically.

## Series

- Chaekgalpi Tools: [Scan PDF Cleanup](https://github.com/microhan1/scan-pdf-cleanup) · [Margin Crop](https://github.com/microhan1/TrimPDF) · [Two-page Split](https://github.com/microhan1/scan-pdf-split)
- [Chaekgalpi Library](https://chaekgalpi.co.kr/en/tools/epubfont?utm_source=github&utm_medium=referral&utm_campaign=tool_cta&utm_content=epubfont) — a web service for logging the books you read and writing reviews (tools page in English; the reading-log service itself is in Korean)

## Feedback

Tell us what's broken, awkward or missing with **Send feedback** at the top of the window, or on the [feedback page](https://chaekgalpi.co.kr/en/tools/epubfont#feedback) — no sign-in needed. Send feedback only opens that page in your browser; the program itself sends nothing. GitHub [Issues](https://github.com/microhan1/epub-font-unlock/issues) are welcome as before.

## License

MIT. See [LICENSE](LICENSE).

The released exe also bundles third-party components such as Python and Tcl/Tk. They and their full license texts are listed in [THIRD_PARTY_LICENSES.txt](THIRD_PARTY_LICENSES.txt).
