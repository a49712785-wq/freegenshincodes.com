# freegenshincodes.com

Free Genshin Impact redeem codes — every code that works right now, checked
daily. Fan-run tracker. Not affiliated with, endorsed by, or connected to
HoYoverse or Genshin Impact.

## Site

- Live (staging until the custom domain is attached):
  https://a49712785-wq.github.io/freegenshincodes.com/
- Custom domain (pending purchase): https://freegenshincodes.com/

## Build

`data/codes.json` is the single source of truth. The build script renders
`index.html` from it and prunes any code whose expiry has passed by the
effective build time.

```sh
python3 scripts/build.py [--as-of 2026-12-07T04:00:00Z]
```

`--as-of` defaults to now (UTC). The go-live build is run with the go-live
moment so the shipped page matches the state at launch.

## Rules

- Never invent codes or expiry dates. Expiry is shown in three states only:
  official deadline / creator-stated date / "no expiry published".
- Expired codes are simply not listed on the active list; they move to the
  expired archive with their expiry date.
- No third-party tracker or codes site is ever named in page copy.
- Redeem buttons link only to HoYoverse's official redemption page.
