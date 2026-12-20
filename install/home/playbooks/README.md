# Playbooks

A playbook is the deep domain checklist the Director uses to decide what "next" means. Without one,
each round drifts toward whatever looks easy. With one, rounds climb a known ladder: foundation first,
then features, then quality bars, then polish.

The Director picks one automatically (see `prompts/director.md`), or you force one:

```bash
python3 loop/run_loop.py --preset claude --director --playbook browser-3d-game --verify "npm test"
```

| Playbook | Use for |
|---|---|
| `web-app.md` | Storefronts, dashboards, SaaS, any HTML/CSS/JS or React/Vue app with server or data |
| `browser-3d-game.md` | Browser games and 3D scenes (three.js, Babylon, WebGL, WebGPU) |
| `cli-tool.md` | Command-line tools, libraries, scripts, bots |
| `generic.md` | Anything that fits nothing else. The fallback. |

Add your own: copy `generic.md`, name it after the domain, and list its stages. The Director reads
whatever file it is pointed at; no code change is needed.
