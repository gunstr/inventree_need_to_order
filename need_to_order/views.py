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
    1. Fetches all build orders with unfulfilled quantities
    2. Calculates the deficit for each required part
    3. Subtracts on-order quantities
    4. Returns parts where need_to_order > 0
    """

    permission_classes = [permissions.IsAuthenticated]
    serializer_class = NeedToOrderResponseSerializer

    def get(self, request, *args, **kwargs):
        """Calculate and return parts that need to be ordered."""

        from build.models import BuildLine
        from build.status_codes import BuildStatus
        from django.db.models import F
        from order.models import PurchaseOrderLineItem
        from order.status_codes import PurchaseOrderStatus

        # Dictionary to store aggregated data for each part
        # Key: part_id, Value: {'name': ..., 'deficit': ..., 'on_order': ...}
        parts_data = {}

        build_lines = BuildLine.objects.filter(
            build__status__in=[BuildStatus.PENDING.value, BuildStatus.PRODUCTION.value]
        ).select_related("bom_item__sub_part")

        for line in build_lines:
            part = line.part
            deficit = line.quantity - line.consumed

            if deficit > 0:
                if part.id not in parts_data:
                    parts_data[part.id] = {
                        "part_id": part.id,
                        "part_name": part.name,
                        "part_description": part.description or "",
                        "part_image_url": "",
                        "deficit": 0,
                        "on_order": 0,
                    }
                parts_data[part.id]["deficit"] += deficit

        # Step 2: Subtract on-order quantities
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

        # Step 3: Calculate need_to_order and filter to only parts with deficit
        parts_to_order = []
        total_deficit = 0
        total_on_order = 0
        total_need_to_order = 0

        for data in parts_data.values():
            need_to_order = max(0, data["deficit"] - data["on_order"])

            if need_to_order > 0:
                data["need_to_order"] = need_to_order
                parts_to_order.append(data)
                total_deficit += data["deficit"]
                total_on_order += data["on_order"]
                total_need_to_order += need_to_order

        # Sort by need_to_order descending
        parts_to_order.sort(key=lambda x: x["need_to_order"], reverse=True)

        response_data = {
            "parts": parts_to_order,
            "total_count": len(parts_to_order),
            "total_deficit": total_deficit,
            "total_on_order": total_on_order,
            "total_need_to_order": total_need_to_order,
        }

        response_serializer = self.serializer_class(data=response_data)
        response_serializer.is_valid(raise_exception=True)

        return Response(response_serializer.data, status=200)
