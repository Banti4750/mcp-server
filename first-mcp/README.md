# Running the MCP servers

From this directory, start the weather server with:

```powershell
uv run python server/weather_server.py
```

It uses the SDK's `streamable-http` transport. The math server uses `stdio`:

```powershell
uv run python server/math_server.py
```

An stdio server waits for an MCP client to communicate over its standard input
and output, so running it directly in a terminal appears idle. Pressing Ctrl+C
stops it; the resulting `KeyboardInterrupt` traceback is from that interruption.