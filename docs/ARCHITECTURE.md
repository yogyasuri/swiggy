# Architecture

```
Browser (web/)                plain JavaScript modules, no build step
   |  JSON
server/app.py                 routes, request checks, static files
   |
   +-- core.py                customers, cart, quote(): the only place prices are calculated
   +-- orders.py              placing, tracking, reordering, changing
   +-- social.py              Meal Pass, groups, stamps
   +-- discover.py            search, budgets, nutrition, suggestions
   +-- assistant.py -> mcp.py chat, and the tools shared by every assistant
   +-- fulfil.py -> ops.py -> geo.py   slots, fulfilment engine, hexagon grid
   +-- impact.py              dashboard figures
catalog.py  demo data         config.py  every fee, cost and threshold
```

Python standard library only. This suits a prototype: it runs anywhere, and it is not meant for production load.

## Rules the code enforces

- Prices come from the server. The browser never sends one.
- An order, a pass or an order change needs `confirm: true` from the interface.
- A collection code appears only when the order is at the counter, works once, and locks after five wrong tries.
- A session is a random ID in an HttpOnly, SameSite cookie. Requests with a foreign Host or Origin are refused.
- The server listens only on this computer unless you use `--lan`.

There are no user accounts, no HTTPS and no database.

## Fulfilment engine

1. **Grid.** 133 hexagons over part of Bengaluru, in parents of seven. It's inspired by H3 and doesn't use the H3 library or its cell IDs. Busy areas use small cells, quiet ones use large cells.
2. **Forecast.** The usual demand for that cell and time, adjusted by how busy its area is now.
3. **Clusters.** Cells are grouped into connected areas of similar workload, then split, merged and rebalanced.
4. **Riders.** A rider moves only if the work unlocked is worth at least twice the ride.
5. **Shared trips.** Up to three orders, limited by distance, food readiness and the longest delay allowed.
6. **Assignment.** Orders and riders are matched together every five minutes (Hungarian method), instead of one by one.
7. **Routes.** Every valid stop order is checked and the quickest kept.

The customer app uses the same engine for arrival-time adjustments and shared-slot savings.

## Measured results (simulated)

`python3 tests/measure_engine.py`, 30 random runs per case, 48 riders (36 in the quiet afternoon). Both sides deliver the same orders. The starting point is a **simple rule**: nearest free rider, one order per trip. It is **not Swiggy's dispatch system**, so these are not gains Swiggy should expect.

| Case | Cost per order | On time | Average delivery |
|---|---|---|---|
| Lunch, 1 pm | ₹56.7 to ₹32.3 | 90.4% to 98.8% | 24.5 to 23.2 min |
| Quiet afternoon, 4 pm | ₹53.2 to ₹32.8 | 99.4% to 99.4% | 21.4 to 22.2 min |
| Dinner, 8 pm | ₹55.2 to ₹31.5 | 78.9% to 98.5% | 26.3 to 23.3 min |
| Dinner, heavy traffic | ₹64.2 to ₹36.9 | 53.8% to 95.7% | 34.9 to 27.3 min |
| Dinner, shared trips off | ₹55.2 to ₹35.1 | 78.9% to 100% | 26.3 to 22.5 min |

- **Most of the gain comes from better timing and assignment.** At dinner, sharing trips saves a further ₹3.6 an order but adds 0.8 minutes on average.
- **Quiet periods get slightly slower**, because shared trips trade a little time for cost.
- **Forecast error** is 38.9% on a day held back from training, against 51.2% for a simple estimate. The demand data is generated, so real accuracy is unknown.

## The introduction

`web/js/film/` is a layer over the app, loaded only when it plays. `engine.js` makes every movement a function of the scene clock, so pausing and jumping are exact. `scenes.js` holds the ten scenes, built from the app's own cards and buttons. `city.js` draws the map from the engine's output. `player.js` holds the controls and the hand-over to the home page.

## Limits

- Distances are straight lines times 1.3. There is no road map or live traffic.
- Riders always accept. Shifts, breaks, pay and safety limits are not modelled, and they must be before any pilot.
- All costs are assumptions in `server/config.py`. Change them there.

## What a real pilot would need

Order and rider history, a routing service, dispatch integration, restaurant agreement for order changes, rider consultation, and a controlled test in one area against the current system.
