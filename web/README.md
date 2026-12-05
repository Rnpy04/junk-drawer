# My Tools Web

The GitHub Pages application lives in this directory. It is dependency-free,
static HTML, CSS, and JavaScript so the browser can process text and files
locally without uploading them to a server.

## Available browser tools

- Persian Calendar
- Text Toolkit and line-by-line text comparison
- Data Lab for small CSV and JSON files
- Image Studio for resize and format conversion
- Developer Tools for password generation, UUIDs, Base64, and SHA-256
- Code Counter
- Clipboard Helper
- File Helper
- JSON Studio for validation, formatting, minification, and local download
- Unit Converter for common length, mass, and temperature conversions

## Languages

Use the language button in the page header to switch the interface between
English and Persian. The selection is saved locally in the browser.

## Local development

Open `index.html` in a modern browser, or serve this folder with any static
file server. Clipboard features require a secure context such as GitHub Pages
or `localhost`.

## Publishing

The GitHub Actions workflow in `.github/workflows/deploy-pages.yml` deploys the
contents of this directory to GitHub Pages after a push to `main`. In the
repository settings, choose **GitHub Actions** as the Pages source.
