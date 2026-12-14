# ClickZen Rental With AI

ClickZen Rental Management with AI Equipment Damage Comparison.

## Installation

You can install this app using the [Frappe Bench CLI](https://github.com/frappe/bench):

```bash
cd $PATH_TO_YOUR_BENCH
bench get-app $URL_OF_THIS_REPO --branch main
bench install-app clickzen_rental
```

## Contributing

This app uses `pre-commit` for code formatting and linting.

Install and enable it:

```bash
cd apps/clickzen_rental
pre-commit install
```

Configured tools:

- ruff
- eslint
- prettier
- pyupgrade

## License

MIT