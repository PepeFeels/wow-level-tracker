# PySide6 phase 1.1 visual review

Run: `.\.venv-qt\Scripts\python.exe .\windows\qt_prototype.py`.
Actual Windows capture: `design/qt-phase-1-1-capture.png` (1536 × 1024).
The app uses sample data only and imports no backend modules. Five rows model
the existing maximum of five enrolled characters per Discord user.

The real logo is loaded from `design/references/WoW_Forever_Logo.png`.
The nine 64-pixel PNGs in `design/assets/class` were downloaded from
`https://github.com/orourkek/Wow-Icons/tree/master/images/class/64`.
The same file is shown as a circular icon next to the character and as a
square icon in the Class column, each with a gold outline. Monk and Death
Knight are excluded.

Compared with the supplied dashboard reference, the major proportions,
header placement, sidebar, two status panels, five-row table, dark navy base,
gold accents and footer actions are present. Remaining differences: the
reference has painted landscape and sidebar artwork, ornate frame corners,
custom title-bar chrome, navigation pictograms and Warcraft-like display
lettering. These art assets were not supplied as reusable components; the
prototype uses QSS borders and Georgia/Segoe UI. The reference also shows
active controls, while action controls here remain disabled because this is
an offline visual prototype.

The source repository marks itself Unlicense, but its README says the class
icons were collected from scattered sources. Thus the repository license
does not establish rights to every image. Redistribution remains unapproved
until ownership and game-art permissions are reviewed. No packaging change
is included in phase 1.1.
