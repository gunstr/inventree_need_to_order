# Need To Order Plugin - Architecture Overview

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    InvenTree Dashboard                       │
│                                                               │
│  ┌────────────────────────────────────────────────────────┐  │
│  │       Need To Order Widget (React Component)           │  │
│  │                                                         │  │
│  │  ┌──────────────────────────────────────────────────┐  │  │
│  │  │  Dashboard.tsx Component                         │  │  │
│  │  │  - State management (modalOpened, loading, etc)  │  │  │
│  │  │  - API communication                             │  │  │
│  │  │  - Renders summary card and modal                │  │  │
│  │  └──────────────────────────────────────────────────┘  │  │
│  │                      │                                   │  │
│  │                      │ onClick: Calculate               │  │
│  │                      ▼                                   │  │
│  │  ┌──────────────────────────────────────────────────┐  │  │
│  │  │  Modal - Parts Table & Summary                   │  │  │
│  │  │  - Display totals                                │  │  │
│  │  │  - Display parts list                            │  │  │
│  │  │  - Navigate to part details                      │  │  │
│  │  └──────────────────────────────────────────────────┘  │  │
│  └────────────────────────────────────────────────────────┘  │
└────────────────────────────────┬──────────────────────────────┘
                                 │
                  HTTP GET Request (context.api)
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────┐
│          InvenTree Backend / Django REST API                │
│                                                               │
│  ┌────────────────────────────────────────────────────────┐  │
│  │  Endpoint: /plugin/need-to-order/api/need-to-order/│  │
│  │                                                         │  │
│  │  NeedToOrderView (views.py)                            │  │
│  │  - Requires authentication                             │  │
│  │  - GET method processes request                        │  │
│  │  - Returns serialized response                         │  │
│  │  │                                                     │  │
│  │  │ 1. Query Active Build Orders                       │  │
│  │  │    ├─ Status: PENDING, PRODUCTION                 │  │
│  │  │    └─ Fetch all BuildLine records                  │  │
│  │  │                                                     │  │
│  │  │ 2. Calculate Deficits                              │  │
│  │  │    ├─ Subtract consumed and line allocations       │  │
│  │  │    └─ Aggregate by part and subtract available stock │ │
│  │  │                                                     │  │
│  │  │ 3. Query Active Purchase Orders                    │  │
│  │  │    ├─ Status: PENDING, PLACED                      │  │
│  │  │    └─ Fetch PurchaseOrderLineItem records              │  │
│  │  │                                                     │  │
│  │  │ 4. Calculate On-Order Quantities                   │  │
│  │  │    ├─ Convert unreceived packs to base units       │  │
│  │  │    └─ Aggregate by part_id                         │  │
│  │  │                                                     │  │
│  │  │ 5. Calculate Need to Order                         │  │
│  │  │    ├─ For each part: need = max(0, def - ordered)  │  │
│  │  │    └─ Filter to parts where need > 0              │  │
│  │  │                                                     │  │
│  │  │ 6. Sort & Format                                   │  │
│  │  │    ├─ Sort by need_to_order (descending)           │  │
│  │  │    └─ Build response with totals                   │  │
│  │  │                                                     │  │
│  │  └─ Serialization (serializers.py)                    │  │
│  │     ├─ PartToOrderSerializer                          │  │
│  │     └─ NeedToOrderResponseSerializer                  │  │
│  │                                                         │  │
│  └────────────────────────────────────────────────────────┘  │
│                           │                                   │
│                      JSON Response                            │
│                           │                                   │
└───────────────────────────┼────────────────────────────────┘
                            │
                            ▼
                ┌──────────────────────────────┐
                │  JSON Response Body          │
                │                              │
                │  parts: [                    │
                │    {part_id, name, ...},     │
                │    ...                       │
                │  ]                           │
                │  total_count: N              │
                │  total_deficit: X            │
                │  total_on_order: Y           │
                │  total_need_to_order: Z      │
                └──────────────────────────────┘
                            │
                            ▼
                ┌──────────────────────────────┐
                │  Frontend Processes Response │
                │  - Update state              │
                │  - Re-render component       │
                │  - Display modal             │
                └──────────────────────────────┘
```

## Component Details

### Frontend Component (Dashboard.tsx)

```
NeedToOrderDashboardItem
│
├─ State:
│  ├─ modalOpened: boolean
│  ├─ loading: boolean
│  ├─ error: string | null
│  └─ data: NeedToOrderResponse | null
│
├─ Event Handlers:
│  ├─ handleFetchData()
│  │  ├─ Set loading = true
│  │  ├─ Fetch from API
│  │  ├─ Set loading = false
│  │  └─ Set data or error
│  │
│  └─ View links navigate to part details
│
├─ Rendering:
│  ├─ Dashboard Card (always visible)
│  │  ├─ Title and description
│  │  ├─ Calculate button
│  │  └─ Error alert (if error)
│  │
│  └─ Modal (conditional)
│     ├─ Summary section (4 stat cards)
│     └─ Table (parts list with actions)
│
└─ Dependencies:
   ├─ @inventreedb/ui (context, version checking)
   ├─ @mantine/core (UI components)
   └─ @tabler/icons-react (icons)
