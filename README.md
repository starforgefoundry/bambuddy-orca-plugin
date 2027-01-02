# Orion for OrcaSlicer

An OrcaSlicer 2.5 plugin that sends sliced plates to Orion, and keeps the hosted presets of Orion in OrcaSlicer. It connects only to Orion, not to a printer.

## Build and test

```sh
mise run test
mise run build      # dist/orion-<version>-py3-none-any.whl
mise run contract   # after a change of contract/plugin-api.yaml
```

`contract/plugin-api.yaml` is a copy of the contract of Orion. The types come from it.

The pages of the windows are in Orion, at `/orca/send` and `/orca/account`. `src/routes/orca/README.md` in Orion has the calls that connect them to this plugin. Change `BRIDGE_VERSION` in `flow.py` when you add a call.

## Install

1. In OrcaSlicer, open Plugins → Install local and select the wheel.
2. Disable the Bambuddy plugin. The two plugins can stay installed, but enable only one.
3. Run **Orion account** and type the code in Orion.
4. Select a printer preset of the OrionFarm bundle, slice, then Print.

## Publish a preset

1. In OrcaSlicer, change a preset and save it with a new name. Keep it selected.
2. Open **Orion account** and select Publish. A filament needs a product.

## Test in OrcaSlicer with a local Orion

WARNING: OrcaSlicer keeps its cloud sign-in in the key store of the computer, not in the data folder. Without the first command below, the test uses your real Orca account.

Start the development server of Orion, then:

```sh
mkdir -p /tmp/orca-test && echo '{"app":{"use_encrypted_token_file":"true"}}' > /tmp/orca-test/OrcaSlicer.conf
ORION_URL=http://localhost:5173 /Applications/OrcaSlicer.app/Contents/MacOS/OrcaSlicer --datadir /tmp/orca-test
```
