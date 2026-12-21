# Swiggy Next

A working local prototype of a student-friendly Swiggy: find a meal within your real budget, reorder in a tap, order with friends, chat with an assistant, and see how a smarter delivery network could pay for it.

**This is a concept.** It is not Swiggy's app, and nothing in Swiggy's production systems was read or changed. Restaurants, dishes, prices, nutrition values, orders, riders and demand are fictional. No payment is taken and no food is delivered.

## Run it

You need Python 3 (tested with 3.13). There is nothing to install.

```
python3 run.py
```

Open http://localhost:8080. Use `--port 9000` for another port. To let friends on your Wi-Fi join a group order, use `--lan` with your computer's network address, for example `--lan 192.168.1.20`.

State is kept in memory, so restarting the server resets it.

## The introduction

The first time you open the site in a browser, an animated introduction of about two and a half minutes plays, then turns into the working home page. It covers the problem, the ten parts of the solution, how delivery works behind them, and the intended impact.

- Pause, resume, replay, change the speed, move between scenes, or close it at any time. Keyboard: space, left and right arrows, Esc.
- Put a music file (MP3, M4A, OGG, WAV or FLAC) in the `audio` folder and refresh: the introduction plays the newest one, once per showing. If the browser blocks sound at first, it starts at your first click or key press. Turn it off with the sound button or M.
- It plays by itself once each time the page is loaded or refreshed, and doesn't repeat while you use the app. To see it again without refreshing, choose "Watch the introduction" on the home page or in the footer.
- If your device asks for reduced motion, it shows still pictures and waits for you to press Next.
- Prices, slots, the assistant's answer and the city map come from this prototype's own code (`/api/film` and `/api/ops`), not from hand-written numbers.

## Ten-minute tour

| Step | Where | What to look at |
|---|---|---|
| 1 | Home | Set a budget. Prices include delivery, packing, fees and tax |
| 2 | Search | Try "filling veg dinner with a drink under 250" and edit the chips |
| 3 | Any restaurant, then Cart | Every charge is listed, and suggestions say why they appear |
| 4 | Place the order | Choose your door or the campus counter first. Track it, speed up time, add a kitchen delay, add an item |
| 5 | Orders | Reorder a past meal, including one with a sold-out dish |
| 6 | Eat for your goals | Values say whether they are declared, estimated or unknown |
| 7 | Meal Pass | It tells you when the pass is not worth buying |
| 8 | Groups | Start a group, add simulated friends, see the split |
| 9 | AI Connect | Chat, then switch permissions on and off |
| 10 | Fulfilment lab, Impact dashboard (footer) | Play the 11 steps, change the conditions |

## What is real and what is simulated

| Part | Status |
|---|---|
| Interface, cart, bill, orders, passes, groups, permissions | Working code |
| Forecast, clusters, rider moves, assignment, shared trips, routing | Working algorithms on simulated data |
| Campus counter with a one-time code | Working code. The counters are fictional, and you play the counter yourself |
| Restaurants, menus, prices, nutrition, riders, demand | Fictional |
| "Swiggy AI" chat | Working, rule-based. No language model is called |
| ChatGPT and Claude chats inside the app | Simulated conversations, labelled on screen |
| MCP server at `/mcp/food`, `/mcp/im`, `/mcp/next` | Working. Tested with a real Claude Code client. Not tested with ChatGPT |
| Swiggy's own MCP server | Only checked that it is online and asks for sign-in. No signed-in call was made |
| Payments, maps, live traffic, push notifications | Not included |

## Documents

- [docs/AUDIT.md](docs/AUDIT.md): friction found, what changed and how to measure it
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how it is built, the fulfilment engine and its measured results
- [docs/AI_AND_MCP.md](docs/AI_AND_MCP.md): assistants, tools, permissions and the route to a real connection

## Archive

`archive/3d-journey/` holds an earlier 3D version of the introduction. The app doesn't load it, it has two known test failures, and you can delete it.

## Tests

```
python3 -m pytest -q tests/test_server.py          # server rules, about 5 seconds
python3 run.py --port 8123                         # in another terminal, for the browser tests
cd tests && python3 journeys.py                    # 13 journeys on desktop and mobile
cd tests && python3 film.py                        # the introduction, with its own checks
python3 tests/measure_engine.py                    # before and after figures, from the project folder
```

Both browser suites use port 8123 unless you set `BASE`. The server tests need `pytest`. The browser tests need `selenium`, Chromium and ChromeDriver.

## Credits

Figtree typeface, SIL Open Font License (licence in `web/assets`). All food drawings are original. Swiggy, ChatGPT and Claude are trademarks of their owners. This project isn't affiliated with or endorsed by them.
