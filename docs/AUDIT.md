# Friction audit

## What this rests on

- Swiggy's website refused automated access (HTTP 403), and I did not work around it. The frictions below come from general knowledge of food-delivery apps, the project brief, and Swiggy's public developer documentation. They are **hypotheses to check** with real students and Swiggy's own data.
- For Zomato, only the public landing page could be read. It was used for general principles (few choices up front, a visible veg filter, scheduling as an option). No design or wording was copied.
- The three barriers in the introduction (campus access, campus distance, app friction) come from the team's CampusEats strategy document and its student interviews. Its survey figures are still blank, so none are quoted.
- Success metrics say what to measure. Targets shown in the Impact dashboard are assumptions.

## Frictions and changes

### 1. The price changes at checkout
- **Friction:** a ₹150 dish becomes more than ₹200 after fees.
- **Root cause:** listings show the dish price; charges are added at the end.
- **Customer impact:** abandoned carts, and lost trust on a tight budget.
- **Modification:** budgets, search and nutrition work on the full delivered price. The cart lists every charge.
- **Frontend:** "delivered" price on cards, bill beside the cart, total on the order button.
- **Backend:** one function, `core.quote()`, calculates every price in the product.
- **Success metric:** cart abandonment, and the gap between first price seen and price paid.

### 2. Finding food takes too long
- **Friction:** long lists of restaurants, filters and banners.
- **Root cause:** discovery starts from restaurants. Students start from a need: filling, veg, under ₹200, soon.
- **Customer impact:** decision fatigue, or closing the app.
- **Modification:** search understands plain sentences, and each part becomes a chip you can remove.
- **Frontend:** one search box, editable chips, a reason on each result.
- **Backend:** parser and ranker in `discover.py`.
- **Success metric:** time from opening the app to first add; search-to-cart conversion.

### 3. Reordering is harder than it should be
- **Friction:** a usual order means finding it, rebuilding it and checking it.
- **Root cause:** history is a record, not a shortcut, and sold-out dishes break it.
- **Customer impact:** repeated effort on the most common task.
- **Modification:** usual meals on the home page. If a dish is sold out, a close alternative is offered, never swapped silently.
- **Frontend:** one tap to the cart, with a choice before replacing an existing cart.
- **Backend:** `orders.reorder()` rechecks stock, prices and opening hours.
- **Success metric:** taps to reorder; repeat orders within 14 days.

### 4. Food and groceries feel like two apps
- **Friction:** a drink or snack from Instamart means starting again.
- **Root cause:** separate catalogues, carts and fleets.
- **Customer impact:** small needs are dropped or bought elsewhere.
- **Modification:** one cart view, with the two deliveries and their charges stated separately.
- **Frontend:** a few suggestions, each with a reason and a dismiss button.
- **Backend:** linked orders. The deliveries are not merged, because Swiggy's documented carts are separate.
- **Success metric:** share of orders that add Instamart; dismissal rate.

### 5. Eating well on a budget is guesswork
- **Friction:** no simple way to find protein or lighter meals at a student price.
- **Root cause:** nutrition data is patchy and rarely searchable.
- **Customer impact:** students leave to look it up, or give up.
- **Modification:** goals such as high protein, ranked by grams per rupee.
- **Frontend:** each value is marked declared, estimated or not available.
- **Backend:** dishes with no data are left out of rankings. Nothing is filled in.
- **Success metric:** monthly use of nutrition discovery; adds from it.

### 6. Regular orders cost too much
- **Friction:** delivery and fees repeat with every small order.
- **Root cause:** pricing is per order, while student demand is regular.
- **Customer impact:** fewer orders, or reliance on coupons.
- **Modification:** Meal Pass, a five-stamp reward, and shared delivery slots.
- **Frontend:** the pass shows its break-even point from your own history, including when it isn't worth it.
- **Backend:** pro-rata refunds. Slot savings come from the delivery-cost model.
- **Success metric:** pass renewal; share of holders who saved more than they paid.

### 7. Group orders are organised in chat
- **Friction:** one person collects choices, pays, then chases friends.
- **Root cause:** a cart belongs to one person.
- **Customer impact:** mistakes, delay and awkward sums.
- **Modification:** a shared basket by link or code, for friends or clubs of up to 60.
- **Frontend:** each person's items, share and whether they're ready.
- **Backend:** fees and discounts split in proportion, always adding up to the exact total.
- **Success metric:** orders with three or more people; time from start to order.

### 8. Waiting is uncertain
- **Friction:** arrival times move without explanation.
- **Root cause:** kitchen delays and rider timing are not explained.
- **Customer impact:** anxiety and support contacts.
- **Modification:** delays are stated with the new time, and support actions sit beside the order.
- **Frontend:** one status, one time, one progress line.
- **Backend:** an order clock with stages. Arrival times use the fulfilment engine.
- **Success metric:** arrival-time error; support contacts per 100 orders.

### 9. A placed order can't be changed
- **Friction:** forgetting a drink means a second order and second fee.
- **Root cause:** no customer change window. Swiggy's public tools document no way to modify a placed order.
- **Customer impact:** extra cost, or a cancelled order.
- **Modification:** add an item while the kitchen can still accept it.
- **Frontend:** price difference first, then an explicit confirmation.
- **Backend:** a proposal that expires and works once. This needs a new Swiggy capability.
- **Success metric:** successful changes; added preparation time.

### 10. Assistants can't be trusted with an account
- **Friction:** it's unclear what an assistant can see or spend.
- **Root cause:** access is usually all or nothing.
- **Customer impact:** people don't connect, or share too much.
- **Modification:** five separate permissions per assistant, all off at first for ChatGPT and Claude.
- **Frontend:** visible switches, a disconnect button, and a record of tools used.
- **Backend:** checks run on every tool call. No tool can place an order.
- **Success metric:** connection rate; baskets started in chat and ordered.

### 11. Demand and riders don't line up
- **Friction:** late food at peaks, idle riders between them.
- **Root cause:** dispatch reacts to each order separately.
- **Customer impact:** slow delivery and higher fees.
- **Modification:** forecast by hexagon, reposition riders, time pickups and share suitable trips.
- **Frontend:** customers see only better times and optional savings. The detail is in the Fulfilment lab.
- **Backend:** `ops.py`, described in [ARCHITECTURE.md](ARCHITECTURE.md).
- **Success metric:** cost per order, on-time rate, orders per rider-hour.

## Student-friendly, not campus-only

Nothing asks for a college. Collecting from a campus counter is a choice in the cart, never a condition, and it costs the same as delivery to the door. An optional setting covers food preferences and usual budget, and the full product works without it.

## Check first with real students

1. Do students judge a meal by delivered price, as assumed?
2. Would they accept a wait of up to 8 minutes more to save around ₹3 to ₹9?
3. Is a Meal Pass wanted by people who order fewer than twice a week?
