# Need To Order Plugin - Testing Guide

Use an isolated test instance and test data for these scenarios. Do not modify
production orders or stock to perform them.

For representative pre-release testing, a copy of production data can be useful.
Protect and restrict access to the copy, and anonymize sensitive data where
practical. Isolate the test instance from production databases, integrations,
email and background jobs before starting it; the plugin is read-only, but the
InvenTree instance and other plugins can perform writes or send notifications.
Check the calculated shortages against known build and sales orders, including
allocations, stock, purchases and active builds.

If templates, variants or substitutes are present, review results separately:
the plugin uses exact-part matching rather than InvenTree's variant-aware
aggregations. See [templates, variants and substitutes](../PLUGIN_GUIDE.md#templates-variants-and-substitutes).

## Automated backend tests

With the plugin installed and the InvenTree Python environment active, run
from the InvenTree source checkout:

```bash
python src/backend/InvenTree/manage.py test need_to_order.test_views
```

Django creates a separate test database for the tests and removes it afterward.
Use an isolated development configuration, not a production database.

## Pre-Testing Checklist

### Prerequisites
- [ ] InvenTree instance is running and accessible
- [ ] You have admin/staff access to InvenTree
- [ ] Plugin is installed in InvenTree
- [ ] Plugin is enabled in InvenTree settings
- [ ] Global URL and interface integrations are enabled; if available, the
      plugin's own URL and interface integrations are enabled too

## Setup Test Data

Before testing, ensure there are no other pending or production builds in the
test instance, no other active purchase or sales orders for the test parts,
and no existing allocations or additional usable stock for those parts.

### 1. Create Test Parts
Create several parts in InvenTree with different stock levels:
- Part A: "IC Chip" - Current stock: 10, unallocated
- Part B: "Resistor 10k" - Current stock: 50, unallocated
- Part C: "Capacitor" - Current stock: 5, unallocated

### 2. Create Build Orders
Create assemblies with BOM lines and build orders with statuses **PENDING** or
**PRODUCTION**. The following quantities describe the resulting build lines
and their consumed amounts:

**Build Order 1** (PENDING):
- Part A: Quantity 100, Consumed 80 (Required: 20)
- Part B: Quantity 200, Consumed 150 (Required: 50)

**Build Order 2** (PRODUCTION):
- Part A: Quantity 50, Consumed 20 (Required: 30)
- Part C: Quantity 100, Consumed 90 (Required: 10)

Expected Aggregated Requirements before stock:
- Part A: 50 (20 + 30)
- Part B: 50
- Part C: 10

### 3. Create Purchase Orders
Create purchase orders with status **PENDING** or **PLACED** using supplier
parts with a pack quantity of 1:

**Purchase Order 1** (PENDING):
- Part A: Quantity 40, Received 0 (On Order: 40)
- Part C: Quantity 20, Received 5 (On Order: 15)

**Purchase Order 2** (PLACED):
- Part B: Quantity 60, Received 0 (On Order: 60)

Expected On Order:
- Part A: 40
- Part B: 60
- Part C: 15

## Testing Scenarios

### Test 1: Basic Calculation
**Objective**: Verify the plugin calculates correctly

**Steps**:
1. Navigate to InvenTree Dashboard
2. Locate the "Need To Order" widget
3. Check that the widget shows zero, then click the widget
4. Verify the empty-results message
5. Reduce Part A's purchase order quantity to 30 and calculate again

**Expected Results**:
- No parts are displayed: each requirement is covered by stock and/or orders.
- After reducing the purchase order quantity, Part A should show:
  Required 50, Allocated 0, In Stock 10, Available 10, Deficit 40,
  On Order 30, Need To Order 10.

### Test 2: Modal Display
**Objective**: Verify UI displays correctly

**Steps**:
1. Use the shortage created in Test 1 and click the widget
2. Wait for modal to open
3. Verify all columns are visible:
   - Part Name
   - Required
   - Allocated
   - In Stock
   - Available
   - Deficit
   - On Order
   - In Build
   - Need To Order (red badge)
   - View button

**Expected Results**:
- [ ] Modal title shows "Need To Order"
- [ ] Summary section shows totals (5 cards)
- [ ] Table displays the parts that still need ordering
- [ ] Numbers formatted with thousand separators
- [ ] "Need To Order" values highlighted in red
- [ ] All rows have "View" buttons
- [ ] With enough rows to scroll, column headings remain visible
- [ ] Table scrolls horizontally on mobile

### Test 3: Part Navigation
**Objective**: Verify clicking View button navigates correctly

**Steps**:
1. With the modal open, Ctrl-click (or Cmd-click on macOS) "View" on a part
2. Verify the part opens in a new tab and the original modal remains open
3. Return to the original tab and click "View" normally

**Expected Results**:
- [ ] Browser URL uses the configured frontend base, e.g. `/web/part/{part_id}/details`
- [ ] Part details page loads correctly
- [ ] Part information matches what was shown in table

### Test 4: Error Handling
**Objective**: Verify error messages display correctly

**Steps**:
1. Close the modal if open
2. In the test instance, use browser developer tools to block the plugin API request
3. Click the widget
4. Wait for the error

**Expected Results**:
- [ ] Loading spinner shows during calculation
- [ ] Error icon appears in the widget and an error alert appears in the modal
- [ ] Error message is descriptive
- [ ] After unblocking the request, Retry loads the results
- [ ] Browser console shows error details

### Test 5: Empty Results
**Objective**: Verify behavior when no parts need ordering

**Steps**:
1. Use a test instance with no pending or production builds and no unshipped
   lines on pending, in-progress or shipped sales orders
2. Click the widget
3. Result should show no parts

**Expected Results**:
- [ ] Modal opens
- [ ] Widget count is zero
- [ ] "No parts to order" message displays
- [ ] Table and summary are not displayed

### Test 6: Multiple Recalculations
**Objective**: Verify plugin can recalculate multiple times

**Steps**:
1. Click the widget
2. Wait for modal
3. Close modal
4. Click the widget again
5. Close the modal and modify test data in another browser tab
6. Click the widget again
7. Verify new data is displayed

**Expected Results**:
- [ ] Each calculation fetches fresh data
- [ ] Changes to build orders are reflected
- [ ] Widget count matches the number of distinct parts in the table
- [ ] No stale data is shown
- [ ] Loading state works consistently

### Test 7: Performance
**Objective**: Verify performance with larger datasets

**Steps**:
1. Create 50+ test parts
2. Create 10+ build orders
3. Create 20+ purchase orders
4. Click the widget
5. Measure response time

**Expected Results**:
- [ ] Record the response time and compare it with your deployment's needs
- [ ] Browser doesn't freeze
- [ ] All data displayed correctly
- [ ] Scrolling is smooth

### Test 8: Authentication Check
**Objective**: Verify the endpoint requires authentication

**Steps**:
1. Log out or use incognito mode
2. Try to access dashboard without logging in
3. Log in as non-staff user
4. Verify widget is visible
5. Click the widget

**Expected Results**:
- [ ] Dashboard requires authentication
- [ ] Non-authenticated users can't access
- [ ] All authenticated users can see widget
- [ ] API requires authentication

The plugin does not apply additional per-model permission checks.

## Browser Compatibility Testing

Test in different browsers:
- [ ] Chrome/Chromium
- [ ] Firefox
- [ ] Safari
- [ ] Edge
- [ ] Mobile Safari
- [ ] Chrome Mobile

## Responsiveness Testing

Test on different screen sizes:
- [ ] Desktop (1920x1080)
- [ ] Tablet (768x1024)
- [ ] Mobile (375x667)

Verify:
- [ ] Modal size adjusts appropriately
- [ ] Table scrolls horizontally on small screens
- [ ] All buttons are clickable on touch devices
- [ ] Text is readable at all sizes

## Data Validation

Verify calculations with known values:

**Test Case 1**:
```
Build line: Part X, Qty 100, Consumed 60 → Required 40
Assume no allocated or in-stock quantity → Deficit 40
Purchase Order: Part X, Qty 20, Received 0 → On Order 20
Active build for Part X: Qty 10, Completed 2 → In Build 8
Expected Need to Order: 40 - 20 - 8 = 12 ✓
```

**Test Case 2**:
```
Build line: Part Y, Qty 50, Consumed 0 → Required 50
Assume no allocated or in-stock quantity → Deficit 50
Build order: Part Y, Qty 20, Completed 5, PENDING → In Build 15
Build order: Part Y, Qty 100, ON_HOLD → Excluded
Expected Need to Order: 50 - 15 = 35 ✓
```

For sales-order demand, also verify a sales-only part with quantity 20, shipped
5 and 5 allocated to unshipped shipments. With 8 in stock, of which 2 more are
allocated to a held sales order, available stock is 1. Its deficit is
15 - 5 - 1 = 9. Held sales orders do not add demand. A sales order for an
assembly does not add its BOM components unless there is an actual build order.

**Test Case 3**:
```
Build line 1: Part Y, Qty 50, Consumed 10 → Required 40
Build line 2: Part Y, Qty 30, Consumed 5 → Required 25
Assume no allocated or in-stock quantity
Aggregated Deficit: 40 + 25 = 65
Purchase Order 1: Part Y, Qty 30, Received 10 → On Order 20
Purchase Order 2: Part Y, Qty 20, Received 0 → On Order 20
Aggregated On Order: 20 + 20 = 40
Expected Need to Order: 65 - 40 = 25 ✓
```

**Test Case 4**:
```
Required 100, allocated to selected builds 20
In Stock 50, including 5 allocated elsewhere → Available 25
Deficit: 100 - 20 - 25 = 55
On Order 10 → Need to Order 45
```

## Regression Testing Checklist

After each change, verify:
- [ ] Dashboard still loads
- [ ] Widget is visible
- [ ] Widget loads the count and opens the modal when clicked
- [ ] Modal opens and closes correctly
- [ ] Table displays data
- [ ] Part navigation works
- [ ] No JavaScript errors in console
- [ ] API endpoint returns valid JSON
- [ ] All calculations are correct

## Troubleshooting During Testing

| Issue | Solution |
|-------|----------|
| Widget not visible | Check the plugin and interface integration are enabled, then add it to the dashboard |
| Widget contents are clipped | Resize the dashboard widget |
| Widget does nothing | Check browser console for errors, verify API endpoint |
| Unexpected API response | Check URL integration and look for a redirect in the browser network tab |
| Modal doesn't open | Check network tab in DevTools, verify backend is running |
| Data not updating | Try refreshing page, check calculation in SQL query |
| Performance issues | Check database query performance, limit test data |
| Styling looks wrong | Refresh the browser and check that the installed plugin assets are current |

## Submitting Test Results

When testing is complete, provide:
1. Environment details (Python version, InvenTree version)
2. Number of test parts/build orders/purchase orders created
3. Test scenarios passed/failed
4. Any errors or unexpected behaviors
5. Performance measurements
6. Browser/device combinations tested
7. Screenshots of key screens
8. Any console errors or warnings

## Notes

- Backend calculations are deterministic - same data should always produce same results
- Each calculation fetches fresh data
- No data is modified by the plugin (read-only operation)
- Build orders and purchase orders must have correct status for inclusion
- Partial quantities are handled correctly (consumed < quantity)
