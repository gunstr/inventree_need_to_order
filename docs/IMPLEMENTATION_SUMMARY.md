# Need To Order Plugin - Implementation Summary

## What Was Built

A complete first-draft InvenTree plugin that identifies and displays parts that need to be ordered based on active build orders and existing purchase orders.

## Key Features

### 1. Backend API (`need_to_order/views.py`)
- **Intelligent Calculation Engine**:
  - Fetches active build orders (PENDING, PRODUCTION)
  - Calculates unconsumed requirements and subtracts allocations and available stock
  - Aggregates deficits by part
  - Subtracts active purchase order quantities
  - Filters to only show parts where `deficit - on_order > 0`
  - Sorts by need_to_order descending (most urgent first)

- **Response Data**:
  - Individual part details with deficit, on_order, and need_to_order values
  - Summary totals (count, total deficit, total on order, total need to order)
  - Ready for frontend consumption

### 2. Data Serializers (`need_to_order/serializers.py`)
- **PartToOrderSerializer**: Defines structure for individual parts
- **NeedToOrderResponseSerializer**: Wraps response with summary statistics
- Proper validation and documentation via help_text

### 3. Plugin Configuration (`need_to_order/core.py`)
- Registers API endpoint: `/plugin/need-to-order/api/need-to-order/`
- Adds dashboard widget for all authenticated users
- Integrates with InvenTree plugin system using mixins
- Proper metadata (title, description, version, author, etc.)

### 4. Frontend Dashboard Widget (`frontend/src/Dashboard.tsx`)
- **Summary Card Display**:
  - Shows plugin title and description
  - Action button to calculate and fetch data
  - Shows loading state during calculation
  - Displays error alerts if calculation fails

- **Modal Dialog**:
  - **Statistics Section**:
    - Parts to Order count
    - Total Deficit quantity
    - Total On Order quantity
    - Total Need To Order quantity
    - Formatted with thousand separators
  
  - **Interactive Parts Table**:
    - Part Name and Description (clickable rows lead to part details)
    - Deficit quantity (right-aligned)
    - On Order quantity (right-aligned)
    - Need To Order quantity (highlighted in red badge)
    - View button for each part
    - Striped rows with hover effects
    - Responsive design for mobile screens
    - Sorted by Need to Order (highest first)

- **User Interactions**:
  - Click "Calculate & View Parts" to fetch data
  - Click "View" button on parts to navigate to part details page
  - Modal can be closed and reopened for recalculation

## File Structure

```
need_to_order/
├── __init__.py          # Version info
├── core.py              # Plugin class and dashboard registration
├── views.py             # API view with calculation logic
├── serializers.py       # API response serializers
└── static/              # Built frontend files

frontend/
├── src/
│   ├── Dashboard.tsx    # Main React component
│   └── vite-env.d.ts
├── package.json         # Dependencies
├── tsconfig.json        # TypeScript config
└── vite.config.ts       # Vite build config
```

## Technical Highlights

1. **Efficient Data Aggregation**:
   - Single pass through build lines to calculate deficits
   - Aggregates by part ID to avoid duplicate processing
   - Properly handles multiple build orders for same part

2. **Status Filtering**:
   - Build Orders: Only active (PENDING, PRODUCTION)
   - Purchase Orders: Only active (PENDING, PLACED)
   - Properly accounts for partially received/consumed items

3. **Frontend Best Practices**:
   - TypeScript for type safety
   - React hooks for state management
   - Mantine UI components for consistent styling
   - Error handling and loading states
   - Responsive design

4. **API Integration**:
   - Uses InvenTree's context API client and backend host
   - Proper error handling for network failures
   - JSON response validation

## Build Status

✅ **Python**: All files compile successfully
✅ **Frontend**: TypeScript builds without errors
✅ **Dependencies**: All npm packages installed

## How to Use

1. **Install the plugin** in your InvenTree instance
2. **Navigate to Dashboard**
3. **Click the "Need To Order" widget's "Calculate & View Parts" button**
4. **Review the parts that need to be ordered**
5. **Click "View" to navigate to any part for more details or to create a purchase order**

## Formula Used

```
For each part in active build orders:
  Required = sum of unconsumed quantities on selected build lines
  Deficit = max(0, sum(max(0, line required - line allocated)) - available stock)
  On Order = sum(unreceived supplier packs converted to base units)
  Need to Order = max(0, Deficit - On Order)
  
Show only parts where Need to Order > 0
Sort by Need to Order (descending)
```

Available stock excludes build, sales, and transfer allocations. Held builds
and purchase orders and unallocated variant or substitute stock are excluded.

## Example Output

```json
{
  "parts": [
    {
      "part_id": 42,
      "part_name": "IC 555 Timer",
      "part_description": "NE555 Oscillator IC",
      "required": 150,
      "allocated": 0,
      "in_stock": 0,
      "available": 0,
      "deficit": 150,
      "on_order": 100,
      "need_to_order": 50
    },
    {
      "part_id": 15,
      "part_name": "Capacitor 100uF",
      "part_description": "Electrolytic Capacitor",
      "required": 500,
      "allocated": 0,
      "in_stock": 0,
      "available": 0,
      "deficit": 500,
      "on_order": 0,
      "need_to_order": 500
    }
  ],
  "total_count": 2,
  "total_deficit": 650,
  "total_on_order": 100,
  "total_need_to_order": 550
}
```

## Next Steps for Enhancement

The plugin is ready for use but can be extended with:
- Supplier integration and pricing
- Quick purchase order creation
- Search and filtering capabilities
- Lead time information
- Export functionality
- Scheduled auto-refresh
- Alert/notification system
- Part categorization and grouping
- Bulk actions for multiple parts
- Status color coding by urgency

## Notes

- The plugin respects InvenTree's permission system (requires authenticated users)
- All calculations are performed server-side for consistency
- Frontend only displays what the backend calculates
- API endpoint properly integrates with InvenTree's plugin routing
