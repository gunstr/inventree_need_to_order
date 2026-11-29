# Need To Order

An InvenTree dashboard widget that identifies parts needed for active builds and
sales orders, accounting for allocations, available stock, outstanding purchases
and build output. Results are calculated automatically and do not modify
inventory or orders.

## Development notes

The boilerplate for this plugin was generated using the [InvenTree plugin creator](https://github.com/inventree/plugin-creator).

Most of the initial application implementation has then been done by Copilot, with some manual adjustments and improvements.

## Installation

Enable plugin support in your InvenTree server configuration and follow the
[InvenTree plugin installation instructions](https://docs.inventree.org/en/latest/plugins/install/)
for your deployment. The plugin has been exercised in an InvenTree 1.8
development instance and used for a calculation on 1.6; compatibility across
versions has not been fully tested.

### Install from GitHub

In InvenTree's Plugin Manager, add a plugin with:

- **Package name:** `inventree-need-to-order`
- **Source URL:** `git+https://github.com/gunstr/inventree_need_to_order.git`
- **Version:** leave blank

Select **Confirm plugin installation** and click **Install**.

To install a specific Git tag or branch, append `@<ref>` to the Source URL.
The Version field is not used to select a Git ref by the InvenTree version
tested with this plugin.

The repository includes the built frontend assets, so Node.js is not needed to
install the plugin. For containers, follow the InvenTree instructions for
persistent plugin installation.

### Enable and add the widget

1. In InvenTree's plugin settings, activate **Need To Order**.
2. In the global plugin settings, enable:
   - **Enable URL integration** (`ENABLE_PLUGINS_URL`) for the calculation API.
   - **Enable interface integration** (`ENABLE_PLUGINS_INTERFACE`) for the widget.
3. If your InvenTree version exposes per-plugin integration switches, make sure
   the plugin's URL and user interface integrations are also enabled.
4. Open the dashboard and use its menu to add **Need To Order**. Resize the
   widget if its contents are clipped.

These settings allow plugins to extend InvenTree generally, not just this
plugin. See the [troubleshooting guide](PLUGIN_GUIDE.md#troubleshooting) if the
widget or calculation does not work.

## Usage

The widget calculates the number of unique parts that need ordering when the
dashboard is visible, refreshes it every 10 minutes while visible, and
recalculates when clicked. Click the widget to open the results. The table shows
remaining build and sales requirements, allocations, in-stock and available quantities,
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
