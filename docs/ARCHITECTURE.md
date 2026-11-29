# Architecture and Development

## Components

- [`core.py`](../need_to_order/core.py) registers the plugin, its dashboard
  widget and URL endpoint.
- [`Dashboard.tsx`](../frontend/src/Dashboard.tsx) requests results through
  InvenTree's API context and displays a modal. Its part-detail links use the
  configured frontend base URL.
- [`views.py`](../need_to_order/views.py) calculates shortages from InvenTree's
  build, sales-order, stock and purchase-order models.
- [`serializers.py`](../need_to_order/serializers.py) validates and formats the
  response.

The widget requests `GET /plugin/need-to-order/api/need-to-order/` when the
dashboard becomes visible, every 10 minutes while visible, and when clicked.
The click opens the modal and recalculates its contents.
The [plugin guide](../PLUGIN_GUIDE.md) defines the response and calculation.

## Calculation flow

1. Select build lines on PENDING or PRODUCTION builds. Aggregate unconsumed
   requirements and allocations by BOM component. Add unshipped requirements
   and unshipped allocations from PENDING, IN_PROGRESS and SHIPPED sales orders
   for non-virtual parts. Cap the allocation deducted from each line at that
   line's remaining requirement.
2. Select in-stock items for those exact parts. Use InvenTree's bulk allocation
   helper to subtract build, open sales-order and open transfer-order
   allocations from each stock item's quantity. Sum the remaining available
   stock by part and subtract it from the aggregated requirements.
3. Select unreceived lines on PENDING or PLACED purchase orders, convert
   supplier packs to base units and aggregate them by part.
4. Select PENDING or PRODUCTION builds for the demanded parts and aggregate
   each build's uncompleted output quantity.
5. Subtract purchase-order quantities and active build output, retain parts
   with a positive need to order, sort them by need descending, and serialize
   the results and displayed-row totals.

The calculation supports fractional quantities. Exact-part matching, held-order
behavior and over-allocation are described in the
[plugin guide](../PLUGIN_GUIDE.md#formula).

## Access and errors

The view requires authentication and uses Django ORM queries. It does not add
per-model permission checks for builds, sales, stock or purchase orders. The widget is
available to authenticated users when the UI integration is enabled.

The endpoint validates its response with Django REST Framework serializers;
exceptions are handled by InvenTree's normal API error handling. The widget
displays request errors and logs them in the browser console.

## Development

The frontend's [README](../frontend/README.md) describes its build, development
server, asset collection and lint commands. End users install the bundled
assets without rebuilding them.

The backend tests in [`test_views.py`](../need_to_order/test_views.py) exercise
the view with InvenTree models. With the plugin available on the Python path,
run them from an InvenTree source checkout using its Python environment:

```bash
python src/backend/InvenTree/manage.py test need_to_order.test_views
```

Use an isolated development/test configuration, not a production database.
See the [testing guide](TESTING_GUIDE.md) for manual scenarios.
