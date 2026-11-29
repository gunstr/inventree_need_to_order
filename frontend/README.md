# Need To Order- Frontend Code

This directory contains the frontend code for the Need To Order plugin.

## Architecture

The frontend code is designed to integrate natively with the InvenTree user interface.

### Frameworks

We use Mantine, running on React, to match the InvenTree stack.

- [React](https://react.dev/)
- [Mantine](https://mantine.dev/)

## Project Setup

This project uses [Vite](https://vitejs.dev/) as the build tool. We followed [this guide](https://vitejs.dev/guide/#scaffolding-your-first-vite-project) to scaffold the project.

*Note: The following instructions assume you are already in the `frontend` directory.*

### Install Frontend Libraries

Install the required frontend libraries:

```bash
npm ci
```

### Building

To compile the frontend code, run:

```bash
npm run build
```

This will compile the frontend into the `../need_to_order/static` directory (ready for distribution).

Note: The target directory is intentionally outside of the frontend directory, so that the compiled files are correctly bundled into the python package install.

After changing frontend code, rebuild and commit the generated files before a
release. To serve a rebuilt bundle in an InvenTree development checkout, run
the following from the InvenTree repository root with its Python environment
active, then refresh the dashboard:

```bash
python src/backend/InvenTree/manage.py shell -c "from plugin.staticfiles import copy_plugin_static_files; copy_plugin_static_files('need-to-order')"
```

End users do not need to rebuild the bundled assets.

### Testing

To run the frontend code in a test environment, run:

```bash
npm run dev
```

This will start a development server (usually on `localhost:5174`) which will automatically reload when changes are made to the source code.

Note: You will also need the InvenTree frontend dev server to be running on `localhost:5173` (using `invoke dev.frontend-server` in the InvenTree project).
Configure the backend to serve this plugin from the development server as
described in the [InvenTree frontend development instructions](https://docs.inventree.org/en/latest/plugins/frontend/#frontend-development).
An editable Python install alone does not enable frontend hot reload.

### Linting / Formatting

The frontend code is linted and formatted using [biomejs](https://biomejs.dev/).

To *check* the code for linting errors, run:

```bash
npm run lint
```

To *fix* any linting errors, run:

```bash
npm run lint:fix
```

Any formatting errors will be automatically fixed when you run the `lint:fix` command.

