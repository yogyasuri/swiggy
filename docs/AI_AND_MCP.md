# Assistants and MCP

One set of tools serves every assistant. The cart, prices and permissions stay with Swiggy; the assistant only asks.

```
Swiggy AI   ChatGPT   Claude
     \         |        /
   shared tools + permission check   (server/mcp.py)
               |
     cart, search, orders
               |
   customer confirms in the Swiggy interface
```

## Permissions

| Permission | Allows |
|---|---|
| Taste profile | Saved preferences and favourites |
| Saved addresses | Labels and areas only |
| Cart | See, add, remove |
| Order status | Active and past orders |
| Order changes | Prepare a change. The customer confirms it |

ChatGPT and Claude start with none. Disconnecting cancels the access token. No tool places an order, and payment details are never exposed.

## Tools

Swiggy runs an [official MCP platform](https://mcp.swiggy.com/builders/docs/). Where it documents a tool, this prototype uses the same name with demo data.

| Server | Tools here | In Swiggy's documentation |
|---|---|---|
| `/mcp/food` | `get_addresses`, `search_restaurants`, `search_menu`, `get_restaurant_menu`, `get_food_cart`, `update_food_cart`, `flush_food_cart`, `fetch_food_coupons`, `get_food_orders`, `track_food_order` | Yes |
| `/mcp/im` | `search_products`, `your_go_to_items`, `get_cart`, `update_cart`, `clear_cart` | Yes |
| `/mcp/next` | `check_order_modification`, `propose_order_addition` | **No. Proposed here** |

Swiggy also documents order-placing tools. They are left out on purpose.

## What was tested

| Check | Result |
|---|---|
| Claude Code connected to this prototype, with only the Cart permission | It searched and filled the cart. Reading past orders was refused, as intended |
| Swiggy's live server | Online, and asks for sign-in. Nothing further was attempted |
| Claude web or desktop, ChatGPT | **Not tested** |

## Try it with Claude Code

In AI Connect, choose Claude, allow the permissions you want and create a token. The page shows the command to run. This connects to the demo data, never to a real Swiggy account.

ChatGPT and Claude on the web connect from their own servers, so they can't reach `localhost`. They would need this prototype hosted over HTTPS with proper sign-in.

## Route to a real connection

1. Apply to Swiggy's builder programme. Access is by invitation, staging first.
2. Add sign-in with OAuth 2.1 and PKCE. The customer signs in with Swiggy by phone and one-time code; this app must never see the code.
3. Store tokens encrypted, outside the browser.
4. Replace the demo handlers with calls to Swiggy's tools, and test in staging.
5. Follow Swiggy's attribution and brand rules.

Limits to design around, as documented: one restaurant per food cart, a separate Instamart cart, a ₹1,000 food cart cap for builder orders, and no tool for changing a placed order. Order changes therefore depend on Swiggy adding that capability.

## Privacy

Tools return the minimum: address labels and areas, never full addresses, phone numbers or payment details. The built-in assistant runs locally and sends nothing to an outside AI service.

## Sources

- [Swiggy builder documentation](https://mcp.swiggy.com/builders/docs/) and [using it in an AI client](https://mcp.swiggy.com/builders/docs/start/consumer/use-in-ai-client/)
- [Swiggy announcement on ChatGPT and Claude](https://www.swiggy.com/corporate/press-release/swiggy-now-lets-you-order-food-dineout-and-shop-on-instamart-directly-inside-chatgpt-and-claude/)
- OpenAI: [developer mode](https://developers.openai.com/api/docs/guides/developer-mode), [connectors help](https://help.openai.com/en/articles/12584461)
- Claude: [custom connectors](https://claude.com/docs/connectors/custom/remote-mcp), [submission rules](https://claude.com/docs/connectors/building/submission)
