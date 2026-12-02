<p align="center"><img src="docs/banner.svg" width="100%" alt="Reflow Lab. One lesson. Any window. A wide lesson grid becomes a narrow stack."></p>

<p align="center">
  <a href="#design"><strong>HTML + CSS</strong></a> ·
  <a href="#verification"><strong>7 VIEWPORTS / 2 ENGINES</strong></a> ·
  <a href="#run-locally"><strong>NO BUILD</strong></a>
</p>

**Reflow Lab** is a one-page prototype of an online course lesson. Resize the window and watch the resource column move below the transcript. The page keeps the same navigation and reading order, the video keeps its 16:9 frame, and the opening illustration switches to a composition designed for smaller screens.

[See the layout](#layout-tour) · [Run locally](#run-locally) · [Design decisions](#design) · [Verification](#verification) · [Push and publish](#push-and-publish)

## Layout tour

[![Desktop homepage showing the title and the illustrated wide and narrow lesson layouts](docs/cover.webp)](docs/cover.webp)

<table>
  <thead><tr><th>Wide · 1,440 CSS px</th><th>Narrow · 390 CSS px</th></tr></thead>
  <tbody><tr>
    <td valign="top"><a href="docs/lecture-wide.webp"><img src="docs/lecture-wide.webp" width="645" alt="The lecture and transcript occupy the wider column, with a lesson map to their right."></a></td>
    <td valign="top"><a href="docs/lecture-narrow.webp"><img src="docs/lecture-narrow.webp" width="255" alt="The phone viewport shows a single column: lecture player, transcript, then lesson map."></a></td>
  </tr></tbody>
</table>

These are browser captures of the shipped page. The demo clip is original, silent, and 15 seconds long. The text below the player describes all three scenes, so the clip isn't necessary to follow the lesson.

## Run locally

Open [`index.html`](index.html) in a browser from the extracted project folder. Assets are local, and the site has no runtime dependencies or accounts. For an HTTP preview, run this in the project folder and open <http://127.0.0.1:8000/>:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Windows users can use `py` in place of `python3`. Try the **Read the transcript** link first, then resize near **896 CSS px** at the default browser font size and return to **Lecture**. In DevTools, use a fresh page load at each width to compare the selected image files.

## Design

```mermaid
flowchart LR
    V["Available viewport"] -->|"Below 56rem"| S["Single track: lecture → transcript → lesson map"]
    V -->|"56rem and up"| W["Fluid tracks: lesson × 2, map × 1"]
    V --> P["Picture: compact or wide composition"]
    P --> C["srcset + sizes: choose a width candidate"]
    S --> M["Native 16:9 video + independent text"]
    W --> M
```

| Decision | Implementation | Why it matters |
| :--- | :--- | :--- |
| Mobile-first viewport | `width=device-width, initial-scale=1`; wrapping navigation; `@media (min-width: 56rem)` for the lecture split | Same links on both layouts. Browser zoom remains available. |
| Fluid text and video | `minmax(0, 2fr)` and `minmax(0, 1fr)` after the breakpoint; article comes before lesson map in the DOM; `68ch` reading cap | Columns can shrink, while the reading and focus sequence stays stable. |
| Playback on demand | Native `<video>` with no autoplay, a local poster, and `preload="none"`; VP9/WebM with H.264/MP4 fallback | No clip was requested on first render in the measured runs. The transcript doesn't depend on playback. |
| Responsive illustration | `<picture>` changes composition below `34rem`; `srcset` and `sizes` offer files for each slot; matching width/height ratios reserve space | CSS scales the displayed box; HTML gives the browser alternatives for the actual download. |

**Change the lesson breakpoint?** Update the hero `sizes` rule in [`index.html`](index.html) alongside the breakpoint and gutter in [`styles.css`](styles.css). The candidate widths in `srcset` must match the actual files. Keep the transcript available when replacing the clip; add synchronized captions for spoken media.

<details>
<summary><strong>Project layout</strong></summary>

```text
Reflow-Lab/
├── index.html                 # Lesson, native video, transcript, and practice
├── styles.css                 # Design tokens and mobile-first layouts
├── assets/                    # Original illustration and clip, plus local fonts
├── docs/                      # Banner, browser captures, and verification JSON
├── tests/                     # Static checker and browser regressions
└── .github/workflows/         # Read-only GitHub Actions checks
```

</details>

## Verification

| Test | Result |
| :--- | :--- |
| HTML conformance | [Nu Html Checker](docs/html-validation.json) returned no errors or warnings. |
| Layout and aspect ratio | Chromium and Firefox passed at **320, 390, 768, 895, 896, 1,024, and 1,440 CSS px**. Tests include the split boundary, open code examples, and no horizontal overflow. |
| Image download | Both engines selected the **400w compact** file at 320 px/1×, **800w compact** at 390 px/2×, and **640w wide** at 1,440 px/1×. These are observations, not browser guarantees. |
| Lesson access | Keyboard skip link, transcript jump, and code disclosures passed. The local file's transcript also worked offline with JavaScript disabled. |
| Video | 15-second clip played and paused at 390 and 1,440 CSS px in both engines. Both packaged formats decoded locally. |

The [browser report](docs/browser-verification.json) records the selected assets and measured player widths. The sampled axe-core checks returned no automated violations, with manual-review items reported for glyph contrast and the silent video. These are targeted tests, not a full accessibility or physical-device audit.

<details>
<summary><strong>Reproduce the tests</strong></summary>

Use Python 3.10 or newer. The static check uses only the standard library. Playwright is a test dependency, not part of the served page.

```sh
python3 tests/check_site.py
python3 -m pip install -r tests/requirements.txt
python3 -m playwright install chromium firefox
python3 tests/check_browser.py --browser chromium --browser firefox
```

On Linux, Playwright may also need browser dependencies (`python3 -m playwright install-deps chromium firefox`). Add `--screenshots ./captures` and `--json ./results.json` to write evidence locally. The [Actions workflow](.github/workflows/checks.yml) runs the static and Chromium checks after the repository is pushed; it does not deploy the site.

</details>

## Push and publish

Use **only this project folder**. The course discussion and classmates' posts do not belong in the demo repository. Create an empty GitHub repository first and authenticate Git through your normal GitHub sign-in method. From the extracted `Reflow-Lab/` folder:

```sh
git init -b main
git add .
git commit -m "Build responsive Reflow Lab lesson demo"
git remote add origin https://github.com/YOUR-ACCOUNT/reflow-lab.git
git push -u origin main
```

Replace `YOUR-ACCOUNT/reflow-lab` with your repository path. If you want a live site and your repository supports Pages, choose **Settings → Pages → Deploy from a branch → `main` / `(root)`**. The bundled `.nojekyll` allows the static files to be served as-is. After publishing, open the generated URL, play the clip, and test the `#transcript` jump. See [GitHub's Pages documentation](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site). No repository URL or public deployment is assumed here.

## References and assets

- Coulson et al., *The HTML and CSS Workshop*, [Chapter 6: Responsive Web Design and Media Queries](https://www.packtpub.com/en-us/product/the-html-and-css-workshop-9781838824532).
- McGrath, *HTML in easy steps* (9th ed.), [Incorporate Media Content](https://ineasysteps.com/products-page/html-in-easy-steps-9th-edition/).
- MDN, [Basic concepts of grid layout](https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Grid_layout/Basic_concepts) and [Using responsive images in HTML](https://developer.mozilla.org/en-US/docs/Web/HTML/Guides/Responsive_images).
- W3C, [WCAG 2.2: Reflow](https://www.w3.org/TR/WCAG22/#reflow).

The diagram, clip, banner, and source are original to this demo. The bundled DM Sans font is distributed under its [SIL Open Font License](assets/dmsans-OFL.txt). Browser screenshots were captured from the shipping source.