```

### Backend View (views.py)

```
NeedToOrderView extends APIView
│
├─ Permission: IsAuthenticated
│
└─ GET Method:
   ├─ Initialize parts_data dictionary
   │
   ├─ Step 1: Fetch Active Build Orders
   │  ├─ Filter by status (PENDING, PRODUCTION)
   │  ├─ For each build order:
   │  │  └─ Fetch all BuildLine records
   │  │
   │  └─ For each build item:
   │     ├─ Subtract consumed and allocated quantities
   │     ├─ Initialize or update parts_data[part_id]
   │     └─ Aggregate remaining requirements by part
   │
   ├─ Fetch in-stock items and subtract their allocations
   │  └─ Subtract available stock from remaining requirements
   │
   ├─ Step 2: Fetch Active Purchase Orders
   │  ├─ Filter by status (PENDING, PLACED)
   │  ├─ Fetch PurchaseOrderLineItem records
   │  │
   │  └─ For each line:
   │     ├─ Convert quantity - received from packs to base units
   │     └─ Aggregate parts_data[part_id]['on_order'] += on_order
   │
   ├─ Step 3: Calculate Need to Order
   │  ├─ For each part in parts_data:
   │  │  ├─ need_to_order = max(0, deficit - on_order)
   │  │  ├─ If need_to_order > 0:
   │  │  │  └─ Add to parts_to_order list
   │  │  └─ Update totals
   │  │
   │  └─ Sort parts_to_order by need_to_order (descending)
   │
   └─ Return Serialized Response
      ├─ Validate with NeedToOrderResponseSerializer
      └─ Return JSON with status 200
```

### Data Models Used

```
Build Order
├─ id: integer
├─ status: enum (PENDING, PRODUCTION, etc)
└─ build_lines (reverse relationship)
   │
   └─ BuildLine (many)
      ├─ id: integer
      ├─ build: ForeignKey → Build
      ├─ bom_item: ForeignKey → BomItem (whose sub_part is the Part)
      ├─ quantity: decimal
      └─ consumed: decimal

Purchase Order
├─ id: integer
├─ status: enum (PENDING, PLACED, etc)
└─ lines (reverse relationship)
   │
   └─ PurchaseOrderLineItem (many)
      ├─ id: integer
      ├─ order: ForeignKey → PurchaseOrder
      ├─ part: ForeignKey → SupplierPart → Part
      ├─ quantity: decimal
      └─ received: decimal

Part
├─ id: integer
├─ name: string
└─ description: string
```

## Data Flow Sequence

```
1. User clicks "Calculate & View Parts"
   │
   ├─ Dashboard.handleFetchData() called
   │  ├─ Set loading = true
   │  └─ Fetch GET /plugin/need-to-order/api/need-to-order/
   │
2. Backend receives request
   │
   ├─ NeedToOrderView.get() processes request
   │  ├─ Query Build table (status: PENDING, PRODUCTION)
   │  ├─ For each order, query BuildLine table
   │  ├─ Aggregate by part_id, calculate deficits
   │  ├─ Query PurchaseOrder table (status: PENDING, PLACED)
   │  ├─ For each order, query PurchaseOrderLineItem table
   │  ├─ Aggregate by part_id, calculate on-order
   │  ├─ Calculate need_to_order = deficit - on_order
   │  ├─ Filter parts where need_to_order > 0
   │  ├─ Sort by need_to_order descending
   │  └─ Serialize and return JSON
   │
3. Backend sends response
   │
   ├─ Response contains:
   │  ├─ parts: array of objects with:
   │  │  ├─ part_id
   │  │  ├─ part_name
   │  │  ├─ part_description
   │  │  ├─ required, allocated, in_stock, available
   │  │  ├─ deficit
   │  │  ├─ on_order
   │  │  └─ need_to_order
   │  ├─ total_count
   │  ├─ total_deficit
   │  ├─ total_on_order
   │  └─ total_need_to_order
   │
4. Frontend receives response
   │
   ├─ Set data = response
   ├─ Set loading = false
   ├─ Set modalOpened = true
   └─ Re-render component
       │
       ├─ Display summary stats
       └─ Display parts table
           │
           └─ User can click "View" to navigate to part
