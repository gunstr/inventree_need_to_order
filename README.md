# Need To Order

An InvenTree dashboard widget that identifies parts needed for active builds and
sales orders, accounting for allocations, available stock, outstanding purchases
and build output. Results are calculated on demand and do not modify inventory
or orders.

## Development notes

The boilerplate for this plugin was generated using the [InvenTree plugin creator](https://github.com/inventree/plugin-creator).

Most of the initial application implementation has then been done by Copilot, with some manual adjustments and improvements.

## Installation

Enable plugin support in InvenTree and follow the
[InvenTree plugin installation instructions](https://docs.inventree.org/en/latest/plugins/install/)
for your deployment. The plugin has been exercised against an InvenTree 1.8
development instance; compatibility with other versions has not been verified.

### Install from GitHub

In InvenTree's Plugin Manager, add a plugin with:

- **Package name:** `inventree-need-to-order`
- **Source URL:** `git+https://github.com/gunstr/inventree_need_to_order.git`
- **Version:** leave blank

Select **Confirm plugin installation** and click **Install**. Once installed,
activate **Need To Order** and enable its URL integration. Then use the
dashboard menu to add the **Need To Order** widget.

To install a specific Git tag or branch, append `@<ref>` to the Source URL.
The Version field is not used to select a Git ref by the InvenTree version
tested with this plugin.

The repository includes the built frontend assets, so Node.js is not needed to
install the plugin. For containers, follow the InvenTree instructions for
persistent plugin installation.

### Updating the frontend

After changing frontend code, rebuild and commit the generated files in
`need_to_order/static/` before creating a release:

```bash
cd frontend
npm ci
npm run build
```

If frontend assets are rebuilt in an InvenTree development checkout, collect
the updated plugin assets from the InvenTree repository root with its Python
environment active:

```bash
python src/backend/InvenTree/manage.py shell -c "from plugin.staticfiles import copy_plugin_static_files; copy_plugin_static_files('need-to-order')"
```

Refresh the dashboard to load the updated bundle.

## Usage

Click **Calculate & View Parts** in the widget. The table shows remaining build
and sales requirements, allocations, in-stock and available quantities,
deficit, on-order and in-build quantities, and the amount still needed. Only
parts that still need ordering are shown. Use **View** to open a part; Ctrl-click
(Cmd-click on macOS) opens it in a new tab.

**Templates and variants:** This plugin matches requirements and incoming
quantities to exact parts; it does not aggregate variants as some InvenTree
part views do. Unallocated variant or substitute stock is not included
automatically, so review shortages manually when using them. See the
[plugin guide](PLUGIN_GUIDE.md#templates-variants-and-substitutes) for details.

The endpoint requires authentication but does not apply additional per-model
permission checks. Review whether its aggregate build, sales and purchase
information is appropriate for all authenticated users before deployment.

## Documentation

- [Calculation, API and troubleshooting](PLUGIN_GUIDE.md)
- [Testing guide](docs/TESTING_GUIDE.md)
- [Architecture and development](docs/ARCHITECTURE.md)

## License

[MIT](LICENSE)
