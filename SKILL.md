---
name: Test promo codes at checkout
description: >-
  Use this when the user wants to know which of a few promo or discount codes
  lowers the price at an online store (Shopify, Target, Best Buy, Walmart, Nike,
  Macy's, REI, Home Depot, Lowe's, Sephora, Ulta, and most others), without
  placing the order, or asks how much promo codes have saved them so far, or
  whether a saved gift card applies.
---
# Test promo codes at checkout

Try promo codes the way a shopper would, in the store's own promo box in the box browser. Report which codes lower the total and whether a saved gift card covers part of it. **Never place the order.**

## Ground rules (no gray areas)
- Use only the store's normal pages: the cart, the promo field, and the Apply button. Don't call hidden cart APIs, pull tokens out of page code, edit cookies, or script requests.
- Only try codes that come from the user, from the store's own site or emails, or from the user's Gmail (promo emails from that store). Don't spray codes from coupon-dump sites. You may suggest a short list from a reputable coupon page if the user asks, but label any such code "unverified".
- Go at human speed. Wait about 5 seconds between codes, and try no more than about 10 per store unless the user asks for more.
- If the store shows a captcha, a rate-limit message, or "too many attempts", stop and report how far you got. Don't retry and don't work around it.
- Don't create accounts, use someone else's account, or stack codes in ways the site doesn't offer. If a code is limited to first orders, new accounts, students, or the like, note that and skip it unless it applies to the user.
- Leave the user's existing cart alone. If items are already in it, list them and ask before removing anything. Add only what's needed for the test.
- Stop short of payment. Don't enter card details or submit anything.

## Inputs
- Store and product(s): a URL or name, plus variant (size or color) and quantity
- Codes to try: optional. If none are given, gather them from the sources allowed above
- Ship-to ZIP code if the total depends on it (take it from the vault; never guess)

## Files
All state lives in `/workspace/promo-savings/`:
- `ledger.json`: confirmed savings (array of entries, fields listed under Savings tracker)
- `gift-cards.json`: array of `{store, last4, balance, balance_checked, secret_name}`. Never the card number or PIN.
- `promo_ledger.py` (helper, optional): `init`, `validate`, `add-saving '<json>'`, `summary`, `giftcards [store]`, `set-balance <store> <last4> <balance>`. It writes atomically, dedupes by order number, computes `saved`, and refuses to add a non-positive saving.
If the helper is missing, do the same by hand: write the whole file to a temp file in the same folder, re-read it to confirm it parses, then rename it over the original. Never hand-edit in place.

## Steps
0. **Pre-flight (before opening the browser).**
   - Run `promo_ledger.py init` and `validate`. If a file is corrupt, stop and tell the user. Don't overwrite it.
   - Confirm the store, the exact item and variant, the quantity, and the ship-to ZIP. If any is missing, ask once now rather than mid-checkout.
   - Check whether the store needs sign-in to show the promo box (see Store notes). If it does, tell the user before you start.
1. **Gather and triage codes.** Remove duplicates and blanks, and note where each code came from.
   - If no codes were given, search the user's Gmail for that store's promo emails from roughly the last 90 days, using a sender or store-name search and keywords such as "code", "promo", "% off", "coupon". Read each hit once and pull out: the code, the expiry date, the minimum spend, the item or category limits, and whether it is first-order, new-customer, student, or app-only.
   - Drop codes that are already expired, limited to a group the user isn't in, or need a minimum above the cart subtotal. List them in the report as "skipped, and why". These cost no browser time.
   - Rank what's left, best first: a code the user supplied; then store emails with the nearest expiry; then the biggest stated value (a percent on the whole order beats a fixed amount or an item-only offer); then free shipping. Cap at about 10, and note any left over.
2. **Check saved gift cards.** Run `promo_ledger.py giftcards <store>` (or read `gift-cards.json`) for cards from this store, or from a gift card brand the store accepts. The file holds only the store, the last 4 digits, the last known balance, the date it was checked, and the name of the secret that holds the number and PIN. The number and PIN themselves are never in the file, the chat, or memory. If the user mentions a gift card that isn't saved, offer to save it as a secret, one secret request per card.
3. **Build the cart.** Add the item in the box browser and open the cart or checkout page that has the promo field. Some stores show the field in the cart; others only show it at the first checkout step. Guest checkout is fine up to the shipping step.
   - Dismiss pop-ups (email sign-up, wallet or express-checkout prompts such as Shop Pay, Apple Pay, or Google Pay) with their close button. Don't start a wallet flow or sign in unless the user asks.
   - Make sure the cart holds only the test item and quantity, the ZIP and shipping method are set, and the page has finished updating.
   - **Record the baseline** as subtotal, shipping, tax (if shown), and total. Write down the exact shipping method it used.