```

## Key Design Decisions

### 1. Server-Side Calculation
**Decision**: All calculations are performed server-side
**Rationale**: 
- Consistency across all users
- Accuracy of data
- No duplicate logic
- Security (no sensitive calculations exposed to frontend)

### 2. Status Filtering
**Decision**: Only include PENDING and PRODUCTION build orders, PENDING and PLACED purchase orders
**Rationale**:
- Completed/archived orders are not relevant
- Canceled orders should be excluded
- Aligns with workflow (not interested in historical data)
- On-hold orders are excluded

The calculation subtracts selected-build allocations and unallocated in-stock
quantity without double-counting. Quantities can be fractional. Purchase order
quantities are converted from supplier packs to base units. Stock is matched to
the exact part; unallocated variant and substitute stock is not included.

### 3. Aggregation Strategy
**Decision**: Use dictionary aggregation rather than complex queries
**Rationale**:
- Code readability
- Easier to maintain
- Performance acceptable for typical dataset sizes
- Clearer calculation logic

### 4. Sorting Order
**Decision**: Sort by need_to_order descending (highest first)
**Rationale**:
- Most urgent items appear first
- Helps user prioritize purchasing
- Better UX than alphabetical

### 5. Frontend Modal Pattern
**Decision**: Use modal dialog to display detailed results
**Rationale**:
- Separates calculation from summary display
- Doesn't clutter main dashboard
- User controls when calculation runs
- Can recalculate easily

### 6. Read-Only Operations
**Decision**: Plugin only reads data, never modifies
**Rationale**:
- Lower risk (no side effects)
- Simple permission model
- Can't create cascading issues
- Safe for all user types

## Performance Considerations

### Database Queries
- Build Order query: O(n) where n = number of active build orders
- Build Item query: O(m) where m = number of build items
- Purchase Order query: O(p) where p = number of active purchase orders
- Purchase Order Line query: O(q) where q = number of purchase order lines

### In-Memory Processing
- Dictionary aggregation: O(n + m + p + q)
- Sorting: O(k log k) where k = number of parts to display

### Optimization Opportunities
1. Use database aggregation instead of Python loops (future)
2. Cache results with TTL (future)
3. Paginate large result sets (future)
4. Add query filtering options (future)

## Security Considerations

### Authentication
- Required for all API requests
- Uses InvenTree's authentication system

### Authorization
- Widget visible to all authenticated users
- API enforces IsAuthenticated permission

### Data Validation
- API responses are serialized/validated before return
- Frontend validates response structure
- No user input accepted (read-only)

### SQL Injection
- Uses Django ORM (parameterized queries)
- No raw SQL queries

## Error Handling

### Backend
```
Try:
  - Fetch build orders
  - Fetch build items
  - Fetch purchase orders
  - Fetch purchase order lines
  - Aggregate and calculate
Except:
  - Return 500 error with message
Finally:
  - Serializer validates response
```

### Frontend
```
Try:
  - Fetch from API
  - Parse JSON response
Catch:
  - Display error alert
  - Log to console
  - Show generic error message
Finally:
  - Set loading = false
  - Allow user to retry
```

## Extensibility

### Adding Features
1. **Filtering**: Add query parameters to API endpoint
2. **Sorting**: Add sort parameter to API
3. **Pagination**: Implement limit/offset parameters
4. **Export**: Create new endpoint for CSV/PDF export
5. **Notifications**: Add background task to alert users
6. **History**: Store calculations with timestamp

### Modifying Calculations
1. Edit `NeedToOrderView.get()` method
2. Update relevant serializers if needed
3. Update frontend to match new response format
4. Add tests for new logic

### Styling Changes
1. Edit Dashboard.tsx component
2. Use Mantine component props for styling
3. Rebuild frontend: `npm run build`

## Testing Strategy

### Unit Tests (Backend)
- Test calculation logic with mock data
- Test serializer validation
- Test permission checks

### Integration Tests
- Test API endpoint with real database
- Test with various build order/PO scenarios
- Test error conditions

### Frontend Tests
- Test component rendering
- Test API communication
- Test error handling
- Test navigation

### Manual Testing
- See TESTING_GUIDE.md

## Deployment

### Installation Steps
1. Copy plugin to plugins directory
2. Build frontend: `cd frontend && npm install && npm run build`
3. Install plugin (using pip or manual)
4. Enable plugin in InvenTree
5. Clear browser cache
6. Restart Django (if needed)

### Environment Requirements
- Python 3.9+
- Django (via InvenTree)
- Node.js 16+ (for building frontend)
- npm 7+ (for installing frontend deps)

### Dependencies
**Backend**: None (uses InvenTree built-ins)
**Frontend**: See frontend/package.json
