# Dumbbell Cards

A PySide6 desktop app for browsing 13 illustrated dumbbell exercises. Flip each
card for instructions. The app remembers the selected card when you close it.

## Run

Install Python 3 and PySide6 using your system package manager or a virtual
environment, then run:

```sh
python3 dumbbell_cards.py
```

Use the arrow keys or scroll wheel to change cards. Click the card or press
Space to flip it. Home returns to the first card; F11 toggles fullscreen.

## KDE launcher

`dumbbell-cards.desktop` is configured for this checkout at
`/home/cport/Git/workout_cards` and the system Python at `/usr/bin/python3`.
Update its paths if you move the project or use a virtual environment.

Install it in your application menu with:

```sh
install -Dm644 dumbbell-cards.desktop ~/.local/share/applications/dumbbell-cards.desktop
kbuildsycoca6 --noincremental
```
