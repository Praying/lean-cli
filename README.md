# LEAN CLI — local edition

This fork runs LEAN on your machine. No QuantConnect account, organization, API token, or project sync is required. The CLI and terminal UI only operate on local projects. Existing workspaces can keep their `lean.json` and project files; legacy account and cloud IDs are ignored for execution.

## Installation

Use the Linux .NET 10 SDK and uv. Keep `Lean`, `lean-cli` and the six brokerage forks (`Lean.Brokerages.Binance`, `Lean.Brokerages.ByBit`, `Lean.Brokerages.Coinbase`, `Lean.Brokerages.dYdX`, `Lean.Brokerages.Kraken`, `Lean.Brokerages.OANDA`) side by side on `dev`. From this CLI checkout:

```sh
uv tool install --python 3.12 -e .
../Lean/Local/build.sh
lean config set lean-root "$(realpath ../Lean)"
```

With `lean-root` set, `lean init` copies `Data` and `Launcher/config.json` from that checkout. Backtest, live deploy, optimization, reports and Python research run on the host, without Docker. Use trusted projects only: native algorithms execute as your user. The engine Python environment is `Lean/Local/.venv`, separate from the CLI. Install any extra strategy packages there. PDF reports use WeasyPrint and need Pango and fonts.

For Docker, use `lean build` to build both images and select them explicitly with `--image lean-local:dev` or `--image lean-local-research:dev`. These tags are never pulled. The slim images share layers and omit the SDK; C# compilation uses the host SDK. `--detach` requires Docker. Without `lean-root`, initialization retains the public GitHub sample download and engine commands default to Docker. See `Lean/Local/README.md` for offline examples and limitations.

## Usage

In an empty workspace, run:

```sh
lean init --language python
lean project-create "My Project"
lean backtest "My Project"
lean research "My Project"
```

Use `lean ui` to browse local projects and backtest results. To start a local **paper** deployment without a brokerage account:

```sh
lean live deploy "My Project" --brokerage "Paper Trading" --data-provider-live "Custom data only"
```

This feed does not supply market prices. Use your own custom data or select a third-party feed for live quotes. Deployment state comes from the project's local `live/` directory. `lean project-delete` deletes a local project directory, not a remote project.

Provider options are bundled with the CLI. The native build and both local images include Binance, Bybit, Coinbase Advanced Trade, dYdX, Kraken and Oanda. `lean data download` uses Docker and prefers the matching local fork’s download specification when `lean-root` is set. For other providers, use `--image` to select a compatible LEAN image with the required plugins already installed. The CLI does not install QuantConnect marketplace modules or obtain OAuth tokens through QuantConnect. Provider credentials and any independent plugin requirements still apply. Use `--no-update` with an existing image to skip image updates where supported.

Local encryption stores a random salt in the project's `config.json`; keep this file with your encrypted sources and retain the key separately. To decrypt a legacy project, keep the original workspace organization ID in `lean.json` for local key derivation. It is not sent to a server.

## CLI Configurations

