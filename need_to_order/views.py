"""API views for the NeedToOrder plugin.

Ref: https://www.django-rest-framework.org/api-guide/views/
"""

from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import NeedToOrderResponseSerializer


class NeedToOrderView(APIView):
    """API view to calculate and return parts that need to be ordered.

    This view:
    Calculates remaining build and sales requirements, accounting for allocations,
    available stock, outstanding purchase orders and active build output.
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = NeedToOrderResponseSerializer

    def get(self, request, *args, **kwargs):
        """Calculate and return parts that need to be ordered."""

        from build.filters import annotate_allocated_quantity
        from build.models import Build, BuildLine
        from build.status_codes import BuildStatus
        from django.db.models import DecimalField, F, Q, Sum
        from django.db.models.functions import Coalesce
        from order.models import PurchaseOrderLineItem, SalesOrderLineItem
        from order.status_codes import PurchaseOrderStatus, SalesOrderStatus
        from stock.models import StockItem

        parts_data = {}

        def add_requirement(part_id, name, description, required, allocated):
            if part_id not in parts_data:
                parts_data[part_id] = {
                    "part_id": part_id,
                    "part_name": name,
                    "part_description": description or "",
                    "part_image_url": "",
                    "required": 0,
                    "allocated": 0,
                    "in_stock": 0,
                    "available": 0,
                    "deficit": 0,
                    "on_order": 0,
                    "in_build": 0,
                }
            data = parts_data[part_id]
            data["required"] += required
            data["allocated"] += allocated
            data["deficit"] += max(required - allocated, 0)

        build_lines = BuildLine.objects.filter(
            build__status__in=[BuildStatus.PENDING.value, BuildStatus.PRODUCTION.value]
        ).annotate(allocated=annotate_allocated_quantity())

        for (
            part_id,
            name,
            description,
            quantity,
            consumed,
            allocated,
        ) in build_lines.values_list(
            "bom_item__sub_part_id",
            "bom_item__sub_part__name",
            "bom_item__sub_part__description",
            "quantity",
            "consumed",
            "allocated",
        ):
            required = max(quantity - consumed, 0)
            add_requirement(part_id, name, description, required, allocated)

        sales_lines = SalesOrderLineItem.objects.filter(
            order__status__in=[
                SalesOrderStatus.PENDING.value,
                SalesOrderStatus.IN_PROGRESS.value,
                SalesOrderStatus.SHIPPED.value,
            ],
            part__isnull=False,
            part__virtual=False,
            quantity__gt=F("shipped"),
        ).annotate(
            allocated=Coalesce(
                Sum(
                    "allocations__quantity",
                    filter=Q(allocations__shipment__shipment_date__isnull=True),
                ),
                0,
                output_field=DecimalField(),
            )
        )

        for (
            part_id,
            name,
            description,
            quantity,
            shipped,
            allocated,
        ) in sales_lines.values_list(
            "part_id",
            "part__name",
            "part__description",
            "quantity",
            "shipped",
            "allocated",
        ):
            add_requirement(part_id, name, description, quantity - shipped, allocated)

        stock_items = list(
            StockItem.objects.filter(StockItem.IN_STOCK_FILTER, part_id__in=parts_data)
            .select_related("part")
            .only("pk", "part__id", "quantity")
        )
        allocations = StockItem.bulk_allocation_count(stock_items)
        for stock_item in stock_items:
            data = parts_data[stock_item.part.pk]
            data["in_stock"] += stock_item.quantity
            data["available"] += max(
                stock_item.quantity - allocations.get(stock_item.pk, 0), 0
            )

        po_lines = PurchaseOrderLineItem.objects.filter(
            order__status__in=[
                PurchaseOrderStatus.PENDING.value,
                PurchaseOrderStatus.PLACED.value,
            ],
            part__part_id__in=parts_data,
            quantity__gt=F("received"),
        ).select_related("part")

        for po_line in po_lines:
            supplier_part = po_line.part
            on_order_qty = supplier_part.base_quantity(
                po_line.quantity - po_line.received
            )
            parts_data[supplier_part.part_id]["on_order"] += on_order_qty

        builds = Build.objects.filter(
            status__in=[BuildStatus.PENDING.value, BuildStatus.PRODUCTION.value],
            part_id__in=parts_data,
            quantity__gt=F("completed"),
        ).values_list("part_id", "quantity", "completed")

        for part_id, quantity, completed in builds:
            parts_data[part_id]["in_build"] += quantity - completed

        parts_to_order = []
        total_deficit = 0
        total_on_order = 0
        total_in_build = 0
        total_need_to_order = 0

        for data in parts_data.values():
            data["deficit"] = max(0, data["deficit"] - data["available"])
            need_to_order = max(
                0, data["deficit"] - data["on_order"] - data["in_build"]
            )

            if need_to_order > 0:
                data["need_to_order"] = need_to_order
                parts_to_order.append(data)
                total_deficit += data["deficit"]
                total_on_order += data["on_order"]
                total_in_build += data["in_build"]
                total_need_to_order += need_to_order

        # Sort by need_to_order descending
        parts_to_order.sort(key=lambda x: x["need_to_order"], reverse=True)

        response_data = {
            "parts": parts_to_order,
            "total_count": len(parts_to_order),
            "total_deficit": total_deficit,
            "total_on_order": total_on_order,
            "total_in_build": total_in_build,
            "total_need_to_order": total_need_to_order,
        }

        response_serializer = self.serializer_class(data=response_data)
        response_serializer.is_valid(raise_exception=True)

        return Response(response_serializer.data, status=200)