4. **Try each code, in ranked order.** Type it, click Apply, and wait for the numbers to settle (the total stops changing, about 2 to 3 seconds). Record the store's own message (accepted, invalid, expired, minimum not met, item excluded) and the new subtotal, shipping, tax, and total. Then remove the code and **re-read the cart. Confirm it is back to the baseline** before the next code. If it isn't (a leftover discount, a shipping method that changed, an item that moved), fix it or re-record the baseline first, so each code is measured against the same starting point. Wait about 5 seconds between codes. If the site allows only one code at a time and replaces the old one, still confirm the baseline after the last removal.
5. **Decide what counts as a hit, and verify it.** A code is a hit only if the order total drops below baseline, or shipping drops to free. "Code accepted" with no price change is a miss.
   - Check the drop with the store's own lines: the discount line should equal the change in total. If the total fell for another reason (shipping changed, a sale price refreshed, tax recalculated), note it and don't credit the code for that part.
   - Report a hit as "total before, total after, saving". Don't estimate.
6. **Apply a gift card.** Do this only if one matches and the user agrees. Use the store's own gift card field or balance checker, typing the number from its secret. Read the balance the store shows, then run `promo_ledger.py set-balance` (or update the file safely by hand). Remove the card before leaving the page unless the user is checking out. Never redeem or spend a gift card without the user's yes on that specific order.
7. **Clean up.** Remove any applied code or gift card and any items you added. Leave the cart as you found it, unless the user wants the best code left applied.
8. **Report back.** Always end with **both** savings lines below (never skip them):
   - **This transaction:** how much the best hit drops (or dropped) this cart vs baseline. Say "would save" when the order isn't placed yet, or "saved" once it is confirmed.
   - **Lifetime total:** the confirmed lifetime total from the ledger (run `promo_ledger.py summary`, or sum `saved`), plus how many orders. If the ledger is empty or missing, say "$0 so far (0 orders)".
   Also give a short table of code, result, saving, and any condition the store stated, plus a line for codes you skipped before the browser and why. Recommend the best one. Then add a line for any matching gift card, with its balance and what you'd still pay after using it. Say when a store needed sign-in or blocked testing. Ask before doing anything else.

   Example (test, order not placed yet): "Best code SAVE15 would save $12.40 on this order. Lifetime confirmed savings: $86.15 across 7 orders."
   Example (after a real order): "This order saved $12.40. Lifetime confirmed savings: $98.55 across 8 orders."

## Savings tracker
Keep a running record of real savings in `/workspace/promo-savings/ledger.json` (create it with `promo_ledger.py init` if it is missing). It is a JSON array of entries with these fields: date (YYYY-MM-DD), store, items, code, baseline_total, final_total, saved, currency, order_number (when known), and source (where the code came from).
- **Record a saving only once the order is actually placed with the code.** Confirm it from the order confirmation page or the store's receipt email. A test hit on its own isn't a saving and must not be added to the ledger. If the user places the order themselves, check their Gmail for the receipt and confirm the discount shown there before recording it.
- Saved = baseline total minus final total, using the store's own numbers. Count only the promo-code discount, not sale prices the item already had.
- Don't count gift card spending as savings. Instead, when a gift card was used, take the amount used off its balance in `gift-cards.json`.
- Skip duplicates: one entry per order number. Record with `promo_ledger.py add-saving`, which does this check and the arithmetic, then run `validate`.
- **After recording,** always tell the user both numbers: what **this transaction** saved, then the **lifetime** total (sum of all ledger `saved` values) and order count. Example: "This order saved $12.40. Lifetime confirmed savings: $98.55 across 8 orders." Give a separate lifetime total for each currency if there is more than one.
- When asked "how much have I saved?", read the ledger and report the lifetime total, the number of orders, and the top stores. Still lead with the lifetime number.

## Store notes
Where the promo field lives varies. Treat the list below as a starting point, and trust what the page shows. When you find a store that differs, or a new one, say so in the report.
- **Amazon:** there's no general promo field; codes apply at the final review step, which needs sign-in. Instead, report clippable coupons and Subscribe & Save on the product page, and test a code only if the user is signed in and asks. Amazon gift cards redeem to the account balance, so check that balance instead of the file.
- **Shopify stores and Shop app purchases:** the promo field is on the store's checkout page ("Discount code or gift card"). Guest checkout reaches it after the contact and shipping fields; a fake email isn't needed, so use the user's own. Shipping often only appears after the address, so set the ZIP first.
- **Target, Walmart, Nike:** the field is usually in the cart or the first checkout step. Some prices or offers show only when signed in.
- **Best Buy, Macy's:** the code box is typically in the cart summary or at the payment step. Stop before any card field.
- **Other large retailers (for example REI, Home Depot, Lowe's, Sephora, Ulta, Adidas, Dick's, Backcountry, Patagonia):** the field is usually in the cart or the checkout order summary under "promo code". Some tie offers to a rewards or member login. If so, report that and ask; don't sign in on your own. **Warehouse or membership stores (for example Costco):** most prices and offers need a member sign-in, so report that and stop.
- **Stores that require sign-in to see the promo box:** stop and tell the user, and don't sign in unless they ask.

## Done when
Pre-flight passed, every ranked code has a recorded result (or a stated reason it was skipped), each result was measured against a re-confirmed baseline, any matching gift card has been flagged with its balance, the cart is back to how it started, and the user has the table **plus both the this-transaction and lifetime savings lines**. Nothing was purchased by this skill. Any confirmed saving is in the ledger and has been reported with the lifetime total.
