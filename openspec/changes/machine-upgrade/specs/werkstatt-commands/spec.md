## ADDED Requirements

### Requirement: The machine's parameter file names where Werkstatt came from

`werkstatt create` SHALL write `werkstatt_remote=REMOTE` and `werkstatt_ref=REF` of the Werkstatt source it enrolls from into the machine's parameter file; `werkstatt add` SHALL keep those two lines as they are. Source: `uellue-bot/werkstatt#94`.

#### Scenario: create with the default source (assumed)

- **WHEN** `werkstatt create` enrolls from `https://github.com/uellue/werkstatt@stable`
- **THEN** `~/.config/werkstatt/machines/VM.params` holds `werkstatt_remote=https://github.com/uellue/werkstatt` and `werkstatt_ref=stable`
