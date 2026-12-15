# Soundscape V2

A fantasy soundscape generator for tabletop campaigns such as D&D, made for the school course Playground. Pick a
location, the time of day and the weather, turn Threat and Eeriness up or down, and it keeps layering looping beds
and random one-shots into a living background: birds by day, crickets at dusk, monsters closer as Threat rises.
The interface is a retro fantasy control panel of carved slate and gold leaf.

Live: https://mathijs-04.github.io/UXD-Playground/ (the engine admin page is at `/admin/`).

## Running it locally
```
python -I tools/serve.py        then open http://localhost:8780/ (the interface) or /admin/
npm test                        the Node tests (catalog, rules, music, loader, panel sounds)
```
It needs a local server: browsers won't load JavaScript modules or audio from a `file://` page. Chrome is tested.

## Where things are
| Path | What it is |
|---|---|
| `index.html`, `ui/` | The interface: pre-rendered panel images, live controls on top, the wall behind it (`backdrop.js`, `scenes.js`), the grain and the panel's own sounds (`sfx.js`, `sfx/`) |
| `app/js/` | The sound engine: catalog of sounds and locations, the director that decides what plays, the Web Audio side |
| `admin/` | The engine admin page: every control and a log of what plays, plus the music test |
| `Audio/` | The sound library: 138 sounds, plus the synthesised music test. Sources in `Audio/CREDITS.md` |
| `tests/` | Node tests (`npm test`) |
| `lab/` | Style test pages, not the real interface: the live wall with a debug bar |
| `tools/serve.py`, `tools/screenshot.mjs` | The local server, and screenshots of the page for the project's history |
| `tools/ui-lab/` | Renders every panel and wall image from height maps and materials (`slate2.py`), and the browser-tab icon (`favicon.py`) |
| `tools/ui-sounds/`, `tools/music/` | Synthesise the panel's sounds and the music test |
| `tools/grain/` | Writes the grain's animation frames |
| `tools/audio/`, `tools/browser/` | How the library was processed, and a local browser to listen to and review sounds |

## Docs
| File | Read it for |
|---|---|
| `PROGRESS.md` | What has been done, the decisions made, and what is still open |
| `STYLE.md` | The rules for the look and the panel's sounds. Read it before changing the interface |
| `docs/ENGINE-V2.md` | How the engine works and where to tune it |
| `docs/SOUND-SHOPPING-LIST.md` | Which sound belongs to which location, and which could still be replaced |
| `docs/MUSIC-TEST-PLAN.md`, `docs/MUSIC-TEST-LISTENING.md` | The music test on the admin page, still to be judged by ear |

## Licence
A school project for personal use. Some sounds come from Pixabay and YouTube under licences that don't allow
sharing them further, so the repository has no open licence. See `Audio/CREDITS.md` for each sound's source.
