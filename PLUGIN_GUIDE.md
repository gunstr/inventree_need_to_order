# Need To Order Plugin - First Draft Guide

## Overview

The **Need To Order** plugin is an InvenTree plugin that helps you identify parts that need to be ordered based on active build orders and existing purchase orders. It mimics the "Required for build orders" dashboard widget concept but provides a detailed, clickable list of parts.

## How It Works

### Backend Calculation

The plugin calculates which parts need to be ordered using the following logic:

1. **Identify Active Build Orders**: Fetches all build orders with status `PENDING` or `PRODUCTION`
2. **Calculate Requirements**: For each build line, calculates `required = max(0, quantity - consumed)`
3. **Subtract Allocations**: Subtracts stock allocated to each selected build line, capped at that line's remaining requirement
4. **Subtract Available Stock**: Subtracts unallocated in-stock quantity of the exact part
5. **Subtract On-Order Quantities**: Subtracts unreceived quantities from purchase orders (status `PENDING` or `PLACED`), converted from supplier packs to base units
6. **Filter Results**: Only includes parts where `need_to_order > 0`

### Formula

For each part:
```
Required = sum of max(0, quantity - consumed) across the selected build lines
Allocated = stock allocated to those build lines
In Stock = physical in-stock quantity of the exact part, including allocated stock
Available = in-stock quantity not allocated to builds, sales, or transfer orders
Deficit = max(0, sum(max(0, line required - line allocated)) - Available)
On Order = sum of unreceived quantities in supplier packs converted to base units
Need to Order = max(0, Deficit - On Order)
```

The per-line cap prevents excess allocation on one build from covering another.
Allocated shows the actual quantity, including any excess. Stock and purchase
orders are matched to the exact part; unallocated variant or substitute stock is
not included automatically, although variant or substitute stock already allocated
to a selected build line is counted. Held build orders and purchase orders are
excluded, but allocations to held builds or open held sales/transfer orders still
reduce Available.
Quantities may be fractional; summary totals include only displayed parts.

## Components

### Backend (Python)

**File**: `need_to_order/views.py`

- **NeedToOrderView**: Main API endpoint that:
  - Queries active build orders and calculates deficits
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
  - Shows a "Calculate & View Parts" button
  - Displays brief description
  - Shows any errors that occur during calculation

- **Modal View** (opens when button is clicked):
  - **Summary Section**: Shows totals:
    - Parts to Order (count)
    - Total Deficit
    - Total On Order
    - Total Need To Order
  
  - **Parts Table**: 
    - Displays each part with:
      - Part Name and Description
      - Required, Allocated, In Stock, and Available quantities
      - Deficit quantity
      - On Order quantity
      - Need to Order (highlighted in red badge)
      - View button to navigate to part details
    - Sorted by Need to Order (descending)
    - Striped rows with hover highlighting
    - Modal grows with the table; scroll horizontally when it exceeds the screen

#### User Interactions
- Click "Calculate & View Parts" button to fetch and display data
- Loading indicator shown while calculating
- Error messages displayed if calculation fails
- Click "View" button on any part to open the part details page
- Modal can be closed and recalculated

## Installation & Setup

1. **Copy the plugin** to your InvenTree plugins directory
2. **Build the frontend**:
   ```bash
   cd frontend
   npm install
   npm run build
   ```
3. **Install the Python plugin** (follow InvenTree plugin installation guide)
4. **Enable the plugin** in InvenTree settings
5. **Enable URL integration** in the plugin settings
6. **Refresh the dashboard** to see the widget

After rebuilding the frontend, collect the updated assets from the InvenTree
repository root with its Python environment active:

```bash
python src/backend/InvenTree/manage.py shell -c "from plugin.staticfiles import copy_plugin_static_files; copy_plugin_static_files('need-to-order')"
```

Refresh the dashboard afterward to load the updated bundle.

## API Endpoint

### GET `/plugin/need-to-order/api/need-to-order/`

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
      "need_to_order": 50
    }
  ],
  "total_count": 1,
  "total_deficit": 100,
  "total_on_order": 50,
  "total_need_to_order": 50
}
```

**Fields**:
- `part_id`: Unique identifier for the part
- `part_name`: Name of the part
- `part_description`: Description of the part
- `part_image_url`: URL to part image (may be empty)
- `required`: Remaining unconsumed quantity from selected build lines
- `allocated`: Quantity allocated to those build lines
- `in_stock`: Physical in-stock quantity of the exact part
- `available`: In-stock quantity not allocated to builds or orders
- `deficit`: Remaining requirement after selected-build allocations and available stock
- `on_order`: Total quantity in active purchase orders not yet received
- `need_to_order`: Calculated quantity that needs to be ordered
- `total_count`: Number of parts that need to be ordered
- `total_deficit`: Sum of all deficits
- `total_on_order`: Sum of all on-order quantities
- `total_need_to_order`: Sum of all need-to-order quantities

## Future Enhancements

Potential improvements for future versions:

1. **Supplier Information**: Show preferred suppliers for each part
2. **Quick Create PO**: Button to quickly create purchase orders
3. **Part Search/Filter**: Search or filter the parts table
4. **Lead Time**: Show expected lead times from suppliers
5. **Stock History**: Display historical stock levels
6. **Notifications**: Alert when parts are needed urgently
7. **Scheduled Recalculation**: Auto-refresh at intervals
8. **Export to CSV**: Export the parts list
9. **Part Groups/Categories**: Filter by category
10. **Supplier Pricing**: Show current pricing information
11. **Multi-select**: Select multiple parts for bulk actions
12. **Status Colors**: Color-code parts by urgency

## Configuration

Currently, the plugin has minimal configuration needed. Future versions could include:

- Minimum threshold for displaying parts
- Status filtering for build orders
- Status filtering for purchase orders
- Auto-refresh interval
- Display preferences

## Troubleshooting

### No Parts Displayed
- Check that there are active build orders (PENDING or PRODUCTION status)
- Verify build lines have unconsumed quantities
- Check whether allocations, available stock, or purchase orders cover the requirement

### Error Messages
- If you see authentication errors, ensure you're logged in
- If you see network errors, check that the plugin is properly installed
- Check browser console for detailed error information

### Performance
- For very large numbers of parts or build orders, calculation may take a few seconds
- Consider archiving old build orders to improve performance

## Technical Details

### Status Filtering
The plugin currently considers:
- **Build Orders**: `PENDING` and `PRODUCTION` statuses
- **Purchase Orders**: `PENDING` and `PLACED` statuses

### Quantity Calculation
- Build lines: Uses the difference between `quantity` and `consumed`
- In-stock quantities use InvenTree's in-stock filter and exclude allocated quantities from Available
- Purchase order lines: Converts `quantity - received` from packs to base units

### Sorting
Results are sorted by `need_to_order` in descending order, so the most urgently needed parts appear first.

## License

MIT License - See LICENSE file for details

## Author

gunstr