The following CLI configurations are available. Use the [`lean config list`](#lean-config-list) command to list them at any time.

<!-- configuration table start -->
| Key | Description |
| --- | --- |
| `lean-root` | Absolute path to a built local Lean checkout. Use --image for Docker. |
| `default-language` | The default language used when creating new projects (allowed values: python, csharp). |
| `engine-image` | The Docker image used when running the LEAN engine (lean-local:dev if not set). |
| `research-image` | The Docker image used when running the research environment (lean-local-research:dev if not set). |
<!-- configuration table end -->

## Commands

*Note: the readme only contains the `--help` text of all commands. Visit the [documentation website](https://www.lean.io/docs/v2/lean-cli/key-concepts/getting-started) for more comprehensive documentation.*

<!-- commands start -->
- [`lean backtest`](#lean-backtest)
- [`lean build`](#lean-build)
- [`lean config get`](#lean-config-get)
- [`lean config list`](#lean-config-list)
- [`lean config set`](#lean-config-set)
- [`lean config unset`](#lean-config-unset)
- [`lean create-project`](#lean-create-project)
- [`lean data download`](#lean-data-download)
- [`lean data generate`](#lean-data-generate)
- [`lean decrypt`](#lean-decrypt)
- [`lean delete-project`](#lean-delete-project)
- [`lean encrypt`](#lean-encrypt)
- [`lean init`](#lean-init)
- [`lean library add`](#lean-library-add)
- [`lean library remove`](#lean-library-remove)
- [`lean live`](#lean-live)
- [`lean live add-security`](#lean-live-add-security)
- [`lean live cancel-order`](#lean-live-cancel-order)
- [`lean live command`](#lean-live-command)
- [`lean live deploy`](#lean-live-deploy)
- [`lean live liquidate`](#lean-live-liquidate)
- [`lean live stop`](#lean-live-stop)
- [`lean live submit-order`](#lean-live-submit-order)
- [`lean live update-order`](#lean-live-update-order)
- [`lean logs`](#lean-logs)
- [`lean object-store delete`](#lean-object-store-delete)
- [`lean object-store get`](#lean-object-store-get)
- [`lean object-store list`](#lean-object-store-list)
- [`lean object-store ls`](#lean-object-store-ls)
- [`lean object-store properties`](#lean-object-store-properties)
- [`lean object-store set`](#lean-object-store-set)
- [`lean optimize`](#lean-optimize)
- [`lean project-create`](#lean-project-create)
- [`lean project-delete`](#lean-project-delete)
- [`lean report`](#lean-report)
- [`lean research`](#lean-research)
- [`lean ui`](#lean-ui)

### `lean backtest`

Backtest a project locally with native binaries or Docker.

```
Usage: lean backtest [OPTIONS] PROJECT

  Backtest a project locally with native binaries or Docker.

  If PROJECT is a directory, the algorithm in the main.py or Main.cs file inside it will be executed.
  If PROJECT is a file, the algorithm in the specified file will be executed.

  Go to the following url to learn how to debug backtests locally using the Lean CLI:
  https://www.lean.io/docs/v2/lean-cli/backtesting/debugging

  With lean-root configured, run native binaries unless --image is supplied. You can override this using the --image
  option. Alternatively you can set the default engine image for all commands using `lean config set engine-image
  <image>`.

Options:
  --output DIRECTORY              Directory to store results in (defaults to PROJECT/backtests/TIMESTAMP)
  -d, --detach                    Run the backtest in a detached Docker container and return immediately
  --debug [pycharm|ptvsd|debugpy|vsdbg|rider|local-platform]
                                  Enable a certain debugging method (see --help for more information)
  --data-provider-historical [Interactive Brokers|Oanda|Bitfinex|Coinbase Advanced Trade|Binance|Kraken|IQFeed|Polygon|FactSet|AlphaVantage|CoinApi|ThetaData|Local|Quant Bridge|Bybit|Alpaca|Eze|dYdX|Databento|Webull|Public|eToro]
                                  Update the Lean configuration file to retrieve data from the given historical provider
  --ib-user-name TEXT             Your Interactive Brokers username
  --ib-account TEXT               Your Interactive Brokers account id
  --ib-password TEXT              Your Interactive Brokers password
  --ib-host TEXT                  External Interactive Brokers Gateway Host (Optional).
  --ib-port TEXT                  External Interactive Brokers Gateway Port (Optional).
  --ib-weekly-restart-utc-time TEXT
                                  Weekly restart UTC time (hh:mm:ss). Each week on Sunday your algorithm is restarted at
                                  this time, and will require 2FA verification. This is required by Interactive Brokers.
                                  Use this option explicitly to override the default value. (Optional).
  --oanda-account-id TEXT         Your OANDA account id
  --oanda-access-token TEXT       Your OANDA API token
  --oanda-environment [Practice|Trade]
                                  The environment to run in, Practice for fxTrade Practice, Trade for fxTrade
  --bitfinex-api-key TEXT         Your Bitfinex API key
  --bitfinex-api-secret TEXT      Your Bitfinex API secret
  --coinbase-api-name TEXT        Your Coinbase Advanced Trade API name from file.
  --coinbase-api-private-key TEXT
                                  Your Coinbase Advanced Trade API private key from file.
  --binance-exchange-name [Binance|BinanceUS|Binance-USDM-Futures|Binance-COIN-Futures]
                                  Binance exchange name [Binance, BinanceUS, Binance-USDM-Futures, Binance-COIN-Futures]
  --binance-api-key TEXT          Your Binance API key
  --binanceus-api-key TEXT        Your Binance API key
  --binance-api-secret TEXT       Your Binance API secret
  --binanceus-api-secret TEXT     Your Binance API secret
  --kraken-api-key TEXT           Your Kraken API key
  --kraken-api-secret TEXT        Your Kraken API secret
  --kraken-verification-tier [Starter|Intermediate|Pro]
                                  Your Kraken Verification Tier
  --iqfeed-iqconnect TEXT         The path to the IQConnect binary
  --iqfeed-username TEXT          Your IQFeed username
  --iqfeed-password TEXT          Your IQFeed password
  --iqfeed-version TEXT           The product version of your IQFeed developer account
  --iqfeed-host TEXT              The IQFeed host address (Optional).
  --polygon-api-key TEXT          Your Polygon.io API Key
  --polygon-license-type [Individual|Business]
                                  Select your Polygon.io subscription plan (Optional).
  --factset-auth-config-file FILE
                                  The path to the FactSet authentication configuration file
  --alpha-vantage-api-key TEXT    Your Alpha Vantage Api Key
  --alpha-vantage-price-plan [Free|Plan30|Plan75|Plan150|Plan300|Plan600|Plan1200]
                                  Your Alpha Vantage Premium API Key plan
  --coinapi-api-key TEXT          Your coinapi.io Api Key
  --coinapi-product [Free|Startup|Streamer|Professional|Enterprise]
                                  CoinApi pricing plan (https://www.coinapi.io/market-data-api/pricing)
  --thetadata-ws-url TEXT         The ThetaData host address (Optional).
  --thetadata-rest-url TEXT       The ThetaData host address (Optional).
  --thetadata-subscription-plan [Free|Value|Standard|Pro]
                                  Your ThetaData subscription price plan
  --quant-bridge-connection-type [DAPI|SAPI]
                                  Quant Bridge Connection Type [DAPI, SAPI]
  --quant-bridge-environment [Production|Beta]
                                  The environment to run in
  --quant-bridge-server-host TEXT
                                  The host of the Quant Bridge server
  --quant-bridge-server-port INTEGER
                                  The port of the Quant Bridge server
  --quant-bridge-openfigi-api-key TEXT
                                  The Open FIGI API key to use for mapping options
  --quant-bridge-server-auth-id TEXT
                                  The Auth ID of the Quant Bridge server
  --bybit-api-key TEXT            Your Bybit API key
  --bybit-api-secret TEXT         Your Bybit API secret
  --alpaca-environment [live|paper]
                                  Whether Live or Paper environment should be used
  --alpaca-api-key TEXT           Your Alpaca Api Key
  --alpaca-api-secret TEXT        Your Alpaca Api Secret
  --eze-domain TEXT               Examples (broker provided): LIGHTSPEED, LIGHTSPEEDDELAY
  --eze-locale TEXT               Examples (broker provided): GLOBAL, AMERICAS, LIVE, DELAYED
  --eze-user-name TEXT            Your Eze Brokers username
  --eze-password TEXT             Your Eze Brokers password
  --dydx-private-key-hex TEXT     Your dYdX API private key in hex format
  --dydx-address TEXT             Your dYdX wallet address
  --dydx-subaccount-number INTEGER
                                  Your dYdX subaccount number
  --databento-api-key TEXT        Your Databento.com API Key
  --webull-environment [live|paper]
                                  Whether Live or Paper environment should be used
  --webull-app-key TEXT           Your Webull App Key
  --webull-app-secret TEXT        Your Webull App Secret
  --webull-account-id TEXT        Your Webull account id
  --webull-use-2fa BOOLEAN        Whether two-factor authentication (2FA) should be used (Optional).
  --public-secret-key TEXT        Your Public.com API secret key
  --public-account-number TEXT    Your Public.com account number. Public lets you have more than one account, so this
                                  picks which one to trade.
  --etoro-api-key TEXT            Your eToro API key
  --etoro-user-key TEXT           Your eToro user key
  --etoro-environment [real|demo]
                                  Whether the real or the demo eToro account should be used; the key pair must be
                                  created for that account
  --release                       Compile C# projects in release configuration instead of debug
  --image TEXT                    The LEAN engine image to use (defaults to lean-local:dev)
  --python-venv TEXT              The path of the python virtual environment to be used
  --update                        Pull the LEAN engine image before running the backtest
  --backtest-name TEXT            Backtest name
  --extra-docker-config TEXT      Extra docker configuration as a JSON string. For more information https://docker-
                                  py.readthedocs.io/en/stable/containers.html
  --no-update                     Use the local LEAN engine image instead of pulling the latest version
  --parameter <TEXT TEXT>...      Key-value pairs to pass as backtest parameters. Values can be string, int, or float.
                                  Example: --parameter symbol AAPL --parameter period 10 --parameter threshold 0.05
  --lean-config FILE              The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose                       Enable debug logging
  --help                          Show this message and exit.
```

_See code: [lean/commands/backtest.py](lean/commands/backtest.py)_

### `lean build`

Build the configured Lean checkout and local brokerage plugins.

```
Usage: lean build [OPTIONS] [ROOT]

  Build the configured Lean checkout and local brokerage plugins.

  ROOT can be the checkout or its parent. If omitted, use lean-root or the current directory. Older checkouts without
  Local/build.sh use their own foundation Dockerfile.

Options:
  --tag TEXT  Image tag (dev for a local checkout)
  --verbose   Enable debug logging
  --help      Show this message and exit.
```

_See code: [lean/commands/build.py](lean/commands/build.py)_

### `lean config get`

Get the current value of a configurable option.

```
Usage: lean config get [OPTIONS] KEY

  Get the current value of a configurable option.

  Run `lean config list` to show all available options.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/config/get.py](lean/commands/config/get.py)_

### `lean config list`

List the configurable options and their current values.

```
Usage: lean config list [OPTIONS]

  List the configurable options and their current values.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/config/list.py](lean/commands/config/list.py)_

### `lean config set`

Set a configurable option.

```
Usage: lean config set [OPTIONS] KEY VALUE

  Set a configurable option.

  Run `lean config list` to show all available options.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/config/set.py](lean/commands/config/set.py)_

### `lean config unset`

Unset a configurable option.

```
Usage: lean config unset [OPTIONS] KEY

  Unset a configurable option.

  Run `lean config list` to show all available options.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/config/unset.py](lean/commands/config/unset.py)_

### `lean create-project`

Alias for 'project-create'

```
Usage: lean create-project [OPTIONS] NAME

  Create a new project containing starter code.

  If NAME is a path containing subdirectories those will be created automatically.

  The default language can be set using `lean config set default-language python/csharp`.

Options:
  -l, --language [python|csharp]  The language of the project to create
  --verbose                       Enable debug logging
  --help                          Show this message and exit.
```

_See code: [lean/commands/create_project.py](lean/commands/create_project.py)_

### `lean data download`

Download historical data with a third-party provider installed in the local LEAN image.

```
Usage: lean data download [OPTIONS]

  Download historical data with a third-party provider installed in the local LEAN image.

Options:
  --data-provider-historical [Interactive Brokers|Oanda|Bitfinex|Coinbase Advanced Trade|Binance|Kraken|IQFeed|Polygon|FactSet|AlphaVantage|CoinApi|ThetaData|Quant Bridge|Bybit|Alpaca|Eze|dYdX|Databento|Webull|Public|eToro]
                                  The name of the downloader data provider.
  --ib-user-name TEXT             Your Interactive Brokers username
  --ib-account TEXT               Your Interactive Brokers account id
  --ib-password TEXT              Your Interactive Brokers password
  --ib-host TEXT                  External Interactive Brokers Gateway Host (Optional).
  --ib-port TEXT                  External Interactive Brokers Gateway Port (Optional).
  --ib-weekly-restart-utc-time TEXT
                                  Weekly restart UTC time (hh:mm:ss). Each week on Sunday your algorithm is restarted at
                                  this time, and will require 2FA verification. This is required by Interactive Brokers.
                                  Use this option explicitly to override the default value. (Optional).
  --oanda-account-id TEXT         Your OANDA account id
  --oanda-access-token TEXT       Your OANDA API token
  --oanda-environment [Practice|Trade]
                                  The environment to run in, Practice for fxTrade Practice, Trade for fxTrade
  --bitfinex-api-key TEXT         Your Bitfinex API key
  --bitfinex-api-secret TEXT      Your Bitfinex API secret
  --coinbase-api-name TEXT        Your Coinbase Advanced Trade API name from file.
  --coinbase-api-private-key TEXT
                                  Your Coinbase Advanced Trade API private key from file.
  --binance-exchange-name [Binance|BinanceUS|Binance-USDM-Futures|Binance-COIN-Futures]
                                  Binance exchange name [Binance, BinanceUS, Binance-USDM-Futures, Binance-COIN-Futures]
  --binance-api-key TEXT          Your Binance API key
  --binanceus-api-key TEXT        Your Binance API key
  --binance-api-secret TEXT       Your Binance API secret
  --binanceus-api-secret TEXT     Your Binance API secret
  --kraken-api-key TEXT           Your Kraken API key
  --kraken-api-secret TEXT        Your Kraken API secret
  --kraken-verification-tier [Starter|Intermediate|Pro]
                                  Your Kraken Verification Tier
  --iqfeed-iqconnect TEXT         The path to the IQConnect binary
  --iqfeed-username TEXT          Your IQFeed username
  --iqfeed-password TEXT          Your IQFeed password
  --iqfeed-version TEXT           The product version of your IQFeed developer account
  --iqfeed-host TEXT              The IQFeed host address (Optional).
  --polygon-api-key TEXT          Your Polygon.io API Key
  --polygon-license-type [Individual|Business]
                                  Select your Polygon.io subscription plan (Optional).
  --factset-auth-config-file FILE
                                  The path to the FactSet authentication configuration file
  --alpha-vantage-api-key TEXT    Your Alpha Vantage Api Key
  --alpha-vantage-price-plan [Free|Plan30|Plan75|Plan150|Plan300|Plan600|Plan1200]
                                  Your Alpha Vantage Premium API Key plan
  --coinapi-api-key TEXT          Your coinapi.io Api Key
  --coinapi-product [Free|Startup|Streamer|Professional|Enterprise]
                                  CoinApi pricing plan (https://www.coinapi.io/market-data-api/pricing)
  --thetadata-ws-url TEXT         The ThetaData host address (Optional).
  --thetadata-rest-url TEXT       The ThetaData host address (Optional).
  --thetadata-subscription-plan [Free|Value|Standard|Pro]
                                  Your ThetaData subscription price plan
  --quant-bridge-connection-type [DAPI|SAPI]
                                  Quant Bridge Connection Type [DAPI, SAPI]
  --quant-bridge-environment [Production|Beta]
                                  The environment to run in
  --quant-bridge-server-host TEXT
                                  The host of the Quant Bridge server
  --quant-bridge-server-port INTEGER
                                  The port of the Quant Bridge server
  --quant-bridge-openfigi-api-key TEXT
                                  The Open FIGI API key to use for mapping options
  --quant-bridge-server-auth-id TEXT
                                  The Auth ID of the Quant Bridge server
  --bybit-api-key TEXT            Your Bybit API key
  --bybit-api-secret TEXT         Your Bybit API secret
  --alpaca-environment [live|paper]
                                  Whether Live or Paper environment should be used
  --alpaca-api-key TEXT           Your Alpaca Api Key
  --alpaca-api-secret TEXT        Your Alpaca Api Secret
  --eze-domain TEXT               Examples (broker provided): LIGHTSPEED, LIGHTSPEEDDELAY
  --eze-locale TEXT               Examples (broker provided): GLOBAL, AMERICAS, LIVE, DELAYED
  --eze-user-name TEXT            Your Eze Brokers username
  --eze-password TEXT             Your Eze Brokers password
  --dydx-private-key-hex TEXT     Your dYdX API private key in hex format
  --dydx-address TEXT             Your dYdX wallet address
  --dydx-subaccount-number INTEGER
                                  Your dYdX subaccount number
  --databento-api-key TEXT        Your Databento.com API Key
  --webull-environment [live|paper]
                                  Whether Live or Paper environment should be used
  --webull-app-key TEXT           Your Webull App Key
  --webull-app-secret TEXT        Your Webull App Secret
  --webull-account-id TEXT        Your Webull account id
  --webull-use-2fa BOOLEAN        Whether two-factor authentication (2FA) should be used (Optional).
  --public-secret-key TEXT        Your Public.com API secret key
  --public-account-number TEXT    Your Public.com account number. Public lets you have more than one account, so this
                                  picks which one to trade.
  --etoro-api-key TEXT            Your eToro API key
  --etoro-user-key TEXT           Your eToro user key
  --etoro-environment [real|demo]
                                  Whether the real or the demo eToro account should be used; the key pair must be
                                  created for that account
  --data-type [Trade|Quote|Bulk|Universe|OpenInterest]
                                  Specify the type of historical data
  --resolution [Tick|Second|Minute|Hour|Daily]
                                  Specify the resolution of the historical data
  --security-type [Equity|Index|Forex|Cfd|Future|Crypto|CryptoFuture|Option|IndexOption|Commodity|FutureOption]
                                  Specify the security type of the historical data
  --market TEXT                   Specify the market name for tickers (e.g., 'USA', 'NYMEX', 'Binance') (if not provided
                                  or empty the default market for the requested security type will be used)
  --ticker TEXT                   Specify comma separated list of tickers to use for historical data request.
  --start TEXT                    Specify the start date for the historical data request in the format yyyyMMdd.
  --end TEXT                      Specify the end date for the historical data request in the format yyyyMMdd. (defaults
                                  to today)
  --image TEXT                    The LEAN engine image to use (defaults to lean-local:dev)
  --update                        Pull the LEAN engine image before running the Downloader Data Provider
  --no-update                     Use the local LEAN engine image instead of pulling the latest version
  --lean-config FILE              The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose                       Enable debug logging
  --help                          Show this message and exit.
```

_See code: [lean/commands/data/download.py](lean/commands/data/download.py)_

### `lean data generate`

Generate random market data.

```
Usage: lean data generate [OPTIONS]

  Generate random market data.

  This uses the random data generator in LEAN to generate realistic market data using a Brownian motion model.
  This generator supports the following security types, tick types and resolutions:
  | Security type | Generated tick types | Supported resolutions                |
  | ------------- | -------------------- | ------------------------------------ |
  | Equity        | Trade                | Tick, Second, Minute, Hour and Daily |
  | Forex         | Quote                | Tick, Second, Minute, Hour and Daily |
  | CFD           | Quote                | Tick, Second, Minute, Hour and Daily |
  | Future        | Trade and Quote      | Tick, Second, Minute, Hour and Daily |
  | Crypto        | Trade and Quote      | Tick, Second, Minute, Hour and Daily |
  | Option        | Trade and Quote      | Minute                               |

  The following data densities are available:
  - Dense: at least one data point per resolution step.
  - Sparse: at least one data point per 5 resolution steps.
  - VerySparse: at least one data point per 50 resolution steps.

  Example which generates minute data for 100 equity symbols since 2015-01-01:
  $ lean data generate --start=20150101 --symbol-count=100

  Example which generates daily data for 100 crypto symbols since 2015-01-01:
  $ lean data generate --start=20150101 --symbol-count=100 --security-type=Crypto --resolution=Daily

  By default the local LEAN runtime image is used. You can override this using the --image option. Alternatively you can
  set the default engine image for all commands using `lean config set engine-image <image>`.

Options:
  --start [yyyyMMdd]              Start date for the data to generate in yyyyMMdd format  [required]
  --end [yyyyMMdd]                End date for the data to generate in yyyyMMdd format (defaults to today)
  --symbol-count INTEGER RANGE    The number of symbols to generate data for  [x>=0]
  --tickers TEXT                  Comma separated list of tickers to use for generated data
  --security-type [Equity|Forex|Cfd|Future|Crypto|Option]
                                  The security type to generate data for (defaults to Equity)
  --resolution [Tick|Second|Minute|Hour|Daily]
                                  The resolution of the generated data (defaults to Minute)
  --data-density [Dense|Sparse|VerySparse]
                                  The density of the generated data (defaults to Dense)
  --include-coarse BOOLEAN        Whether coarse universe data should be generated for Equity data (defaults to True)
  --market TEXT                   The market to generate data for (defaults to standard market for the security type)
  --quote-trade-ratio FLOAT       The ratio of generated quotes to generated trades. Values larger than 1 mean more
                                  quotes than trades. Only used for Option, Future and Crypto (defaults to 1)
  --random-seed INTEGER RANGE     The random number generator seed. Defaults to None, which means no seed will be used
                                  [x>=0]
  --ipo-percentage FLOAT          The probability each equity generated will have an IPO event. Note that this is not
                                  the total probability for all symbols generated. Only used for Equity (defaults to
                                  5.0)
  --rename-percentage FLOAT       The probability each equity generated will have a rename event. Note that this is not
                                  the total probability for all symbols generated. Only used for Equity (defaults to
                                  30.0)
  --splits-percentage FLOAT       The probability each equity generated will have a stock split event. Note that this is
                                  not the total probability for all symbols generated. Only used for Equity (defaults to
                                  15.0)
  --dividends-percentage FLOAT    The probability each equity generated will have dividends. Note that this is not the
                                  probability for all symbols genearted. Only used for Equity (defaults to 60.0)
  --dividend-every-quarter-percentage FLOAT
                                  The probability each equity generated will have a dividend event every quarter. Note
                                  that this is not the total probability for all symbols generated. Only used for Equity
                                  (defaults to 30.0)
  --option-price-engine TEXT      The stochastic process, and returns new pricing engine to run calculations for that
                                  option (defaults to BaroneAdesiWhaleyApproximationEngine)
  --volatility-model-resolution [Tick|Second|Minute|Hour|Daily]
                                  The volatility model period span (defaults to Daily)
  --chain-symbol-count INTEGER RANGE
                                  The size of the option chain (defaults to 10)  [x>=0]
  --image TEXT                    The LEAN engine image to use (defaults to lean-local:dev)
  --update                        Pull the LEAN engine image before running the generator
  --lean-config FILE              The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose                       Enable debug logging
  --help                          Show this message and exit.
```

_See code: [lean/commands/data/generate.py](lean/commands/data/generate.py)_

### `lean decrypt`

Decrypt your local project using the specified decryption key.

```
Usage: lean decrypt [OPTIONS] PROJECT

  Decrypt your local project using the specified decryption key.

Options:
  --key FILE  Path to the decryption key to use
  --verbose   Enable debug logging
  --help      Show this message and exit.
```

_See code: [lean/commands/decrypt.py](lean/commands/decrypt.py)_

### `lean delete-project`

Alias for 'project-delete'

```
Usage: lean delete-project [OPTIONS] PROJECT

  Delete a local project by directory path.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/delete_project.py](lean/commands/delete_project.py)_

### `lean encrypt`

Encrypt your local project using the specified encryption key.

```
Usage: lean encrypt [OPTIONS] PROJECT

  Encrypt your local project using the specified encryption key.

Options:
  --key FILE  Path to the encryption key to use
  --verbose   Enable debug logging
  --help      Show this message and exit.
```

_See code: [lean/commands/encrypt.py](lean/commands/encrypt.py)_

### `lean init`

Scaffold a Lean configuration file and data directory.

```
Usage: lean init [OPTIONS]

  Scaffold a Lean configuration file and data directory.

Options:
  -l, --language [python|csharp]  The default language to use for new projects
  --verbose                       Enable debug logging
  --help                          Show this message and exit.
```

_See code: [lean/commands/init.py](lean/commands/init.py)_

### `lean library add`

Add a custom library to a project.

```
Usage: lean library add [OPTIONS] PROJECT NAME

  Add a custom library to a project.

  PROJECT must be the path to the project.

  NAME must be either the name of a NuGet package (for C# projects), a PyPI package (for Python projects), or a path to
  a Lean CLI library.

  If --version is not given, and the library is a NuGet or PyPI package the package, it is pinned to the latest
  compatible version. For C# projects, this is the latest available version. For Python projects, this is the latest
  version compatible with Python 3.8 (which is what the Docker images use). For Lean CLI library projects, this is
  ignored.

  Custom C# libraries are added to your project's .csproj file, which is then restored if dotnet is on your PATH and the
  --no-local flag has not been given.

  Custom Python libraries are added to your project's requirements.txt file and are installed in your local Python
  environment so you get local autocomplete for the library. The last step can be skipped with the --no-local flag.

  C# example usage:
  $ lean library add "My CSharp Project" Microsoft.ML
  $ lean library add "My CSharp Project" Microsoft.ML --version 1.5.5
  $ lean library add "My CSharp Project" "Library/My CSharp Library"

  Python example usage:
  $ lean library add "My Python Project" tensorflow
  $ lean library add "My Python Project" tensorflow --version 2.5.0
  $ lean library add "My Python Project" "Library/My Python Library"

Options:
  --version TEXT  The version of the library to add (defaults to latest compatible version)
  --no-local      Skip making changes to your local environment
  --verbose       Enable debug logging
  --help          Show this message and exit.
```

_See code: [lean/commands/library/add.py](lean/commands/library/add.py)_

### `lean library remove`

Remove a custom library from a project.

```
Usage: lean library remove [OPTIONS] PROJECT NAME

  Remove a custom library from a project.

  PROJECT must be the path to the project directory.

  NAME must be either the name of the NuGet package (for C# projects), the PyPI package (for Python projects), or the
  path to the Lean CLI library to remove.

  Custom C# libraries are removed from the project's .csproj file, which is then restored if dotnet is on your PATH and
  the --no-local flag has not been given.

  Custom Python libraries are removed from the project's requirements.txt file.

  C# example usage:
  $ lean library remove "My CSharp Project" Microsoft.ML

  Python example usage:
  $ lean library remove "My Python Project" tensorflow

Options:
  --no-local  Skip making changes to your local environment
  --verbose   Enable debug logging
  --help      Show this message and exit.
```

_See code: [lean/commands/library/remove.py](lean/commands/library/remove.py)_

### `lean live`

Interact with the local machine.

```
Usage: lean live [OPTIONS] COMMAND [ARGS]...

  Interact with the local machine.

Options:
  --help  Show this message and exit.

Commands:
  add-security  Represents a command to add a security to the algorithm.
  cancel-order  Represents a command to cancel a specific order by id.
  command       Send a command to a local running live trading project.
  deploy        Start live trading a project locally with native binaries or Docker.
  liquidate     Liquidate the given symbol from the latest deployment of the given project.
  stop          Stop an already running local live trading project.
  submit-order  Represents a command to submit an order to the algorithm.
  update-order  Represents a command to update a specific order by id.
```

### `lean live add-security`

Represents a command to add a security to the algorithm.

```
Usage: lean live add-security [OPTIONS] PROJECT

  Represents a command to add a security to the algorithm.

Options:
  --ticker TEXT            The ticker of the symbol to add  [required]
  --market TEXT            The market of the symbol to add  [required]
  --security-type TEXT     The security type of the symbol to add  [required]
  --resolution TEXT        The resolution of the symbol to add
  --fill-data-forward      The fill forward behavior, true to fill forward, false otherwise - defaults to true
  --leverage DECIMAL       The leverage for the security, defaults to 2 for equity, 50 for forex, and 1 for everything
                           else
  --extended-market-hours  The extended market hours flag, true to allow pre/post market data, false for only in market
                           data
  --lean-config FILE       The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose                Enable debug logging
  --help                   Show this message and exit.
```

_See code: [lean/commands/live/add_security.py](lean/commands/live/add_security.py)_

### `lean live cancel-order`

Represents a command to cancel a specific order by id.

```
Usage: lean live cancel-order [OPTIONS] PROJECT

  Represents a command to cancel a specific order by id.

Options:
  --order-id INTEGER  The order id to be cancelled  [required]
  --lean-config FILE  The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose           Enable debug logging
  --help              Show this message and exit.
```

_See code: [lean/commands/live/cancel_order.py](lean/commands/live/cancel_order.py)_

### `lean live command`

Send a command to a local running live trading project.

```
Usage: lean live command [OPTIONS] PROJECT

  Send a command to a local running live trading project.

Options:
  --data TEXT         The command to send, 'str' representation of a 'dict' e.g. "{ \"target\": \"BTCUSD\",
                      \"$type\":\"MyCommand\" }"
  --lean-config FILE  The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose           Enable debug logging
  --help              Show this message and exit.
```

_See code: [lean/commands/live/command.py](lean/commands/live/command.py)_

### `lean live deploy`

Start live trading a project locally with native binaries or Docker.

```
Usage: lean live deploy [OPTIONS] PROJECT

  Start live trading a project locally with native binaries or Docker.

  If PROJECT is a directory, the algorithm in the main.py or Main.cs file inside it will be executed.
  If PROJECT is a file, the algorithm in the specified file will be executed.

  By default an interactive wizard is shown letting you configure the brokerage and live data provider to use. If
  --environment, --brokerage or --data-provider-live are given the command runs in non-interactive mode. In this mode
  the CLI does not prompt for input.

  If --environment is given it must be the name of a live environment in the Lean configuration.

  If --brokerage and --data-provider-live are given, the options specific to the given brokerage/live data provider must
  also be given. The Lean config is used as fallback when a brokerage/live data provider-specific option hasn't been
  passed in. If a required option is not given and cannot be found in the Lean config the command aborts.

  Brokerage and feed plugins must already be installed in the image. With lean-root configured, run native binaries
  unless --image is supplied. You can override this using the --image option. Alternatively you can set the default
  engine image for all commands using `lean config set engine-image <image>`.

Options:
  --environment TEXT              The environment to use
  --output DIRECTORY              Directory to store results in (defaults to PROJECT/live/TIMESTAMP)
  -d, --detach                    Run the live deployment in a detached Docker container and return immediately
  --brokerage [Paper Trading|Interactive Brokers|Tradier|Oanda|Bitfinex|Coinbase Advanced Trade|Binance|Zerodha|Samco|Quant Bridge|Trading Technologies|Kraken|Bybit|Alpaca|Eze|dYdX|Webull|Public|ClearStreet|eToro]
                                  The brokerage to use
  --data-provider-live [Interactive Brokers|Tradier|Oanda|Bitfinex|Coinbase Advanced Trade|Binance|Zerodha|Samco|Quant Bridge|Trading Technologies|Kraken|IQFeed|Polygon|CoinApi|ThetaData|Custom data only|Bybit|Alpaca|Eze|dYdX|Databento|eToro]
                                  The live data provider to use
  --data-provider-historical [Interactive Brokers|Oanda|Bitfinex|Coinbase Advanced Trade|Binance|Kraken|IQFeed|Polygon|FactSet|AlphaVantage|CoinApi|ThetaData|Local|Bybit|Alpaca|Eze|dYdX|Databento|Webull|Public|eToro]
                                  Update the Lean configuration file to retrieve data from the given historical provider
  --ib-user-name TEXT             Your Interactive Brokers username
  --ib-account TEXT               Your Interactive Brokers account id
  --ib-password TEXT              Your Interactive Brokers password
  --ib-host TEXT                  External Interactive Brokers Gateway Host (Optional).
  --ib-port TEXT                  External Interactive Brokers Gateway Port (Optional).
  --ib-weekly-restart-utc-time TEXT
                                  Weekly restart UTC time (hh:mm:ss). Each week on Sunday your algorithm is restarted at
                                  this time, and will require 2FA verification. This is required by Interactive Brokers.
                                  Use this option explicitly to override the default value. (Optional).
  --ib-financial-advisors-group-filter TEXT
                                  Use this field to filter data by a specific financial advisor group within your
                                  Interactive Brokers account. Leave blank to include all groups. (Optional).
  --tradier-account-id TEXT       Your Tradier account id
  --tradier-access-token TEXT     Your Tradier access token
  --tradier-environment [live|paper]
                                  Whether the developer sandbox should be used
  --oanda-account-id TEXT         Your OANDA account id
  --oanda-access-token TEXT       Your OANDA API token
  --oanda-environment [Practice|Trade]
                                  The environment to run in, Practice for fxTrade Practice, Trade for fxTrade
  --bitfinex-api-key TEXT         Your Bitfinex API key
  --bitfinex-api-secret TEXT      Your Bitfinex API secret
  --coinbase-api-name TEXT        Your Coinbase Advanced Trade API name from file.
  --coinbase-api-private-key TEXT
                                  Your Coinbase Advanced Trade API private key from file.
  --binance-exchange-name [Binance|BinanceUS|Binance-USDM-Futures|Binance-COIN-Futures]
                                  Binance exchange name [Binance, BinanceUS, Binance-USDM-Futures, Binance-COIN-Futures]
  --binance-api-key TEXT          Your Binance API key
  --binanceus-api-key TEXT        Your Binance API key
  --binance-api-secret TEXT       Your Binance API secret
  --binanceus-api-secret TEXT     Your Binance API secret
  --binance-use-testnet [live|paper]
                                  Whether the testnet should be used
  --zerodha-api-key TEXT          Your Kite Connect API key
  --zerodha-access-token TEXT     Your Kite Connect access token
  --zerodha-product-type [mis|cnc|nrml]
                                  MIS if you are targeting intraday products, CNC if you are targeting delivery
                                  products, NRML if you are targeting carry forward products
  --zerodha-trading-segment [equity|commodity]
                                  EQUITY if you are trading equities on NSE or BSE, COMMODITY if you are trading
                                  commodities on MCX
  --zerodha-history-subscription [true|false]
                                  Whether you have a history API subscription for Zerodha
  --samco-client-id TEXT          Your Samco account Client ID
  --samco-client-password TEXT    Your Samco account password
  --samco-year-of-birth TEXT      Your year of birth (YYYY) registered with Samco
  --samco-product-type [mis|cnc|nrml]
                                  MIS if you are targeting intraday products, CNC if you are targeting delivery
                                  products, NRML if you are targeting carry forward products
  --samco-trading-segment [equity|commodity]
                                  EQUITY if you are trading equities on NSE or BSE, COMMODITY if you are trading
                                  commodities on MCX
  --quant-bridge-connection-type [DAPI|SAPI]
                                  Quant Bridge Connection Type [DAPI, SAPI]
  --quant-bridge-environment [Production|Beta]
                                  The environment to run in
  --quant-bridge-server-host TEXT
                                  The host of the Quant Bridge server
  --quant-bridge-server-port INTEGER
                                  The port of the Quant Bridge server
  --quant-bridge-emsx-broker TEXT
                                  The EMSX broker to use (Optional).
  --quant-bridge-emsx-account TEXT
                                  The EMSX account to use (Optional).
  --quant-bridge-emsx-team TEXT   The EMSX team to receive order events from (Optional).
  --quant-bridge-openfigi-api-key TEXT
                                  The Open FIGI API key to use for mapping options
  --quant-bridge-server-auth-id TEXT
                                  The Auth ID of the Quant Bridge server
  --tt-user-name TEXT             Your Trading Technologies username
  --tt-session-password TEXT      Your Trading Technologies session password
  --tt-account-name TEXT          Your Trading Technologies account name
  --tt-rest-app-key TEXT          Your Trading Technologies REST app key
  --tt-rest-app-secret TEXT       Your Trading Technologies REST app secret
  --tt-rest-environment TEXT      The REST environment to run in
  --tt-order-routing-sender-comp-id TEXT
                                  The order routing sender comp id to use
  --tt-market-data-sender-comp-id TEXT
                                  The market data sender comp id to use
  --tt-market-data-target-comp-id TEXT
                                  The market data target comp id to use
  --tt-market-data-host TEXT      The host of the market data server
  --tt-market-data-port TEXT      The port of the market data server
  --tt-order-routing-target-comp-id TEXT
                                  The order routing target comp id to use
  --tt-order-routing-host TEXT    The host of the order routing server
  --tt-order-routing-port TEXT    The port of the order routing server
  --tt-log-fix-messages BOOLEAN   Whether FIX messages should be logged (Optional).
  --kraken-api-key TEXT           Your Kraken API key
  --kraken-api-secret TEXT        Your Kraken API secret
  --kraken-verification-tier [Starter|Intermediate|Pro]
                                  Your Kraken Verification Tier
  --bybit-api-key TEXT            Your Bybit API key
  --bybit-api-secret TEXT         Your Bybit API secret
  --bybit-vip-level [VIP0|VIP1|VIP2|VIP3|VIP4|VIP5|SupremeVIP|Pro1|Pro2|Pro3|Pro4|Pro5]
                                  Your Bybit VIP Level
  --bybit-use-testnet [live|paper|demo]
                                  Whether the testnet should be used
  --alpaca-environment [live|paper]
                                  Whether Live or Paper environment should be used
  --alpaca-api-key TEXT           Your Alpaca Api Key
  --alpaca-api-secret TEXT        Your Alpaca Api Secret
  --eze-domain TEXT               Examples (broker provided): LIGHTSPEED, LIGHTSPEEDDELAY
  --eze-locale TEXT               Examples (broker provided): GLOBAL, AMERICAS, LIVE, DELAYED
  --eze-user-name TEXT            Your Eze Brokers username
  --eze-password TEXT             Your Eze Brokers password
  --eze-trading-account TEXT      Format: BANK;BRANCH;CUSTOMER;DEPOSIT
  --dydx-private-key-hex TEXT     Your dYdX API private key in hex format
  --dydx-address TEXT             Your dYdX wallet address
  --dydx-subaccount-number INTEGER
                                  Your dYdX subaccount number
  --dydx-environment [live|paper]
                                  Whether the developer sandbox should be used
  --webull-environment [live|paper]
                                  Whether Live or Paper environment should be used
  --webull-app-key TEXT           Your Webull App Key
  --webull-app-secret TEXT        Your Webull App Secret
  --webull-account-id TEXT        Your Webull account id
  --webull-use-2fa BOOLEAN        Whether two-factor authentication (2FA) should be used (Optional).
  --public-secret-key TEXT        Your Public.com API secret key
  --public-account-number TEXT    Your Public.com account number. Public lets you have more than one account, so this
                                  picks which one to trade.
  --clearstreet-access-token TEXT
                                  Your Clear Street API access token
  --clearstreet-account-id TEXT   Your Clear Street account id, the numeric id of the account the algorithm trades
  --etoro-api-key TEXT            Your eToro API key
  --etoro-user-key TEXT           Your eToro user key
  --etoro-environment [real|demo]
                                  Whether the real or the demo eToro account should be used; the key pair must be
                                  created for that account
  --ib-enable-delayed-streaming-data BOOLEAN
                                  Whether delayed data may be used when your algorithm subscribes to a security you
                                  don't have a market data subscription for (Optional).
  --iqfeed-iqconnect TEXT         The path to the IQConnect binary
  --iqfeed-username TEXT          Your IQFeed username
  --iqfeed-password TEXT          Your IQFeed password
  --iqfeed-version TEXT           The product version of your IQFeed developer account
  --iqfeed-host TEXT              The IQFeed host address (Optional).
  --polygon-api-key TEXT          Your Polygon.io API Key
  --polygon-license-type [Individual|Business]
                                  Select your Polygon.io subscription plan (Optional).
  --coinapi-api-key TEXT          Your coinapi.io Api Key
  --coinapi-product [Free|Startup|Streamer|Professional|Enterprise]
                                  CoinApi pricing plan (https://www.coinapi.io/market-data-api/pricing)
  --thetadata-ws-url TEXT         The ThetaData host address (Optional).
  --thetadata-rest-url TEXT       The ThetaData host address (Optional).
  --thetadata-subscription-plan [Free|Value|Standard|Pro]
                                  Your ThetaData subscription price plan
  --databento-api-key TEXT        Your Databento.com API Key
  --factset-auth-config-file FILE
                                  The path to the FactSet authentication configuration file
  --alpha-vantage-api-key TEXT    Your Alpha Vantage Api Key
  --alpha-vantage-price-plan [Free|Plan30|Plan75|Plan150|Plan300|Plan600|Plan1200]
                                  Your Alpha Vantage Premium API Key plan
  --release                       Compile C# projects in release configuration instead of debug
  --image TEXT                    The LEAN engine image to use (defaults to lean-local:dev)
  --python-venv TEXT              The path of the python virtual environment to be used
  --live-cash-balance TEXT        A comma-separated list of currency:amount pairs of initial cash balance
  --live-holdings TEXT            A comma-separated list of symbol:symbolId:quantity:averagePrice of initial portfolio
                                  holdings
  --update                        Pull the LEAN engine image before starting live trading
  --show-secrets                  Show secrets as they are input
  --extra-docker-config TEXT      Extra docker configuration as a JSON string. For more information https://docker-
                                  py.readthedocs.io/en/stable/containers.html
  --no-update                     Use the local LEAN engine image instead of pulling the latest version
  --lean-config FILE              The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose                       Enable debug logging
  --help                          Show this message and exit.
```

_See code: [lean/commands/live/deploy.py](lean/commands/live/deploy.py)_

### `lean live liquidate`

Liquidate the given symbol from the latest deployment of the given project.

```
Usage: lean live liquidate [OPTIONS] PROJECT

  Liquidate the given symbol from the latest deployment of the given project.

Options:
  --ticker TEXT         The ticker of the symbol to liquidate
  --market TEXT         The market of the symbol to liquidate
  --security-type TEXT  The security type of the symbol to liquidate
  --lean-config FILE    The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose             Enable debug logging
  --help                Show this message and exit.
```

_See code: [lean/commands/live/liquidate.py](lean/commands/live/liquidate.py)_

### `lean live stop`

Stop an already running local live trading project.

```
Usage: lean live stop [OPTIONS] PROJECT

  Stop an already running local live trading project.

Options:
  --lean-config FILE  The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose           Enable debug logging
  --help              Show this message and exit.
```

_See code: [lean/commands/live/stop.py](lean/commands/live/stop.py)_

### `lean live submit-order`

Represents a command to submit an order to the algorithm.

```
Usage: lean live submit-order [OPTIONS] PROJECT

  Represents a command to submit an order to the algorithm.

Options:
  --ticker TEXT          The ticker of the symbol to be submitted  [required]
  --market TEXT          The market of the symbol to be submitted  [required]
  --security-type TEXT   The security type of the symbol to be submitted  [required]
  --order-type TEXT      The order type to be submitted  [required]
  --quantity DECIMAL     The number of units to be ordered (directional)  [required]
  --limit-price DECIMAL  The limit price of the order be submitted
  --stop-price DECIMAL   The stop price of the order to be submitted
  --tag TEXT             The tag to be attached to the order
  --lean-config FILE     The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose              Enable debug logging
  --help                 Show this message and exit.
```

_See code: [lean/commands/live/submit_order.py](lean/commands/live/submit_order.py)_

### `lean live update-order`

Represents a command to update a specific order by id.

```
Usage: lean live update-order [OPTIONS] PROJECT

  Represents a command to update a specific order by id.

Options:
  --order-id INTEGER     The order id to be updated  [required]
  --quantity DECIMAL     The number of units to be updated (directional)
  --limit-price DECIMAL  The limit price of the order to be updated
  --stop-price DECIMAL   The stop price of the order to be updated
  --tag TEXT             The tag to be attached to the order
  --lean-config FILE     The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose              Enable debug logging
  --help                 Show this message and exit.
```

_See code: [lean/commands/live/update_order.py](lean/commands/live/update_order.py)_

### `lean logs`

Display the most recent backtest/live/optimization logs.

```
Usage: lean logs [OPTIONS]

  Display the most recent backtest/live/optimization logs.

Options:
  --backtest           Display the most recent backtest logs (default)
  --live               Display the most recent live logs
  --optimization       Display the most recent optimization logs
  --project DIRECTORY  The project to get the most recent logs from
  --lean-config FILE   The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose            Enable debug logging
  --help               Show this message and exit.
```

_See code: [lean/commands/logs.py](lean/commands/logs.py)_

### `lean object-store delete`

Opens the local storage directory in the file explorer.

```
Usage: lean object-store delete [OPTIONS]

  Opens the local storage directory in the file explorer.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/object_store/delete.py](lean/commands/object_store/delete.py)_

### `lean object-store get`

Opens the local storage directory in the file explorer.

```
Usage: lean object-store get [OPTIONS]

  Opens the local storage directory in the file explorer.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/object_store/get.py](lean/commands/object_store/get.py)_

### `lean object-store list`

Opens the local storage directory in the file explorer.

```
Usage: lean object-store list [OPTIONS]

  Opens the local storage directory in the file explorer.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/object_store/list.py](lean/commands/object_store/list.py)_

### `lean object-store ls`

Alias for 'list'

```
Usage: lean object-store ls [OPTIONS]

  Opens the local storage directory in the file explorer.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/object_store/ls.py](lean/commands/object_store/ls.py)_

### `lean object-store properties`

Opens the local storage directory in the file explorer.

```
Usage: lean object-store properties [OPTIONS]

  Opens the local storage directory in the file explorer.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/object_store/properties.py](lean/commands/object_store/properties.py)_

### `lean object-store set`

Opens the local storage directory in the file explorer.

```
Usage: lean object-store set [OPTIONS]

  Opens the local storage directory in the file explorer.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/object_store/set.py](lean/commands/object_store/set.py)_

### `lean optimize`

Optimize a project's parameters locally with native binaries or Docker.

```
Usage: lean optimize [OPTIONS] PROJECT

  Optimize a project's parameters locally with native binaries or Docker.

  If PROJECT is a directory, the algorithm in the main.py or Main.cs file inside it will be executed.
  If PROJECT is a file, the algorithm in the specified file will be executed.

  By default an interactive wizard is shown letting you configure the optimizer. If --optimizer-config or --strategy is
  given the command runs in non-interactive mode. In this mode the CLI does not prompt for input.

  The --optimizer-config option can be used to specify the configuration to run the optimizer with.
  When using the option it should point to a file like this (the algorithm-* properties should be omitted):
  https://github.com/QuantConnect/Lean/blob/master/Optimizer.Launcher/config.json

  If --strategy is given the optimizer configuration is read from the given options. In this case --strategy, --target,
  --target-direction and --parameter become required.

  In non-interactive mode the --parameter option can be provided multiple times to configure multiple parameters:
  - --parameter <name> <min value> <max value> <step size>
  - --parameter my-first-parameter 1 10 0.5 --parameter my-second-parameter 20 30 5

  In non-interactive mode the --constraint option can be provided multiple times to configure multiple constraints:
  - --constraint "<statistic> <operator> <value>"
  - --constraint "Sharpe Ratio >= 0.5" --constraint "Drawdown < 0.25"

  If --estimate is given, the optimization will not be executed.
  The runtime estimate for the optimization will be calculated and outputted.

  With lean-root configured, run native binaries unless --image is supplied. You can override this using the --image
  option. Alternatively you can set the default engine image for all commands using `lean config set engine-image
  <image>`.

Options:
  --output DIRECTORY              Directory to store results in (defaults to PROJECT/optimizations/TIMESTAMP)
  -d, --detach                    Run the optimization in a detached Docker container and return immediately
  --optimizer-config FILE         The optimizer configuration file that should be used
  --strategy [Grid Search|Euler Search]
                                  The optimization strategy to use
  --target TEXT                   The target statistic of the optimization
  --target-direction [min|max]    Whether the target must be minimized or maximized
  --parameter <TEXT FLOAT FLOAT FLOAT>...
                                  The 'parameter min max step' pairs configuring the parameters to optimize
  --constraint TEXT               The 'statistic operator value' pairs configuring the constraints of the optimization
  --data-provider-historical [Interactive Brokers|Oanda|Bitfinex|Coinbase Advanced Trade|Binance|Kraken|IQFeed|Polygon|FactSet|AlphaVantage|CoinApi|ThetaData|Local|Quant Bridge|Bybit|Alpaca|Eze|dYdX|Databento|Webull|Public|eToro]
                                  Update the Lean configuration file to retrieve data from the given historical provider
  --release                       Compile C# projects in release configuration instead of debug
  --image TEXT                    The LEAN engine image to use (defaults to lean-local:dev)
  --update                        Pull the LEAN engine image before running the optimizer
  --estimate                      Estimate optimization runtime without running it
  --max-concurrent-backtests INTEGER RANGE
                                  Maximum number of concurrent backtests to run  [x>=1]
  --extra-docker-config TEXT      Extra docker configuration as a JSON string. For more information https://docker-
                                  py.readthedocs.io/en/stable/containers.html
  --no-update                     Use the local LEAN engine image instead of pulling the latest version
  --ib-user-name TEXT             Your Interactive Brokers username
  --ib-account TEXT               Your Interactive Brokers account id
  --ib-password TEXT              Your Interactive Brokers password
  --ib-host TEXT                  External Interactive Brokers Gateway Host (Optional).
  --ib-port TEXT                  External Interactive Brokers Gateway Port (Optional).
  --ib-weekly-restart-utc-time TEXT
                                  Weekly restart UTC time (hh:mm:ss). Each week on Sunday your algorithm is restarted at
                                  this time, and will require 2FA verification. This is required by Interactive Brokers.
                                  Use this option explicitly to override the default value. (Optional).
  --oanda-account-id TEXT         Your OANDA account id
  --oanda-access-token TEXT       Your OANDA API token
  --oanda-environment [Practice|Trade]
                                  The environment to run in, Practice for fxTrade Practice, Trade for fxTrade
  --bitfinex-api-key TEXT         Your Bitfinex API key
  --bitfinex-api-secret TEXT      Your Bitfinex API secret
  --coinbase-api-name TEXT        Your Coinbase Advanced Trade API name from file.
  --coinbase-api-private-key TEXT
                                  Your Coinbase Advanced Trade API private key from file.
  --binance-exchange-name [Binance|BinanceUS|Binance-USDM-Futures|Binance-COIN-Futures]
                                  Binance exchange name [Binance, BinanceUS, Binance-USDM-Futures, Binance-COIN-Futures]
  --binance-api-key TEXT          Your Binance API key
  --binanceus-api-key TEXT        Your Binance API key
  --binance-api-secret TEXT       Your Binance API secret
  --binanceus-api-secret TEXT     Your Binance API secret
  --kraken-api-key TEXT           Your Kraken API key
  --kraken-api-secret TEXT        Your Kraken API secret
  --kraken-verification-tier [Starter|Intermediate|Pro]
                                  Your Kraken Verification Tier
  --iqfeed-iqconnect TEXT         The path to the IQConnect binary
  --iqfeed-username TEXT          Your IQFeed username
  --iqfeed-password TEXT          Your IQFeed password
  --iqfeed-version TEXT           The product version of your IQFeed developer account
  --iqfeed-host TEXT              The IQFeed host address (Optional).
  --polygon-api-key TEXT          Your Polygon.io API Key
  --polygon-license-type [Individual|Business]
                                  Select your Polygon.io subscription plan (Optional).
  --factset-auth-config-file FILE
                                  The path to the FactSet authentication configuration file
  --alpha-vantage-api-key TEXT    Your Alpha Vantage Api Key
  --alpha-vantage-price-plan [Free|Plan30|Plan75|Plan150|Plan300|Plan600|Plan1200]
                                  Your Alpha Vantage Premium API Key plan
  --coinapi-api-key TEXT          Your coinapi.io Api Key
  --coinapi-product [Free|Startup|Streamer|Professional|Enterprise]
                                  CoinApi pricing plan (https://www.coinapi.io/market-data-api/pricing)
  --thetadata-ws-url TEXT         The ThetaData host address (Optional).
  --thetadata-rest-url TEXT       The ThetaData host address (Optional).
  --thetadata-subscription-plan [Free|Value|Standard|Pro]
                                  Your ThetaData subscription price plan
  --quant-bridge-connection-type [DAPI|SAPI]
                                  Quant Bridge Connection Type [DAPI, SAPI]
  --quant-bridge-environment [Production|Beta]
                                  The environment to run in
  --quant-bridge-server-host TEXT
                                  The host of the Quant Bridge server
  --quant-bridge-server-port INTEGER
                                  The port of the Quant Bridge server
  --quant-bridge-openfigi-api-key TEXT
                                  The Open FIGI API key to use for mapping options
  --quant-bridge-server-auth-id TEXT
                                  The Auth ID of the Quant Bridge server
  --bybit-api-key TEXT            Your Bybit API key
  --bybit-api-secret TEXT         Your Bybit API secret
  --alpaca-environment [live|paper]
                                  Whether Live or Paper environment should be used
  --alpaca-api-key TEXT           Your Alpaca Api Key
  --alpaca-api-secret TEXT        Your Alpaca Api Secret
  --eze-domain TEXT               Examples (broker provided): LIGHTSPEED, LIGHTSPEEDDELAY
  --eze-locale TEXT               Examples (broker provided): GLOBAL, AMERICAS, LIVE, DELAYED
  --eze-user-name TEXT            Your Eze Brokers username
  --eze-password TEXT             Your Eze Brokers password
  --dydx-private-key-hex TEXT     Your dYdX API private key in hex format
  --dydx-address TEXT             Your dYdX wallet address
  --dydx-subaccount-number INTEGER
                                  Your dYdX subaccount number
  --databento-api-key TEXT        Your Databento.com API Key
  --webull-environment [live|paper]
                                  Whether Live or Paper environment should be used
  --webull-app-key TEXT           Your Webull App Key
  --webull-app-secret TEXT        Your Webull App Secret
  --webull-account-id TEXT        Your Webull account id
  --webull-use-2fa BOOLEAN        Whether two-factor authentication (2FA) should be used (Optional).
  --public-secret-key TEXT        Your Public.com API secret key
  --public-account-number TEXT    Your Public.com account number. Public lets you have more than one account, so this
                                  picks which one to trade.
  --etoro-api-key TEXT            Your eToro API key
  --etoro-user-key TEXT           Your eToro user key
  --etoro-environment [real|demo]
                                  Whether the real or the demo eToro account should be used; the key pair must be
                                  created for that account
  --lean-config FILE              The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose                       Enable debug logging
  --help                          Show this message and exit.
```

_See code: [lean/commands/optimize.py](lean/commands/optimize.py)_

### `lean project-create`

Create a new project containing starter code.

```
Usage: lean project-create [OPTIONS] NAME

  Create a new project containing starter code.

  If NAME is a path containing subdirectories those will be created automatically.

  The default language can be set using `lean config set default-language python/csharp`.

Options:
  -l, --language [python|csharp]  The language of the project to create
  --verbose                       Enable debug logging
  --help                          Show this message and exit.
```

_See code: [lean/commands/project_create.py](lean/commands/project_create.py)_

### `lean project-delete`

Delete a local project by directory path.

```
Usage: lean project-delete [OPTIONS] PROJECT

  Delete a local project by directory path.

Options:
  --verbose  Enable debug logging
  --help     Show this message and exit.
```

_See code: [lean/commands/project_delete.py](lean/commands/project_delete.py)_

### `lean report`

Generate a report of a backtest.

```
Usage: lean report [OPTIONS]

  Generate a report of a backtest.

  This runs the LEAN Report Creator locally to generate a polished, professional-grade report of a backtest.

  If --backtest-results is not given, a report is generated for the most recent local backtest.

  The name, description, and version are optional and will be blank if not given.

  If the given backtest data source file is stored in a project directory (or one of its subdirectories, like the
  default <project>/backtests/<timestamp>), the default name is the name of the project directory and the default
  description is the description stored in the project's config.json file.

  With lean-root configured, run native binaries unless --image is supplied. You can override this using the --image
  option. Alternatively you can set the default engine image for all commands using `lean config set engine-image
  <image>`.

Options:
  --backtest-results FILE      Path to the JSON file containing the backtest results
  --live-results FILE          Path to the JSON file containing the live trading results
  --report-destination FILE    Path where the generated report is stored as HTML (defaults to ./report.html)
  --css FILE                   Path where the CSS override file is stored
  --html FILE                  Path where the custom HTML template file is stored
  -d, --detach                 Run the report creator in a detached Docker container and return immediately
  --strategy-name TEXT         Name of the strategy, will appear at the top-right corner of each page
  --strategy-version TEXT      Version number of the strategy, will appear next to the project name
  --strategy-description TEXT  Description of the strategy, will appear under the 'Strategy Description' section
  --overwrite                  Overwrite --report-destination, and its PDF version with --pdf, if they already contain a
                               file
  --image TEXT                 The LEAN engine image to use (defaults to lean-local:dev)
  --update                     Pull the LEAN engine image before running the report creator
  --pdf                        Create a PDF version along with the HTML version of the report
  --lean-config FILE           The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose                    Enable debug logging
  --help                       Show this message and exit.
```

_See code: [lean/commands/report.py](lean/commands/report.py)_

### `lean research`

Run a Jupyter Lab environment locally with native binaries or Docker.

```
Usage: lean research [OPTIONS] PROJECT

  Run a Jupyter Lab environment locally with native binaries or Docker.

  With lean-root configured, run native Jupyter unless --image is supplied. You can override this using the --image
  option. Alternatively you can set the default research image using `lean config set research-image <image>`.

Options:
  --port INTEGER                  The port to run Jupyter Lab on (defaults to 8888)
  --data-provider-historical [Interactive Brokers|Oanda|Bitfinex|Coinbase Advanced Trade|Binance|Kraken|IQFeed|Polygon|FactSet|AlphaVantage|CoinApi|ThetaData|Local|Quant Bridge|Bybit|Alpaca|Eze|dYdX|Databento|Webull|Public|eToro]
                                  Update the Lean configuration file to retrieve data from the given historical provider
  --ib-user-name TEXT             Your Interactive Brokers username
  --ib-account TEXT               Your Interactive Brokers account id
  --ib-password TEXT              Your Interactive Brokers password
  --ib-host TEXT                  External Interactive Brokers Gateway Host (Optional).
  --ib-port TEXT                  External Interactive Brokers Gateway Port (Optional).
  --ib-weekly-restart-utc-time TEXT
                                  Weekly restart UTC time (hh:mm:ss). Each week on Sunday your algorithm is restarted at
                                  this time, and will require 2FA verification. This is required by Interactive Brokers.
                                  Use this option explicitly to override the default value. (Optional).
  --oanda-account-id TEXT         Your OANDA account id
  --oanda-access-token TEXT       Your OANDA API token
  --oanda-environment [Practice|Trade]
                                  The environment to run in, Practice for fxTrade Practice, Trade for fxTrade
  --bitfinex-api-key TEXT         Your Bitfinex API key
  --bitfinex-api-secret TEXT      Your Bitfinex API secret
  --coinbase-api-name TEXT        Your Coinbase Advanced Trade API name from file.
  --coinbase-api-private-key TEXT
                                  Your Coinbase Advanced Trade API private key from file.
  --binance-exchange-name [Binance|BinanceUS|Binance-USDM-Futures|Binance-COIN-Futures]
                                  Binance exchange name [Binance, BinanceUS, Binance-USDM-Futures, Binance-COIN-Futures]
  --binance-api-key TEXT          Your Binance API key
  --binanceus-api-key TEXT        Your Binance API key
  --binance-api-secret TEXT       Your Binance API secret
  --binanceus-api-secret TEXT     Your Binance API secret
  --kraken-api-key TEXT           Your Kraken API key
  --kraken-api-secret TEXT        Your Kraken API secret
  --kraken-verification-tier [Starter|Intermediate|Pro]
                                  Your Kraken Verification Tier
  --iqfeed-iqconnect TEXT         The path to the IQConnect binary
  --iqfeed-username TEXT          Your IQFeed username
  --iqfeed-password TEXT          Your IQFeed password
  --iqfeed-version TEXT           The product version of your IQFeed developer account
  --iqfeed-host TEXT              The IQFeed host address (Optional).
  --polygon-api-key TEXT          Your Polygon.io API Key
  --polygon-license-type [Individual|Business]
                                  Select your Polygon.io subscription plan (Optional).
  --factset-auth-config-file FILE
                                  The path to the FactSet authentication configuration file
  --alpha-vantage-api-key TEXT    Your Alpha Vantage Api Key
  --alpha-vantage-price-plan [Free|Plan30|Plan75|Plan150|Plan300|Plan600|Plan1200]
                                  Your Alpha Vantage Premium API Key plan
  --coinapi-api-key TEXT          Your coinapi.io Api Key
  --coinapi-product [Free|Startup|Streamer|Professional|Enterprise]
                                  CoinApi pricing plan (https://www.coinapi.io/market-data-api/pricing)
  --thetadata-ws-url TEXT         The ThetaData host address (Optional).
  --thetadata-rest-url TEXT       The ThetaData host address (Optional).
  --thetadata-subscription-plan [Free|Value|Standard|Pro]
                                  Your ThetaData subscription price plan
  --quant-bridge-connection-type [DAPI|SAPI]
                                  Quant Bridge Connection Type [DAPI, SAPI]
  --quant-bridge-environment [Production|Beta]
                                  The environment to run in
  --quant-bridge-server-host TEXT
                                  The host of the Quant Bridge server
  --quant-bridge-server-port INTEGER
                                  The port of the Quant Bridge server
  --quant-bridge-openfigi-api-key TEXT
                                  The Open FIGI API key to use for mapping options
  --quant-bridge-server-auth-id TEXT
                                  The Auth ID of the Quant Bridge server
  --bybit-api-key TEXT            Your Bybit API key
  --bybit-api-secret TEXT         Your Bybit API secret
  --alpaca-environment [live|paper]
                                  Whether Live or Paper environment should be used
  --alpaca-api-key TEXT           Your Alpaca Api Key
  --alpaca-api-secret TEXT        Your Alpaca Api Secret
  --eze-domain TEXT               Examples (broker provided): LIGHTSPEED, LIGHTSPEEDDELAY
  --eze-locale TEXT               Examples (broker provided): GLOBAL, AMERICAS, LIVE, DELAYED
  --eze-user-name TEXT            Your Eze Brokers username
  --eze-password TEXT             Your Eze Brokers password
  --dydx-private-key-hex TEXT     Your dYdX API private key in hex format
  --dydx-address TEXT             Your dYdX wallet address
  --dydx-subaccount-number INTEGER
                                  Your dYdX subaccount number
  --databento-api-key TEXT        Your Databento.com API Key
  --webull-environment [live|paper]
                                  Whether Live or Paper environment should be used
  --webull-app-key TEXT           Your Webull App Key
  --webull-app-secret TEXT        Your Webull App Secret
  --webull-account-id TEXT        Your Webull account id
  --webull-use-2fa BOOLEAN        Whether two-factor authentication (2FA) should be used (Optional).
  --public-secret-key TEXT        Your Public.com API secret key
  --public-account-number TEXT    Your Public.com account number. Public lets you have more than one account, so this
                                  picks which one to trade.
  --etoro-api-key TEXT            Your eToro API key
  --etoro-user-key TEXT           Your eToro user key
  --etoro-environment [real|demo]
                                  Whether the real or the demo eToro account should be used; the key pair must be
                                  created for that account
  -d, --detach                    Run Jupyter Lab in a detached Docker container and return immediately
  --no-open                       Don't open the Jupyter Lab environment in the browser after starting it
  --image TEXT                    The LEAN research image to use (defaults to lean-local-research:dev)
  --update                        Pull the LEAN research image before starting the research environment
  --extra-docker-config TEXT      Extra docker configuration as a JSON string. For more information https://docker-
                                  py.readthedocs.io/en/stable/containers.html
  --no-update                     Use the local LEAN research image instead of pulling the latest version
  --lean-config FILE              The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose                       Enable debug logging
  --help                          Show this message and exit.
```

_See code: [lean/commands/research.py](lean/commands/research.py)_

### `lean ui`

Browse projects and run commands on them in an interactive terminal UI.

```
Usage: lean ui [OPTIONS]

  Browse projects and run commands on them in an interactive terminal UI.

  Use the arrow keys or j/k to move, / to filter, enter to pick an action and q to quit.

Options:
  --lean-config FILE  The Lean configuration file that should be used (defaults to the nearest lean.json)
  --verbose           Enable debug logging
  --help              Show this message and exit.
```

_See code: [lean/commands/ui.py](lean/commands/ui.py)_
<!-- commands end -->

## Development

To work on the Lean CLI, clone the repository, enter an environment containing Python 3.9+ and run `pip install -r requirements.txt`. This command will install the required dependencies and installs the CLI in editable mode. This means you'll be able to edit the code and immediately see the results the next time you run `lean`.

If you need to add dependencies, first update `setup.py` (if it is a production dependency) or `requirements.txt` (if it is a development dependency) and then re-run `pip install -r requirements.txt`.

Run `python -m pytest` for the test suite. To also exercise real Docker and public downloads, run `LEAN_DOCKER_TESTS=1 python -m pytest tests/test_cli.py`.

Can build the lean CLI by running `python setup.py sdist bdist_wheel` from the root of the project and to install it `pip install --force-reinstall dist/lean-dev-py3-none-any.whl`. To update the commands reference part of the readme run `python scripts/readme.py` from the root of the project, after installing the new version.

Maintainers can publish new releases by pushing a Git tag containing the new version to GitHub. This will trigger a GitHub Actions workflow which releases the current `master` branch to PyPI with the value of the tag as version. Make sure the version is not prefixed with "v".
