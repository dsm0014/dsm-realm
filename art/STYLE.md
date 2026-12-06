# Art Style Bible

This document defines the fixed visual language for all art prompts. Every asset must adhere strictly to these guidelines to ensure consistency across the entire project.

---

## **Camera & Composition**
- **View Angle**: Top-down three-quarter perspective (45° angle from the vertical axis, 30° tilt from the horizontal plane).
- **Framing**: Tight crop, ensuring the subject occupies **70-80% of the frame** (avoid excessive negative space).
- **Depth**: Maintain a **consistent depth plane**—foreground, midground, and background elements must align with a **fixed vanishing point** (centered at 1/3 from the left edge).
- **Camera Height**: Subject’s eye level at **~1.5x the height of the average character** (e.g., if a character is 180cm tall, the camera is ~270cm above ground).

---

## **Color Palette**
All prompts must use **only** the following palette. No deviations are permitted unless explicitly approved in a future update.

| Name          | Hex Code   | Usage Notes                          |
|---------------|------------|---------------------------------------|
| **Primary**   | `#2A2A3A`  | Base shadows, darkest tones           |
| **Midtone**   | `#4A4A5A`  | Secondary shadows, muted details      |
| **Neutral**   | `#8A8A8A`  | Default midtones, primary surfaces   |
| **Highlight** | `#D4D4D4`  | Brightest areas, direct light        |
| **Accent**    | `#6B4F4F`  | Warm accents (e.g., metal, highlights) |
| **Contrast**  | `#F5E6A3`  | Limited use (e.g., focal points)     |

**Rule**: Accent colors (`#6B4F4F`, `#F5E6A3`) must never exceed **15% of the total palette usage** per asset.

---

## **Line Weight & Outlines**
- **Line Style**: **Hard, 1px outlines** with **0.5px anti-aliasing** (no soft edges).
- **Line Weight**:
  - **Foreground**: 2px (primary subject).
  - **Midground**: 1.5px (secondary objects).
  - **Background**: 1px (environmental elements).
- **Outline Color**:
  - **Default**: `#2A2A3A` (matches Primary).
  - **Accented Objects**: Use `#6B4F4F` (Accent) for outlines if the object is highlighted.
- **No Fill Overlaps**: Outlines must **never** overlap fills. Use a **0.2px buffer** between strokes and fills.

---

## **Lighting & Shading**
- **Light Direction**: **Top-left 45° angle** (45° from the vertical, 45° from the camera’s left edge).
- **Shadow Style**:
  - **Hard shadows** with **no gradient** (use only 2-3 steps: Primary `#2A2A3A`, Midtone `#4A4A5A`).
  - **No soft drops**—shadows must have **crisp edges**.
- **Highlight Placement**:
  - **Rim lighting** on the **top-right edge** of the subject (using `#D4D4D4`).
  - **Local highlights** on raised edges (e.g., shoulders, weapon edges) with `#F5E6A3`.
- **Ambient Light**: **No global illumination**—only direct light from the top-left source.

---

## **Scale & Proportions**
- **Character Scale**: **1:1.8 ratio** (height:width) for humanoid figures. Adjust proportions only for non-human subjects.
- **Environment Scale**: Background elements must **never** dwarf the subject. Use **1:3 ratio** (subject:background depth).
- **Consistent Sizing**: All assets must use the **same unit scale** (e.g., a "standard" character = 100 units tall). Provide scale references in prompts if needed.

---

## **Background Treatment**
- **Default Background**: **Flat gradient** from `#4A4A5A` (bottom) to `#2A2A3A` (top).
- **Environmental Layers**:
  - **Layer 1 (Foreground)**: 5% opacity `#8A8A8A` grid (subtle, 20x20px cells).
  - **Layer 2 (Midground)**: Optional **1-2 static objects** (e.g., ruins, platforms) in Midtone/Neutral.
  - **Layer 3 (Background)**: **No focal points**—use only the gradient unless specified otherwise.
- **Parallax Rule**: Background elements must **never** move independently of the camera. Use **fixed depth layers**.

---

## **Consistency Rules**
1. **View Angle Lock**: All assets must use the **exact same camera angle** (45°/30°/1.5x height). No exceptions.
2. **Palette Adherence**: Only the **defined colors** may be used. No custom hues unless pre-approved.
3. **Line Weight Uniformity**: Outlines and fills must follow the **strict px rules** above.
4. **Lighting Direction**: The **top-left 45° source** is mandatory. No dynamic lighting.
5. **Proportional Integrity**: Characters/objects must scale **relative to the 1:1.8 or 1:3 ratios**.
6. **Background Minimalism**: Avoid complex backgrounds unless the prompt explicitly requires them.

---

## **Open Items**
The following parts of the original brief were **not confirmed** and require clarification:
- **Primary subject material rules** (e.g., metal vs. fabric shading differences).
- **Animation-specific adjustments** (if applicable, e.g., motion blur, frame transitions).
- **Exceptions for non-humanoid subjects** (e.g., creatures, vehicles).
- **Use of Accent colors** beyond the 15% limit (e.g., for thematic assets).

---
**Last Updated**: 2026-12-06
**Owner**: [Swarm Art Team]
