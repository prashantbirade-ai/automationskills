# Bug Severity Classification Guide

## Severity Levels

### 🔴 Critical
**Definition:** The issue breaks the user experience, makes content unreadable, or represents a major brand/trust failure. Requires immediate fix before launch.

**Criteria (any one qualifies):**
- Key content is completely missing (hero headline, CTA button, navigation)
- Layout is broken (elements overlapping, content falling outside the viewport)
- Text is unreadable (wrong contrast, white text on white background)
- Completely wrong brand color on primary elements
- Page section is entirely absent
- Interactive element (button, link, form) is missing or non-functional

**Examples:**
| Issue | Why Critical |
|---|---|
| CTA button is missing from hero section | Users cannot convert |
| Navigation links are invisible (white on white) | Users cannot navigate |
| Entire pricing section absent | Core business content missing |
| Hero background is black when it should be white | Completely breaks visual design |
| Form submit button missing | Breaks core user flow |

---

### 🟠 Major
**Definition:** The issue is clearly visible and deviates noticeably from the design, affecting quality and user perception. Should be fixed before launch.

**Criteria (any one qualifies):**
- Wrong font family (e.g. serif used instead of sans-serif)
- Font size off by more than 4px on key headings
- Spacing/padding off by more than 20px
- Wrong button style (background color, border-radius significantly different)
- Misaligned sections (e.g. text block not centered when design shows centered)
- Wrong image (different image used, not a placeholder)
- Component in wrong position on page
- Missing secondary element that affects design quality (icon, decorative element, badge)

**Examples:**
| Issue | Why Major |
|---|---|
| H1 uses Georgia instead of Inter | Obvious brand inconsistency |
| CTA button is green instead of blue (#0066FF vs #22C55E) | Wrong brand color on key element |
| Hero section padding is 20px instead of 80px | Page feels cramped, clearly wrong |
| Card grid is 2 columns instead of 3 | Structural layout difference |
| Footer logo is missing | Brand credibility impact |

---

### 🟡 Minor
**Definition:** Small difference that a careful reviewer would notice, but doesn't break the experience. Fix in a polish pass.

**Criteria:**
- Spacing/padding off by 4–20px
- Font size off by 1–4px on body text
- Subtle color variation (within ±10 hex units per channel)
- Icon slightly wrong size (within 20%)
- Small alignment difference (2–8px)
- Capitalisation difference (e.g. "Get Started" vs "Get started")
- Slightly different line-height

**Examples:**
| Issue | Why Minor |
|---|---|
| Section padding is 76px instead of 80px | Barely noticeable |
| Body text is 15px instead of 16px | Very subtle difference |
| Icon is 22px instead of 24px | Small size difference |
| "Sign Up" vs "Sign up" | Capitalisation only |
| Line-height is 1.4 instead of 1.5 | Subtle text density difference |

---

## Quick Classification Guide

```
Is the user blocked from completing a key task?          → Critical
Is content completely missing or unreadable?             → Critical
Is the layout broken or overlapping?                     → Critical

Does the page look clearly wrong to a non-designer?      → Major
Is the wrong font or color family being used?            → Major
Is spacing off by more than 20px?                        → Major

Would a non-designer need it pointed out?                → Minor
Is the difference less than 20px / a few pixels?         → Minor
Is it a capitalisation or subtle shade difference?       → Minor
```

---

## Business Impact Matrix

| Severity | Fix by | Who to notify | Impact |
|---|---|---|---|
| Critical | Before any testing | Dev lead + Design lead + PM | Blocks launch |
| Major | Before UAT | Dev lead + Design lead | Affects quality sign-off |
| Minor | Before launch (if time allows) | Dev team | Polish pass |

---

## Special Cases

| Scenario | Severity |
|---|---|
| Missing alt text on images | Minor (accessibility) |
| Wrong favicon | Minor |
| Placeholder text ("Lorem ipsum") visible | Critical if in key content area, Major otherwise |
| Social media icons missing | Major |
| Copyright year wrong | Minor |
| Loading spinner visible in screenshot | Not a bug — note as "Dynamic content, verify manually" |
| Scrollbar affecting layout | Minor |
| Font not loaded, fallback showing | Major (report as "Font: Web font not loading, fallback font displayed") |
