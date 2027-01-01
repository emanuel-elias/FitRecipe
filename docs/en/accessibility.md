# Accessibility

The goal is [WCAG 2.2](https://www.w3.org/TR/WCAG22/) level AA on every screen, in both languages.

![Accessibility page, with size, contrast and animations](../_static/accessibility.webp)

## Settings on the site

Open **Accessibility** in the footer, or go straight to `/en/accessibility`. Your choices are kept on the device.

| Setting | Options |
|---|---|
| Size of everything on screen | Normal, large (115%) and extra large (130%) |
| Contrast | Normal and high. It also turns on by itself when the device asks for more contrast |
| Animations | Same as device, or off |

The light or dark theme follows the device.

## From the keyboard

| Key | What it does |
|---|---|
| Tab and Shift + Tab | Move through buttons, links and fields |
| Enter on the first Tab | Skips the menu and goes to the content |
| Space | Checks or unchecks a filter |
| Arrow keys | Change the calorie and macro limits |
| Esc | Closes dialogs |

## With a screen reader

- Every page has landmarks, headings in order and a declared language.
- After filtering, the reader announces how many recipes are left, and focus stays on the filter.
- Limits are read with their unit, such as "up to 500 kcal".
- The AI answer is announced when it is finished, not word by word.
- Protein, carbs and fat have a name and a number besides the color.

## What was tested

| Test | Result |
|---|---|
| [axe-core](https://github.com/dequelabs/axe-core) on 54 combinations of screen, width, theme and contrast | No violations |
| Keyboard navigation in search and filters | Passed |
| Widths from 320 to 1,280 pixels, in the three sizes | No sideways scrolling |

An automated test finds only part of the problems. The site still needs to be used with NVDA, TalkBack and VoiceOver, and reviewed by people with disabilities.
