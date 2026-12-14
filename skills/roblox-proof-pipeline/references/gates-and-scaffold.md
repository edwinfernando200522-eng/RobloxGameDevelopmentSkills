# Gates and scaffold

## Layout

```
default.project.json
aftman.toml / wally.toml        pinned tool versions
src/
  shared/
    Core/        pure rules, plain numbers, no Instances         (spec'd)
    Config/      every tunable, every product id, every move      (data only)
    Net.luau     every remote name, declared once
  server/        services; the only place DataStoreService is touched
  client/        controllers; display, input, camera, local UI
tests/           *.spec.luau, one per Core module
scripts/check    runs the ladder, stops at the first build failure
```

## Command ladder (stop at first failure of the build rung)

| Rung | Command | Must fail on |
|---|---|---|
| Build | `rojo build -o build.rbxl` | syntax error, bad `$path`, malformed model file |
| Pure specs | `lune run test` | any spec; a spec that cannot fail is a bug |
| Types | `luau-lsp analyze` over `src/` | unknown global, unknown require, deprecated API, syntax |
| Placement | custom grep | `Position =` inside generated `.model.json` |
| Lint | `selene src` | lint errors |
| Format | `stylua --check src` | formatting drift |

## Pin tools

Pin Rojo, Wally, Selene, StyLua, Lune and luau-lsp in the toolchain file. Rojo and the Studio plugin must be on compatible versions (a Content-value parse error on `rbxassetid://` is the classic mismatch). Refresh Roblox type definitions regularly for the type gate.

## Build stamp

Both boot scripts print a stamp such as `[boot] server build 2026-12-14T10:22Z <git short sha>`. The playtest checklist starts with "is that exact line in Output".

## Verifier hygiene

- A check scoped to the wrong name must fail, not pass.
- Report counts ("checked 361 parts") so an empty scan is visible.
- Never edit a tolerance to get green.
