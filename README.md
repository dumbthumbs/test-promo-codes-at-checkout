# Test promo codes at checkout

A [Grok Bot](https://grok.x.ai/) skill that tries promo codes the way a shopper would: in the store's own discount box, at human pace, with no gray-area cart tricks.

## What it does

- Tries codes on Shopify, Target, Best Buy, Walmart, Nike, Macy's, REI, Home Depot, Lowe's, Sephora, Ulta, and most other stores with a normal promo field
- Runs a pre-flight check before the browser opens: ledger files, the exact item and variant, quantity, ship-to ZIP, and whether the store needs sign-in
- Triages codes from you and that store's Gmail first, and skips expired, wrong-group, or over-minimum codes before any browser time
- Dismisses email and wallet pop-ups (Shop Pay, Apple Pay, Google Pay) and does not start those flows
- Removes each code, then re-reads the cart and confirms it is back to the recorded baseline before the next code
- Counts a hit only when the store's own discount line matches the drop in the total
- Tracks confirmed savings after a real order with `promo_ledger.py`, which writes the ledger atomically, skips duplicate orders, and refuses a non-positive saving
- Checks for a saved gift card balance for that store
- Store notes cover where the promo field usually sits, and when to stop because a store needs sign-in (Amazon, rewards clubs, warehouse clubs)
- **Never places the order**

## Install

Paste this to your Grok Bot:

```
Install Test promo codes at checkout from https://github.com/dumbthumbs/test-promo-codes-at-checkout
Follow INSTALL.md.
```

That installs the skill and `/workspace/promo-savings/promo_ledger.py`, then runs `init` and `validate`.

## Use

Once installed, say something like:

- "Try promo codes on this Target cart"
- "Any codes for this Nike order?"
- "How much have I saved with promo codes?"

## Rules baked in

- Only the store's normal promo field (no hidden APIs)
- Human pace (~5 seconds between codes)
- Stop on captcha or rate limits
- No payment, no order submit

## License

MIT
