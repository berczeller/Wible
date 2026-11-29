# Wible

![Blender](https://img.shields.io/badge/Blender-5.2%2B-7fd3ff?style=flat-square) ![Type](https://img.shields.io/badge/Blender-extension-ff8fa3?style=flat-square) ![Python](https://img.shields.io/badge/Python-3.13-c4a7ff?style=flat-square) ![Version](https://img.shields.io/badge/version-0.1.1-ffc36b?style=flat-square) ![License](https://img.shields.io/badge/license-GPL--3.0--or--later-6fd6a0?style=flat-square)

---

I wanted cables that hang like real ones without faking the sag with curve handles or setting up a cloth sim for every wire. Wible hangs a curve between points you click on surfaces or in the air and keeps it live until you're happy with it, so moving a point or changing the tension shows up right away.

## Features

- Catenary sag per span, with **Tension**, **Weight** and **Length** kept in sync.
- Live physics with **Stiffness** and **Damping**, independent of the timeline, draping over nearby objects or only over a chosen collection.
- **Snap Ends** and **View Plane** placement modes.
- Every point has a handle you move with Blender's own tools, and transforming the whole curve keeps its rope length.
- **Depth**, **Resolution**, **Radial Resolution** and **Fill Caps** for the tube.
- **Save as Curve** (polygons made at render time) or **Save as Mesh**, with UV islands for the side and caps, smooth or flat shading, and hard or beveled cap edges.
- Pick a slot on a trim plane and each curve's UVs fit it at your texel density, which also sets its thickness.
- A history bar per curve to step back and forward through your changes.
- Sidebar tab, plus the same UI as a popup on `Shift+Alt+X` that you can rebind in the add-on's preferences.

## Requirements

- Blender 5.2 or newer.

## Install

1. Download `Wible-0.1.1.zip` from [Releases](../../releases).
2. In Blender, open **Edit > Preferences > Get Extensions**, click the menu at the top right and pick **Install from Disk**.
3. Select the zip. Wible shows up in the 3D Viewport sidebar (`N`) under the **Wible** tab.

> [!NOTE]
> GitHub's automatic **Source code** archives are not installable extensions. Use the `Wible-0.1.1.zip` asset.

## Usage

1. Optional: select the objects you want to attach to and keep **Only Selected** on.
2. Click **Draw** in the Wible tab and place points in the viewport.
3. Adjust the new curve in the **Shape**, **Physics**, **Geometry** and **UVs** sections, or drag its point handles.
4. Click **Save as Mesh** or **Save as Curve**. **Edit Curve** reopens a saved one.

New curves go into a **Wible** collection.

| Key | Action |
|---|---|
| Left click | Place a point |
| Right click on a curve | Add a point to that curve |
| Right click elsewhere, `Enter` | Finish this curve and start the next |
| `Backspace`, `Ctrl+Z` | Remove the last point |
| `Esc` | Finish and leave the tool |
| Middle mouse, wheel, numpad, Alt navigation | Navigate as usual |

## Known limits

- Physics and collision cost grows with **Points** and with the number of nearby objects. In big scenes, set **Drape Over** to a small collection and keep **Only Selected** on while drawing.
- Lower **Resolution** or **Radial Resolution** before saving many curves as meshes. Every setting's tooltip notes its cost.

## Credits

**Author:** Tom Berczeller

- [Blender](https://www.blender.org) by the Blender Foundation and contributors.

## License

Released under the [GNU General Public License v3.0 or later](LICENSE) (GPL-3.0-or-later), © 2026 Tom Berczeller.
