<!-- mcp-name: io.github.CSOAI-ORG/music-production-ai-mcp -->

# Music Production MCP

Music-theory helpers exposed through Python FastMCP. Maintained by MEOK AI Labs, a trading name of CSOAI Ltd.

The five tools operate on supplied notes, beat timestamps, lyrics and track descriptions. They do not listen to audio or process an audio file.

| Tool | Input and output |
| --- | --- |
| generate_chord_progression | Uses built-in chord patterns to return a progression and note spellings. |
| detect_tempo | Estimates BPM from beat timestamps supplied in seconds. |
| find_key | Compares supplied note names with built-in scales. |
| analyze_lyrics | Applies text heuristics to supplied lyrics. |
| mixing_recommendations | Returns preset guidance from supplied track descriptions and genre. |

## Status and limitations

The results are heuristics and presets for review by the caller. They do not establish audio quality, professional suitability or regulatory compliance. No independent evaluation of this package is linked here. A package listing, download count or badge is not an evaluation.

This package does not implement the risk-management, documentation, testing or other processes needed to substantiate an organization's EU AI Act compliance. The previous blanket compliance checklist was not supported by this implementation and has been removed.

## Installation

Python 3.10 or later is required. The source uses the MCP Python SDK v1 FastMCP API and constrains its dependency to `mcp<2`; SDK v2 migration is separate.

**Version boundary:** the policy below applies to version 1.0.10. Version 1.0.9 and earlier do not include these corrections. Check the installed version before relying on the documented behavior; a source checkout or release candidate does not by itself establish that an index has published that version.

To use the source, install from a trusted checkout:

```bash
python -m pip install .
music_production_ai_mcp
```

The package metadata defines the executable with underscores. An MCP client that supports stdio can launch the installed executable:

```json
{
  "mcpServers": {
    "music-production-ai-mcp": {
      "command": "music_production_ai_mcp",
      "args": []
    }
  }
}
```

Use the executable's absolute path when it is installed in a virtual environment that is not on the client's PATH.

## Network access and data handling

Remote metering is disabled by default. Supplying api_key or setting MEOK_API_KEY does not enable a network request. The calculation tools use their inputs locally.

An operator can explicitly set MEOK_ENABLE_REMOTE_METERING=1. This enables an HTTPS POST containing only the access key and an empty tool label to MEOK_VERIFY_URL, which defaults to https://proofof.ai/verify. Music, lyric and track arguments are not included. The destination can observe connection metadata, such as source IP, and this repository does not establish its retention policy.

The endpoint must use HTTPS without URL credentials, query or fragment. Redirects and inherited environment proxies are disabled. MEOK_VERIFY_TIMEOUT defaults to 2.5 seconds and must be greater than zero and no greater than 10. Responses are limited to 16,384 bytes. An explicit remote check that fails or returns a malformed decision refuses the calculation. Key prefixes do not grant a tier.

To keep the source in local mode, leave the opt-in unset or set MEOK_ENABLE_REMOTE_METERING=0. Invalid opt-in values are refused. This metering policy is not an identity or execution-authority system.

No tool writes music or lyric arguments to a local file. Per-tool call timestamps are retained in process memory. MCP clients, wrappers and hosts may keep their own logs.

## Current limits and compatibility

- Each tool retains its local limit of 30 calls per rolling 86,400 seconds, per server process, including remotely allowed calls.
- A local limit raises ValueError. An opted-in remote refusal returns an error object before a calculation or local counter increment.
- This stdio implementation does not emit X-RateLimit HTTP response headers.
- Repeated requests consume more local counter entries, even when their musical outputs would be identical.
- The existing Tier enum remains available for callers that import it.
- The unused meok_attest compatibility helper now requires an explicitly set MEOK_ATTEST_KEY of at least 32 UTF-8 bytes. It returns a keyed MAC; it is not an independent signature, a correctness verdict or authority to act. This intentionally removes the shared public default key.

MEOK's separately quoted service work is described at https://meok.ai/pricing. This package does not promise a paid plan or unlimited use.

## Reproduce the scoped checks

```bash
python -B -m unittest discover -s tests -p 'test_privacy_contract.py' -v
```

These inherited regression cases use synthetic inputs, stubbed MCP registration and blocked socket connections. They cover local calculations and explicit network-policy paths. They are not an independent audit, live-meter test or acceptance of every published package. A source change does not update an external directory, and published package metadata must be checked separately.

## Examples

After configuring the server, request a specific calculation:

- Generate a four-bar C-major progression using the pop pattern.
- Estimate tempo from beats at 0, 0.5, 1.0 and 1.5 seconds.
- Compare the notes C, E, G, A and D against the built-in scales.

The tools expect text and structured values. They do not analyze microphone input or open a digital audio workstation.

## License

The source is available under the [MIT license](LICENSE).
