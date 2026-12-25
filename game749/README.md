# 雾津异闻录

Keep `index.html` and `story.js` together and open `index.html` in a browser.
The app embeds the illustration and a Noto Serif SC subset for the demo
(SIL OFL 1.1, license in the HTML). No server, install or network is required.

Tap dialogue to finish typing, then choose A or B. The case icon opens the
collection. At the seal, tap the glowing center ten times to lower stress and
unlock the choices. Vibration depends on device and browser support.

The game saves automatically after choices and taps. Reopen the same file in
the same browser to resume. Local file storage varies across browsers. If
storage is blocked, the game displays a warning and keeps progress in memory.
The circular arrow resets the entire story after confirmation.

## Adding chapters

1. In `story.js`, add a numbered entry to `chapters`, for example
   `2: { title: "灯下", steps: 1 }`. Steps count narrative stages along a
   route. Give parallel scenes the same step and reuse the final step for
   the completion screen.
2. Add scenes inside `nodes`. Give each a unique, stable ID. Set the last
   argument to the chapter number (defaults to 1). For example:

   ```js
   scene("c2-door", 1, "门外", "江禾", "队长，灯还亮着。",
     choice("推门", "c2-end", "陆川", "铜钥匙"),
     choice("等一等", "c2-end", "江禾", null, 5, "success"),
     "heartbeat", "dialogue", 2),
   scene("c2-end", 1, "灯灭", "旁白", "灯灭了。门里传来脚步声。",
     { label: "重新开始", next: "bridge", effects: { restart: true } },
     { label: "再看一次", next: "c2-door", effects: {} },
     "danger", "complete", 2),
   ```

3. Point a choice on each previous ending to `c2-door`, for example
   `{ label: "下一章", next: "c2-door", effects: {} }`. Normal links carry
   affinity, stress and items forward. Use `seal` for the ten-tap gate.
4. Run `node game749/validate.js` from the repository root with Node 18+.
   It exits nonzero on duplicate IDs, missing targets, orphans, unreachable
   components and invalid scene or choice metadata.

`choice(label, next, partner, item, relief, haptic)` gives the named teammate
8 affinity. For custom changes use a plain choice with e.g.
`effects: { affinity: { "沈砚": -3, "江禾": 5 }, item: "灯芯", relief: 4 }`.
Choice haptics and scene entry beats take `tap`, `success`, `danger` or
`heartbeat`. Additional characters outside the font subset use system fonts.
