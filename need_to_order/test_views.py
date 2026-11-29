"""Tests for the need-to-order calculation."""

import json
from decimal import Decimal
from types import SimpleNamespace

from django.test import TestCase
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate

from build.models import Build, BuildItem, BuildLine
from build.status_codes import BuildStatus
from company.models import Company, SupplierPart
from order.models import (
    PurchaseOrder,
    PurchaseOrderLineItem,
    SalesOrder,
    SalesOrderAllocation,
    SalesOrderLineItem,
    SalesOrderShipment,
    TransferOrder,
    TransferOrderAllocation,
    TransferOrderLineItem,
)
from order.status_codes import PurchaseOrderStatus
from part.models import BomItem, Part
from stock.models import StockItem, StockLocation
from stock.status_codes import StockStatus

from .views import NeedToOrderView


class NeedToOrderViewTest(TestCase):
    """Exercise the endpoint with InvenTree's real models."""

    def request(self, authenticated=True):
        request = APIRequestFactory().get("/plugin/need-to-order/api/need-to-order/")
        if authenticated:
            force_authenticate(request, user=SimpleNamespace(is_authenticated=True))
        response = NeedToOrderView.as_view()(request)
        assert isinstance(response, Response)
        response.render()
        return response, json.loads(response.content)

    def test_empty_and_unauthenticated(self):
        response, data = self.request()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data["parts"], [])
        self.assertEqual(data["total_count"], 0)

        response, _ = self.request(authenticated=False)
        self.assertIn(response.status_code, (401, 403))

    def test_build_lines_and_supplier_packs(self):
        assembly = Part.objects.create(name="Assembly", assembly=True)
        component = Part.objects.create(name="Component", component=True)
        covered = Part.objects.create(name="Covered", component=True)
        bom = BomItem.objects.create(
            part=assembly, sub_part=component, quantity=Decimal("2.5")
        )
        BomItem.objects.create(part=assembly, sub_part=covered, quantity=1)
        first = Build.objects.create(
            reference="BO-0001",
            part=assembly,
            quantity=4,
            status=BuildStatus.PENDING.value,
        )
        Build.objects.create(
            reference="BO-0002",
            part=assembly,
            quantity=2,
            status=BuildStatus.PRODUCTION.value,
        )
        Build.objects.create(
            reference="BO-0003",
            part=assembly,
            quantity=100,
            status=BuildStatus.COMPLETE.value,
        )
        Build.objects.create(
            reference="BO-0004",
            part=assembly,
            quantity=100,
            status=BuildStatus.ON_HOLD.value,
        )
        BuildLine.objects.filter(build=first, bom_item=bom).update(
            consumed=Decimal("1.5")
        )

        supplier = Company.objects.create(name="Supplier", is_supplier=True)
        packed = SupplierPart.objects.create(
            part=component, supplier=supplier, SKU="PACK", pack_quantity="2.5"
        )
        covered_supplier = SupplierPart.objects.create(
            part=covered, supplier=supplier, SKU="COVERED"
        )
        placed = PurchaseOrder.objects.create(
            reference="PO-0001",
            supplier=supplier,
            status=PurchaseOrderStatus.PLACED.value,
        )
        cancelled = PurchaseOrder.objects.create(
            reference="PO-0002",
            supplier=supplier,
            status=PurchaseOrderStatus.CANCELLED.value,
        )
        held = PurchaseOrder.objects.create(
            reference="PO-0003",
            supplier=supplier,
            status=PurchaseOrderStatus.ON_HOLD.value,
        )
        PurchaseOrderLineItem.objects.create(
            order=placed, part=packed, quantity=4, received=1
        )
        PurchaseOrderLineItem.objects.create(
            order=placed, part=covered_supplier, quantity=10
        )
        PurchaseOrderLineItem.objects.create(order=cancelled, part=packed, quantity=100)
        PurchaseOrderLineItem.objects.create(order=held, part=packed, quantity=100)

        response, data = self.request()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data["total_count"], 1)
        self.assertEqual(data["parts"][0]["part_id"], component.pk)
        self.assertEqual(data["parts"][0]["required"], 13.5)
        self.assertEqual(data["parts"][0]["allocated"], 0)
        self.assertEqual(data["parts"][0]["in_stock"], 0)
        self.assertEqual(data["parts"][0]["available"], 0)
        self.assertEqual(data["parts"][0]["deficit"], 13.5)
        self.assertEqual(data["parts"][0]["on_order"], 7.5)
        self.assertEqual(data["parts"][0]["in_build"], 0)
        self.assertEqual(data["parts"][0]["need_to_order"], 6)
        self.assertEqual(data["total_deficit"], 13.5)
        self.assertEqual(data["total_on_order"], 7.5)
        self.assertEqual(data["total_in_build"], 0)
        self.assertEqual(data["total_need_to_order"], 6)

    def test_active_build_output_reduces_need_to_order(self):
        assembly = Part.objects.create(name="Assembly", assembly=True)
        component = Part.objects.create(
            name="Purchasable Assembly", assembly=True, purchaseable=True
        )
        BomItem.objects.create(part=assembly, sub_part=component, quantity=1)
        Build.objects.create(
            reference="BO-0001",
            part=assembly,
            quantity=20,
            status=BuildStatus.PENDING.value,
        )
        Build.objects.create(
            reference="BO-0002",
            part=component,
            quantity=10,
            completed=2,
            status=BuildStatus.PENDING.value,
        )
        Build.objects.create(
            reference="BO-0003",
            part=component,
            quantity=8,
            completed=3,
            status=BuildStatus.PRODUCTION.value,
        )
        Build.objects.create(
            reference="BO-0004",
            part=component,
            quantity=100,
            status=BuildStatus.ON_HOLD.value,
        )
        Build.objects.create(
            reference="BO-0005",
            part=component,
            quantity=100,
            status=BuildStatus.COMPLETE.value,
        )
        supplier = Company.objects.create(name="Supplier", is_supplier=True)
        supplier_part = SupplierPart.objects.create(
            part=component, supplier=supplier, SKU="PART"
        )
        order = PurchaseOrder.objects.create(
            reference="PO-0001",
            supplier=supplier,
            status=PurchaseOrderStatus.PLACED.value,
        )
        PurchaseOrderLineItem.objects.create(
            order=order, part=supplier_part, quantity=2
        )

        response, data = self.request()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data["total_count"], 1)
        part = data["parts"][0]
        self.assertEqual(part["required"], 20)
        self.assertEqual(part["on_order"], 2)
        self.assertEqual(part["in_build"], 13)
        self.assertEqual(part["need_to_order"], 5)
        self.assertEqual(data["total_in_build"], 13)

    def test_available_stock_excludes_allocations_and_unusable_stock(self):
        assembly = Part.objects.create(name="Assembly", assembly=True)
        component = Part.objects.create(name="Component", component=True)
        bom = BomItem.objects.create(part=assembly, sub_part=component, quantity=1)
        build = Build.objects.create(
            reference="BO-0001",
            part=assembly,
            quantity=100,
            status=BuildStatus.PENDING.value,
        )
        held = Build.objects.create(
            reference="BO-0002",
            part=assembly,
            quantity=5,
            status=BuildStatus.ON_HOLD.value,
        )
        line = BuildLine.objects.get(build=build, bom_item=bom)
        BuildLine.objects.filter(pk=line.pk).update(consumed=10)
        stock = StockItem.objects.create(part=component, quantity=50)
        StockItem.objects.create(
            part=component, quantity=100, status=StockStatus.QUARANTINED.value
        )
        BuildItem.objects.create(build_line=line, stock_item=stock, quantity=20)
        BuildItem.objects.create(
            build_line=BuildLine.objects.get(build=held, bom_item=bom),
            stock_item=stock,
            quantity=5,
        )
        supplier = Company.objects.create(name="Supplier", is_supplier=True)
        packed = SupplierPart.objects.create(
            part=component, supplier=supplier, SKU="PACK", pack_quantity="2"
        )
        order = PurchaseOrder.objects.create(
            reference="PO-0001",
            supplier=supplier,
            status=PurchaseOrderStatus.PLACED.value,
        )
        PurchaseOrderLineItem.objects.create(order=order, part=packed, quantity=5)

        response, data = self.request()
        self.assertEqual(response.status_code, 200)
        part = data["parts"][0]
        self.assertEqual(
            [
                part[key]
                for key in (
                    "required",
                    "allocated",
                    "in_stock",
                    "available",
                    "deficit",
                    "on_order",
                    "in_build",
                    "need_to_order",
                )
            ],
            [90, 20, 50, 25, 45, 10, 0, 35],
        )

        StockItem.objects.filter(pk=stock.pk).update(quantity=100)
        _, data = self.request()
        self.assertEqual(data["parts"], [])
        self.assertEqual(data["total_count"], 0)

    def test_overallocation_does_not_cover_another_build_line(self):
        assembly = Part.objects.create(name="Assembly", assembly=True)
        component = Part.objects.create(name="Component", component=True)
        bom = BomItem.objects.create(part=assembly, sub_part=component, quantity=1)
        first = Build.objects.create(
            reference="BO-0001",
            part=assembly,
            quantity=10,
            status=BuildStatus.PENDING.value,
        )
        Build.objects.create(
            reference="BO-0002",
            part=assembly,
            quantity=10,
            status=BuildStatus.PENDING.value,
        )
        stock = StockItem.objects.create(part=component, quantity=20)
        BuildItem.objects.create(
            build_line=BuildLine.objects.get(build=first, bom_item=bom),
            stock_item=stock,
            quantity=20,
        )

        _, data = self.request()
        part = data["parts"][0]
        self.assertEqual(part["required"], 20)
        self.assertEqual(part["allocated"], 20)
        self.assertEqual(part["available"], 0)
        self.assertEqual(part["deficit"], 10)
        self.assertEqual(part["need_to_order"], 10)

        BuildLine.objects.filter(build=first, bom_item=bom).update(consumed=10)
        _, data = self.request()
        part = data["parts"][0]
        self.assertEqual(part["required"], 10)
        self.assertEqual(part["allocated"], 20)
        self.assertEqual(part["need_to_order"], 10)

    def test_sales_and_transfer_allocations_reduce_available_stock(self):
        assembly = Part.objects.create(name="Assembly", assembly=True)
        component = Part.objects.create(name="Component", component=True, salable=True)
        BomItem.objects.create(part=assembly, sub_part=component, quantity=1)
        Build.objects.create(
            reference="BO-0001",
            part=assembly,
            quantity=100,
            status=BuildStatus.PENDING.value,
        )
        stock = StockItem.objects.create(part=component, quantity=50)
        customer = Company.objects.create(name="Customer", is_customer=True)
        sale = SalesOrder.objects.create(reference="SO-0001", customer=customer)
        sale_line = SalesOrderLineItem.objects.create(
            order=sale, part=component, quantity=10
        )
        shipment = SalesOrderShipment.objects.create(order=sale, reference="SHIP-1")
        SalesOrderAllocation.objects.create(
            line=sale_line, shipment=shipment, item=stock, quantity=10
        )
        source = StockLocation.objects.create(name="Source")
        target = StockLocation.objects.create(name="Target")
        transfer = TransferOrder.objects.create(
            reference="TO-0001", take_from=source, destination=target
        )
        transfer_line = TransferOrderLineItem.objects.create(
            order=transfer, part=component, quantity=5
        )
        TransferOrderAllocation.objects.create(
            line=transfer_line, item=stock, quantity=5
        )

        _, data = self.request()
        part = data["parts"][0]
        self.assertEqual(part["allocated"], 0)
        self.assertEqual(part["in_stock"], 50)
        self.assertEqual(part["available"], 35)
        self.assertEqual(part["need_to_order"], 65)
