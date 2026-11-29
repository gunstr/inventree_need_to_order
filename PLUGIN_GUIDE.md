# Need To Order Plugin Guide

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
6. **Subtract Active Build Output**: Subtracts uncompleted quantities from builds for the required part (status `PENDING` or `PRODUCTION`)
7. **Filter Results**: Only includes parts where `need_to_order > 0`

### Formula

For each part:
```
Required = sum of max(0, quantity - consumed) across the selected build lines
Allocated = stock allocated to those build lines
In Stock = physical in-stock quantity of the exact part, including allocated stock
Available = in-stock quantity not allocated to builds, sales, or transfer orders
Deficit = max(0, sum(max(0, line required - line allocated)) - Available)
On Order = sum of unreceived quantities in supplier packs converted to base units
In Build = sum of quantity - completed on active builds for the part
Need to Order = max(0, Deficit - On Order - In Build)
```

The per-line cap prevents excess allocation on one build from covering another.
Allocated shows the actual quantity, including any excess. Stock and purchase
orders and build output are matched to the exact part; unallocated variant or
substitute stock is not included automatically, although variant or substitute
stock already allocated to a selected build line is counted. Held build orders
and purchase orders are excluded, but allocations to held builds or open held
sales/transfer orders still reduce Available. Active builds of the part
(PENDING or PRODUCTION) reduce Need to Order by their uncompleted output quantity.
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
- `required`: Remaining unconsumed quantity from selected build lines
- `allocated`: Quantity allocated to those build lines
- `in_stock`: Physical in-stock quantity of the exact part
- `available`: In-stock quantity not allocated to builds or orders
- `deficit`: Remaining requirement after selected-build allocations and available stock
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

### No Parts Displayed
- Check that there are active build orders (PENDING or PRODUCTION status)
- Verify build lines have unconsumed quantities
- Check whether allocations, available stock, or purchase orders cover the requirement

### Error Messages
- If you see authentication errors, ensure you're logged in
- Check that the plugin and URL integration are enabled
- Check the browser network tab, browser console and InvenTree server logs
- After rebuilding the frontend, collect the updated assets as described in the
  [installation instructions](README.md#installation)

### Performance
- Calculation time depends on the number of active build lines, stock items and
  purchase-order lines. Measure it with representative data in a test instance.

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
