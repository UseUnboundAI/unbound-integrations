# Unbound AI · Chat integrations

Pick a chat model in [the model list](MODELS.md). It shows retail prices, context windows, output limits, vision and tool support. [Create an API key](https://useunbound.ai/settings/api/keys) with a spending limit for each app. Keep it out of chat messages, screenshots and source control.

## SillyTavern

In SillyTavern 1.20.0 or later, open **Extensions → Install extension** and paste this repository URL.

```text
https://github.com/UseUnboundAI/unbound-integrations
```

Choose **Chat Completion → Unbound AI**, pick a model, enter your key in the API key field and click **Connect**. SillyTavern manages the key. The extension only registers the connection and chat choices. Update the extension to get refreshed suggestions.

On earlier versions, use **Chat Completion → Custom (OpenAI-compatible)**. Set the endpoint to `https://api.useunbound.ai/v1`, enter your key, and copy an exact ID from [the list](MODELS.md). Do not append the chat path.

## Cline

Follow the [illustrated Cline guide](https://useunbound.ai/docs/integrations/cline). Choose **OpenAI Compatible**, enter `https://api.useunbound.ai/v1`, and supply an Unbound key. Paste a model ID from [the list](MODELS.md). Use a row with **Tools** marked **Yes** for agents. Set the context, output limit and prices from that same row. Cline's manual setup does not track later edits to those fields.

## LiteLLM

[litellm.yaml](litellm.yaml) is a standalone proxy configuration in JSON-compatible YAML. It uses the standard OpenAI-compatible adapter. Set `UNBOUND_API_KEY` securely in the proxy environment. Install LiteLLM with the proxy extras in an isolated Python environment, then run on loopback.

```sh
litellm --config litellm.yaml --host 127.0.0.1
```

Clients use `unbound/<model-id>`, for example `unbound/deepseek-v4-1-flash-1214-uncensored`. Keep the proxy private. Configure authentication and access controls before sharing it. For an existing proxy, merge only the desired model entries into your own configuration. Never replace a running deployment's settings blindly.

## Catalog updates

[The public feed](https://useunbound.ai/opencode/models.json) contains chat models and retail rates in USD per million tokens. Run `python sync.py` with Python 3.11+ to refresh all four generated files, including the proxy rates in USD per token. No key is needed. Run `python sync.py --check` and `python -m unittest test_sync` to verify them.

The refresh retains temporarily absent IDs until the feed confirms retirement and rejects invalid records or a sudden loss of more than 20% of the catalog. Pull updates and reload your local configuration to use new rates. Your Unbound account remains the source of truth for billing.

[API docs](https://useunbound.ai/docs) · [Model library](https://useunbound.ai/models)
