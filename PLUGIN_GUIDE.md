# Need To Order Plugin Guide

## Overview

The **Need To Order** plugin identifies parts needed for active build and sales
orders, taking existing purchase orders and active build output into account.

## How It Works

### Backend Calculation

The plugin calculates which parts need to be ordered using the following logic:

1. **Identify Active Build Orders**: Fetches all build orders with status `PENDING` or `PRODUCTION`
2. **Calculate Requirements**: For each build line, calculates `required = max(0, quantity - consumed)`; for each selected sales line, uses its unshipped quantity
3. **Subtract Allocations**: Subtracts stock allocated to each selected build or unshipped sales line, capped at that line's remaining requirement
4. **Subtract Available Stock**: Subtracts unallocated in-stock quantity of the exact part
5. **Subtract On-Order Quantities**: Subtracts unreceived quantities from purchase orders (status `PENDING` or `PLACED`), converted from supplier packs to base units
6. **Subtract Active Build Output**: Subtracts uncompleted quantities from builds for the required part (status `PENDING` or `PRODUCTION`)
7. **Filter Results**: Only includes parts where `need_to_order > 0`

### Formula

For each part:
```
Required = sum of unconsumed build quantities and unshipped sales quantities
Allocated = stock allocated to those build and unshipped sales lines
In Stock = physical in-stock quantity of the exact part, including allocated stock
Available = in-stock quantity not allocated to builds, sales, or transfer orders
Deficit = max(0, sum(max(0, line required - line allocated)) - Available)
On Order = sum of unreceived quantities in supplier packs converted to base units
In Build = sum of quantity - completed on active builds for the part
Need to Order = max(0, Deficit - On Order - In Build)
```

The per-line cap prevents excess allocation on one line from covering another.
Allocated shows the actual quantity, including any excess. Sales orders in
PENDING, IN_PROGRESS or SHIPPED status contribute their remaining
unshipped, non-virtual part quantities. Held build, sales and purchase orders
are excluded, but allocations to held builds or open held sales/transfer orders
still reduce Available. Active builds of the part
(PENDING or PRODUCTION) reduce Need to Order by their uncompleted output quantity.
Sales of an assembly do not expand its BOM; components enter demand through
actual build orders.
Quantities may be fractional; summary totals include only displayed parts.

### Templates, variants and substitutes

The plugin groups requirements by the exact part on each build or sales line.
It matches in-stock quantities, purchase orders and build output to that same
part; it does not automatically pool or allocate supply across templates,
variants or substitutes. Variant or substitute stock already allocated to a
selected build line, and variant stock already allocated to a selected sales
line, is counted against that line.

InvenTree can aggregate descendant variant quantities in part views and other
calculations. Consequently, plugin values can differ from InvenTree's displayed
totals for template/variant hierarchies. For example, unallocated variant stock
that InvenTree displays under a template does not reduce the plugin's shortage
for that template. Review such results manually before ordering; the plugin
does not fully reproduce InvenTree's variant and substitute handling.

## Components

### Backend (Python)

**File**: `need_to_order/views.py`

- **NeedToOrderView**: Main API endpoint that:
  - Queries active build and sales orders and calculates deficits
  - Queries active purchase orders and aggregates on-order quantities
  - Returns aggregated data with totals
  - Sorted by `need_to_order` quantity (highest first)

**File**: `need_to_order/serializers.py`

- **PartToOrderSerializer**: Serializes individual parts with their deficit, on-order, and calculated need quantities
- **NeedToOrderResponseSerializer**: Wraps the response with summary totals

**File**: `need_to_order/core.py`

- **NeedToOrder Plugin Class**: 
  - Registers the API endpoint at `/plugin/need-to-order/api/need-to-order/`
  - Adds dashboard widget available to all authenticated users
  - Uses the `RenderNeedToOrderDashboardItem` React component

### Frontend (React/TypeScript)

**File**: `frontend/src/Dashboard.tsx`

#### Dashboard Widget
- **Summary Card**: 
  - Shows the number of distinct parts needing ordering
  - Calculates when visible and refreshes every 10 minutes while visible
  - Shows a loading indicator or error icon when appropriate

