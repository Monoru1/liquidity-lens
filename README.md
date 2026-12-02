# Liquidity Lens · Long Tail

**Track: Trading & Financial Markets.** Liquidity Lens answers a pre-trade question: given two real SOL/USDC markets and one amount, how much SOL would each pool return, and where does the difference come from? It is deliberately read-only.

## Run locally

Requires Python 3.10+ and curl. No account or API key is needed for the default public path.

```sh
python3 server.py
# Open http://127.0.0.1:8765 and click Refresh market data
node test.cjs
```

Open `Liquidity-Lens-v2.html` directly for a standalone offline preview. It clearly labels its saved snapshot; data refresh requires the included server. The server permits only its home page, health check, and read-only snapshot API. Network access is needed for market refresh.

## How CoinGecko is used

At refresh, a fixed read-only request to CoinGecko's official, free public MCP calls its On-Chain multiple-pools endpoint. It retrieves each candidate pool's SOL/USDC reference price and USD liquidity. Price is used as the independent reference for the execution gap, and liquidity is visible in the comparison. If a valid competition API key is configured voluntarily, the app uses the corresponding CoinGecko REST endpoint instead. Never put a key into the HTML, client code, screenshots, repository or video.

- [CoinGecko public MCP](https://mcp.api.coingecko.com/)
- [Official multiple-pools endpoint](https://docs.coingecko.com/reference/pools-addresses)
- Each market links to its public pool record on GeckoTerminal.

## How Solana is used

Two actual Solana mainnet Raydium AMM v4 pool addresses are queried for reserves and fee. The application rejects a different pair or pool program instead of applying the wrong model. The venue data and CoinGecko reference are fetched independently and timestamped. Timestamp means received from the provider, not a guarantee of upstream slot freshness. A 15-second cache is disclosed. A failed refresh explicitly shows the last valid snapshot and does not change its timestamp. No order placement, wallet, signing or permission to move money is present.

## Model and limitations

For quote reserve x, base reserve y, quantity q and fee f, the model uses a=q(1−f), estimates output ya/(x+a), and separates qf from the difference between fee-adjusted input and output valued at the reserve ratio. The chart plots that latter cost as a share of the original input. The reference gap can additionally reflect different snapshot timing, and is not equal to pool curve cost. The one-percent marker is a planning threshold, not an investment recommendation or an executable price. No network fees, rounding, aggregator routing, future price movements, concentrated-liquidity pools, or post-trade fill records are included.

## Private review deliverables

Open the MP4 to see a real refresh, the two amounts, the impact curve and source links. The screenshots in this package are from the locally running app. Nothing has been published, deployed publicly, or submitted. The required public GitHub repository, live hosted app, unlisted video and contest entry are separate release steps.
