# CSS_2 — Field Notes

A responsive learning-studio landing page built with HTML and one external CSS file. Its learning cards link to Python, PostgreSQL, and MDN documentation. The chart is a decorative illustration of learning progress, not measured data.

## Open the project

Open `index.html` in a browser. No build step, package installation, or server is required. Internet access loads the Google Fonts and opens the linked learning resources; the layout works offline with fallback fonts.

## Rubric coverage

| Criterion | Implementation |
| --- | --- |
| External stylesheet | `index.html` links to `styles.css`. All styling is in that file; there are no inline styles or HTML style blocks. |
| Visual appeal | `body` uses `background-color`; `.visual-panel` uses gradient `background-image`, `box-shadow`, and `border-radius`; `h1` uses `text-shadow`. CSS gradients are generated background images and require no image download. |
| Mobile, tablet, and desktop | Explicit media queries cover mobile up to 599px, tablet from 600px through 1023px, and desktop from 1024px. Cards change from one to two to three columns. |
| Selectors | Class selector: `.learning-card`; descendant selector: `.learning-card h3`; ID selector: `#hero`. |
| Spacing and centering | `.container` uses `margin: 0 auto` for horizontal centering. `#hero` has vertical padding; `.learning-card` has internal padding; `.studio > p:not(.eyebrow)` uses margins to center its constrained text. |
| External typography | `styles.css` imports DM Sans and Manrope from Google Fonts, with local sans-serif fallbacks. |

## Accessibility and behavior

- Semantic header, navigation, main, sections, articles, and footer.
- Keyboard skip link and visible focus indicators.
- Viewport metadata and responsive layouts.
- Reduced-motion preference disables smooth scrolling and card movement.
- Navigation and call-to-action links lead to actual sections or learning resources.

## Files

- `index.html`: page content and semantic structure.
- `styles.css`: typography, colors, visual illustration, layout, and breakpoints.
- `README.md`: setup and rubric mapping.
