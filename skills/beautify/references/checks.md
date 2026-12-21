# Check an interface change

Pick the rows that could change the user's result. For a small fix, one before-and-after check plus a nearby control can be enough.

## Preserve the task

Start with a populated example. Trace one item through the screens that share it. For each affected capability, fill in a row like these before moving controls.

| Existing action | Proposed location | Check |
|---|---|---|
| Filter reports by tag and sort by date | List toolbar and compact menu | Set both, open a report and go back. The query and order survive. |
| Select all matching reports | Selection bar | Compare selected count with the full match count across pages. Clear selection and check that hidden items stay untouched. |
| Edit sharing permissions | Report settings | An owner can still edit. A viewer cannot gain access through a shortcut. |

Distinguish a page, all matches and the entire collection. Label the scope and count before a bulk action. Test with disposable records. Confirm the resulting records, including one outside the selection. Check what happens when the user changes a filter mid-selection.

## Design the change

Start with the product's best existing screen. Compare its heading size, line length, spacing, active navigation and primary action with the problem screen. Decide what the eye should find first and which controls can wait. Try grouping related content with alignment and space before adding cards, borders or accent strips. Keep labels and controls legible at the density the task requires.

For a new direction, show a representative feature with real-length labels, a crowded state and a narrow layout. Let the user try the critical interaction when the mockup tool supports it. Record the chosen direction and the reason for rejecting alternatives. Apply that decision to shared components and check the other places they appear.

When comparing products, state the task and scoring rule first. For example, compare whether a user can tell which records a bulk action affects before applying it. Rate scope as clear when the toolbar shows which records and how many. Mark it harder to find if it takes opening a menu. Leave an untested product unrated. Compare one task at a time. List missing evidence instead of calculating a total across different tasks.

## Inspect the rendered result

- **Hierarchy.** Compare headings, primary actions, spacing and alignment across sibling screens. Check whether a repeated icon or label suggests an action that does not exist. Keep visible guidance near the input, such as a separator for multiple tags.
- **Meaning.** A category marker and an unread indicator need distinct shapes or labels. A selection control should still announce its role and checked or mixed state. Preserve native semantics when restyling it.
- **Themes.** Check every affected theme and the actual backgrounds under text, borders, focus rings and toggles. Measure the final colors after blending transparent layers. Inspect rest, hover, focus, selected and off states separately. A readable label can sit on an invisible switch.
- **Contrast.** For web interfaces, use the applicable [Web Content Accessibility Guidelines (WCAG) 2.2](https://www.w3.org/TR/WCAG22/#contrast-minimum). At [Level `AA`](https://www.w3.org/TR/WCAG22/#cc1), ordinary text needs 4.5:1 and large text needs 3:1. Check [essential visual information for controls and states](https://www.w3.org/TR/WCAG22/#non-text-contrast) against adjacent colors at 3:1. Compare unrounded ratios. Do not apply that threshold to decoration.
- **Navigation.** Try keyboard-only operation, visible focus, opening and dismissing menus, focus return and the Back action. Check touch on a narrow screen, zoom and long labels. Check that overlays leave the current task reachable.
- **States.** Try loading, no results, errors and recovery. Check long data, overflow, missing labels and unexpected placeholder text. For Retry, delay the response and verify the expected records return before leaving the screen. A registered click proves only that the control responded. Reopen or reload when a choice should persist.

## Record the result

Compare the same task before and after. Name the theme, viewport, input method and test data. Report the observed difference, for example a selection that now takes two actions instead of four. Distinguish fewer actions from a measured speed improvement. For a broad change, include a real integration run when available. Reset the fixture between tests so one bulk action cannot change the next test's starting state.
