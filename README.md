# Need To Order

An InvenTree dashboard widget that identifies components to order for active
builds, accounting for allocations, available stock and outstanding purchases.
Results are calculated on demand and do not modify inventory or orders.

## Installation

Enable plugin support in InvenTree and follow the
[InvenTree plugin installation instructions](https://docs.inventree.org/en/latest/plugins/install/)
for your deployment. The plugin has been exercised against an InvenTree 1.8
development instance; compatibility with other versions has not been verified.

### Build and install from a source checkout

The generated frontend assets are not tracked in the repository. Build them
**before** installing or creating a distributable package from source:

```bash
cd frontend
npm ci
npm run build
cd ..
python -m pip install .
```

Run the install in the Python environment used by InvenTree. Building the
frontend requires Node.js and npm; installing a package with prebuilt assets
does not. For containers, use a persistent plugin installation method appropriate
to your deployment rather than installing only into an ephemeral container.
After a command-line installation, restart both the InvenTree web server and
background worker as described in the InvenTree instructions.

In the plugin settings, enable **Need To Order** and its URL integration. Then
use the dashboard menu to add the **Need To Order** widget.

If frontend assets are rebuilt in an InvenTree development checkout, collect
the updated plugin assets from the InvenTree repository root with its Python
environment active:

```bash
python src/backend/InvenTree/manage.py shell -c "from plugin.staticfiles import copy_plugin_static_files; copy_plugin_static_files('need-to-order')"
```

Refresh the dashboard to load the updated bundle.

## Usage

Click **Calculate & View Parts** in the widget. The table shows remaining build
requirements, allocations, in-stock and available quantities, deficit, on-order
quantity and the amount still needed. Only parts that still need ordering are
shown. Use **View** to open a part; Ctrl-click (Cmd-click on macOS) opens it in
a new tab.

Stock is matched to the exact part, so unallocated variant or substitute stock
is not included automatically. See the [plugin guide](PLUGIN_GUIDE.md) for the
full calculation and its limitations.

The endpoint requires authentication but does not apply additional per-model
permission checks. Review whether its aggregate build and purchase information
is appropriate for all authenticated users before deployment.

## Documentation

- [Calculation, API and troubleshooting](PLUGIN_GUIDE.md)
- [Testing guide](docs/TESTING_GUIDE.md)
- [Architecture and development](docs/ARCHITECTURE.md)

## License

[MIT](LICENSE)
