<p align="center"><img src="assets/img/logo.png" width="84" alt="iGaming &amp; Crypto Insights logo"></p>

<h1 align="center">iGaming &amp; Crypto Insights</h1>

<p align="center">Plain-English guides on iGaming platforms, crypto payments and iGaming SaaS.<br>
<a href="https://igamingcryptoinsights.github.io/"><strong>Visit the site</strong></a> ·
<a href="https://igamingcryptoinsights.github.io/guides.html">All guides</a> ·
<a href="https://igamingcryptoinsights.github.io/glossary.html">Glossary</a> ·
<a href="https://github.com/igamingcryptoinsights/igamingcryptoinsights.github.io/issues">Suggest a topic</a></p>

## Provably fair verifier

A free tool that checks a revealed server seed against its hash and replays the round.

- Hi-lo card draws from 1 to 52 cards
- Case openings with your own item list and ticket range
- HMAC-SHA-256 and HMAC-SHA-512, with three message formats
- Runs in the browser and sends nothing to a server

**[Open the verifier](https://igamingcryptoinsights.github.io/provably-fair-verifier.html)** · [Read the code](assets/js/provably-fair.js) · [See the tests](tests/provably-fair.test.mjs)

```js
import { checkCommitment, hiLoCards } from './assets/js/provably-fair.js';

const { matches } = await checkCommitment(serverSeed, hashShownBeforeBet);
const { cards } = await hiLoCards({ serverSeed, clientSeed, nonce: 1 }, 5);
```

## News

All stories are on the [news page](https://igamingcryptoinsights.github.io/news.html) and in the [RSS feed](https://igamingcryptoinsights.github.io/feed.xml).

- [Bally's Intralot takes on William Hill owner Evoke](https://igamingcryptoinsights.github.io/ballys-intralot-evoke-takeover-william-hill.html)
- [Kalshi held in contempt in Washington state](https://igamingcryptoinsights.github.io/kalshi-contempt-washington-state.html)
- [Wisconsin signs mobile betting deals with five tribes](https://igamingcryptoinsights.github.io/wisconsin-mobile-sports-betting-tribal-deal.html)
- [Australia's new gambling rules start](https://igamingcryptoinsights.github.io/australia-gambling-rules-january-2027.html)
- [China's cross-border gambling rules now cover crypto](https://igamingcryptoinsights.github.io/china-cross-border-gambling-crypto-rules.html)
- [iGaming news: 24 to 31 December 2026](https://igamingcryptoinsights.github.io/igaming-news-roundup-31-december-2026.html)

## Guides

### Betting and industry

- [12 gambling law changes to plan for in 2027](https://igamingcryptoinsights.github.io/gambling-law-changes-2027.html)
- [Prediction markets vs sports betting](https://igamingcryptoinsights.github.io/prediction-markets-vs-sports-betting.html)
- [How bookmakers set odds and make money](https://igamingcryptoinsights.github.io/how-bookmakers-set-odds.html)
- [12 types of sports bets explained](https://igamingcryptoinsights.github.io/types-of-sports-bets.html)
- [iGaming events in 2027 by date](https://igamingcryptoinsights.github.io/igaming-events-2027.html)

### Platforms and payments

| Crypto payments | iGaming platforms |
| --- | --- |
| [Hot and cold wallets](https://igamingcryptoinsights.github.io/hot-wallet-vs-cold-wallet-crypto-casino.html) | [Wagering requirements](https://igamingcryptoinsights.github.io/casino-wagering-requirements-explained.html) |
| [Blockchain confirmations](https://igamingcryptoinsights.github.io/blockchain-confirmations-casino-deposits.html) | [Affiliate commission models](https://igamingcryptoinsights.github.io/igaming-affiliate-commission-models.html) |
| [USDT vs USDC](https://igamingcryptoinsights.github.io/usdt-vs-usdc-for-igaming.html) | [Player account management](https://igamingcryptoinsights.github.io/player-account-management-pam-igaming.html) |
| [KYC and AML](https://igamingcryptoinsights.github.io/crypto-casino-kyc-aml.html) | [Game aggregators](https://igamingcryptoinsights.github.io/casino-game-aggregators-explained.html) |
| [Crypto payments](https://igamingcryptoinsights.github.io/crypto-payments-for-igaming.html) | [Licences compared](https://igamingcryptoinsights.github.io/igaming-licences-compared.html) |
| [Provably fair games](https://igamingcryptoinsights.github.io/provably-fair-explained.html) | [Platform models](https://igamingcryptoinsights.github.io/igaming-platform-models.html) |
| | [GGR, NGR and key metrics](https://igamingcryptoinsights.github.io/igaming-metrics-ggr-ngr.html) |

## Repository structure

```text
_data/site.json              Titles, summaries, dates and related guides
_guides/crypto-payments/     Crypto payment guides
_guides/igaming-platforms/   Platform, licensing and metrics guides
_guides/betting-industry/    Betting guides, law changes and events
_guides/news/                News stories, one event per page
_pages/                      About, glossary and topic hubs
_tools/                      Interactive tools
assets/css, js, img          Styles, scripts and images
scripts/                     Build, audit and share image scripts
tests/                       Verifier tests
```

Every page has a `permalink`, so its public URL stays the same whichever folder it is in.

## Contributing

Corrections and topic suggestions are welcome as [issues](https://github.com/igamingcryptoinsights/igamingcryptoinsights.github.io/issues). To edit or add a page, see [CONTRIBUTING.md](CONTRIBUTING.md).

## Licence

The code, including the verifier, is released under the [MIT Licence](LICENSE). The guide text, images and logo are © 2026 iGaming & Crypto Insights, all rights reserved.

---

18+. Educational content only, not legal, financial or investment advice.
