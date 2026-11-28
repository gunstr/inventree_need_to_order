"""Tests for the need-to-order calculation."""

import json
from decimal import Decimal
from types import SimpleNamespace

from django.test import TestCase
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate

from build.models import Build, BuildLine
from build.status_codes import BuildStatus
from company.models import Company, SupplierPart
from order.models import PurchaseOrder, PurchaseOrderLineItem
from order.status_codes import PurchaseOrderStatus
from part.models import BomItem, Part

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
        self.assertEqual(data["parts"][0]["deficit"], 13.5)
        self.assertEqual(data["parts"][0]["on_order"], 7.5)
        self.assertEqual(data["parts"][0]["need_to_order"], 6)
        self.assertEqual(data["total_deficit"], 13.5)
        self.assertEqual(data["total_on_order"], 7.5)
        self.assertEqual(data["total_need_to_order"], 6)