- **Modal View** (opens when the widget is clicked):
  - **Summary Section**: Shows totals:
    - Parts to Order (count)
    - Total Deficit
    - Total On Order
    - Total In Build
    - Total Need To Order
  
  - **Parts Table**: 
    - Displays each part with:
      - Part Name and Description
      - Required, Allocated, In Stock, and Available quantities
      - Deficit quantity
      - On Order quantity
      - In Build quantity
      - Need to Order (highlighted in red badge)
      - View button to navigate to part details
    - Sorted by Need to Order (descending)
    - Striped rows with hover highlighting
    - Table headings stay visible when scrolling through long results; scroll
      horizontally when the table exceeds the screen

#### User Interactions
- Click the widget to open the modal and recalculate
- Loading indicator shown while calculating
- Error messages and a retry action are displayed in the modal if calculation fails
- Click "View" button on any part to open the part details page
- Modal can be closed and recalculated

## Installation & Setup

See the [installation instructions](README.md#installation).

## API Endpoint

### GET `/plugin/need-to-order/api/need-to-order/`

The endpoint requires authentication but does not perform additional per-model
permission checks.

**Response Format**:
```json
{
  "parts": [
    {
      "part_id": 1,
      "part_name": "Resistor 10k",
      "part_description": "Carbon film resistor",
      "part_image_url": "",
      "required": 130,
      "allocated": 20,
      "in_stock": 30,
      "available": 10,
      "deficit": 100,
      "on_order": 50,
      "in_build": 0,
      "need_to_order": 50
    }
  ],
  "total_count": 1,
  "total_deficit": 100,
  "total_on_order": 50,
  "total_in_build": 0,
  "total_need_to_order": 50
}
```

**Fields**:
- `part_id`: Unique identifier for the part
- `part_name`: Name of the part
- `part_description`: Description of the part
- `part_image_url`: Currently empty
- `required`: Remaining unconsumed build and unshipped sales quantities
- `allocated`: Quantity allocated to those build and unshipped sales lines
- `in_stock`: Physical in-stock quantity of the exact part
- `available`: In-stock quantity not allocated to builds or orders
- `deficit`: Remaining requirement after selected-line allocations and available stock
- `on_order`: Total quantity in active purchase orders not yet received
- `in_build`: Uncompleted quantity on active builds for this part
- `need_to_order`: Calculated quantity that needs to be ordered
- `total_count`: Number of parts that need to be ordered
- `total_deficit`: Sum of deficits for displayed parts
- `total_on_order`: Sum of on-order quantities for displayed parts
- `total_in_build`: Sum of uncompleted active build quantities for displayed parts
- `total_need_to_order`: Sum of need-to-order quantities for displayed parts

## Configuration

The calculation has no plugin-specific configuration options.

## Troubleshooting

### Widget not visible
- Check that the plugin is active and global **Enable interface integration**
  is enabled. If available, check the plugin's own interface integration too.
- Add the widget from the dashboard menu and resize it if its contents are clipped.

### No Parts Displayed
- Check that there are active build orders (PENDING or PRODUCTION status)
- Check for sales orders in PENDING, IN_PROGRESS or SHIPPED status
- Verify build lines have unconsumed quantities or sales lines have unshipped quantities
- Check whether allocations, available stock, purchase orders or builds cover the requirement

### Error Messages
- If you see authentication errors, ensure you're logged in
- Check that the plugin is active and global **Enable URL integration** is
  enabled. If available, check the plugin's own URL integration too.
- If calculation reports an unexpected API response, inspect the request in
  the browser network tab. A redirect to the frontend instead of a JSON
  response can indicate that the plugin URL is not registered, for example
  when URL integration is disabled.
- Check the browser network tab, browser console and InvenTree server logs
- If developing the frontend, see the [frontend README](frontend/README.md)
  for rebuilding and serving updated assets

### Performance
- Calculation time depends on the number of active build lines, stock items and
  purchase-order lines. Measure it with representative data in a test instance.

## Technical Details

### Status Filtering
The plugin currently considers:
- **Build Orders**: `PENDING` and `PRODUCTION` statuses
- **Sales Orders**: `PENDING`, `IN_PROGRESS` and `SHIPPED` statuses, with unshipped quantities
- **Purchase Orders**: `PENDING` and `PLACED` statuses

### Quantity Calculation
- Build lines: Uses the difference between `quantity` and `consumed`
- Sales lines: Uses `quantity - shipped`, less unshipped allocations
- In-stock quantities use InvenTree's in-stock filter and exclude allocated quantities from Available
- Purchase order lines: Converts `quantity - received` from packs to base units

### Sorting
Results are sorted by `need_to_order` in descending order, so the most urgently needed parts appear first.
