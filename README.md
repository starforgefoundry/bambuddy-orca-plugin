# Orion for OrcaSlicer

An OrcaSlicer 2.5 plugin that sends sliced plates to Orion, and keeps the hosted presets of Orion in OrcaSlicer. It connects only to Orion, not to a printer.

## Build and test

```sh
mise run test
mise run build      # dist/orion-<version>-py3-none-any.whl
mise run contract   # after a change of contract/plugin-api.yaml
```

`contract/plugin-api.yaml` is a copy of the contract of Orion. The types for Python and TypeScript come from it.

To see each state of the windows, run `mise x -- pnpm dev` in `ui/` and open `/?state=<name>&theme=dark`. `ui/src/dev/orca.ts` has the names.

## Install

1. In OrcaSlicer, open Plugins → Install local and select the wheel.
2. Disable the Bambuddy plugin. The two plugins can stay installed, but enable only one.
3. Run **Orion account** and type the code in Orion.
4. Select a printer preset of the OrionFarm bundle, slice, then Print.

## Publish a preset

1. In OrcaSlicer, change a preset and save it with a new name. Keep it selected.
2. Open **Orion account** and select Publish. A filament needs a product.

## Test in OrcaSlicer without Orion

WARNING: OrcaSlicer keeps its cloud sign-in in the key store of the computer, not in the data folder. Without the first command below, the test uses your real Orca account.

```sh
mkdir -p /tmp/orca-test && echo '{"app":{"use_encrypted_token_file":"true"}}' > /tmp/orca-test/OrcaSlicer.conf
cd plugin && uv run --group dev python tests/fake_orion.py 8787
ORION_URL=http://127.0.0.1:8787 /Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer --datadir /tmp/orca-test
```
