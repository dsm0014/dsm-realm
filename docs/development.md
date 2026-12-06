# Development Guide

## Running the tests
Run the offline test suite with:
```sh
make test
```

## Running the playground
Start the playground (including the token demo) with:
```sh
make demo
```

## Layout
- **`realm`**: Core logic and domain-specific components.
- **`web`**: Web-related interfaces and handlers.
- **`tests`**: Offline test suite and test utilities.
- **`integration`**: Integration test cases and harnesses.
- **`docs`**: Documentation files (including this guide).

## Rules
1. **Python standard library only**: No external dependencies beyond the standard library.
2. **No build step**: The code must run without compilation or build tools.
3. **No model calls**: Avoid direct calls to external models or APIs.
4. **The picture never asserts state**: The harness cannot prove unknown state; it is shown as fog.
5. **The app works with no art**: Functionality must remain intact without visual assets.
6. **New behaviour needs an offline test**: All new features require corresponding offline tests.
