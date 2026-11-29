"""API serializers for the NeedToOrder plugin.

Ref: https://www.django-rest-framework.org/api-guide/serializers/
"""

from rest_framework import serializers


class PartToOrderSerializer(serializers.Serializer):
    """Serializer for a part that needs to be ordered."""

    class Meta:
        """Meta options for this serializer."""

        fields = [
            "part_id",
            "part_name",
            "part_description",
            "part_image_url",
            "required",
            "allocated",
            "in_stock",
            "available",
            "deficit",
            "on_order",
            "in_build",
            "need_to_order",
        ]

    part_id = serializers.IntegerField(
        label="Part ID",
        help_text="Unique identifier for the part.",
    )

    part_name = serializers.CharField(
        max_length=200,
        label="Part Name",
        help_text="Name of the part.",
    )

    part_description = serializers.CharField(
        max_length=500,
        required=False,
        allow_blank=True,
        label="Part Description",
        help_text="Description of the part.",
    )

    part_image_url = serializers.URLField(
        required=False,
        allow_blank=True,
        label="Part Image URL",
        help_text="URL to the part's image.",
    )

    required = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="Required",
        help_text="Remaining quantity required by selected build and sales orders.",
    )

    allocated = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="Allocated",
        help_text="Stock allocated to the selected build and sales lines.",
    )

    in_stock = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="In Stock",
        help_text="Physical in-stock quantity of this exact part.",
    )

    available = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="Available",
        help_text="In-stock quantity not allocated to builds or orders.",
    )

    deficit = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="Deficit",
        help_text="Remaining requirement after allocations and available stock.",
    )

    on_order = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="On Order",
        help_text="Quantity currently on order.",
    )

    in_build = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="In Build",
        help_text="Uncompleted quantity on active build orders.",
    )

    need_to_order = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="Need To Order",
        help_text="Deficit less purchase orders and uncompleted build output.",
    )


class NeedToOrderResponseSerializer(serializers.Serializer):
    """Response serializer for the need to order API."""

    class Meta:
        """Meta options for this serializer."""

        fields = [
            "parts",
            "total_count",
            "total_deficit",
            "total_on_order",
            "total_in_build",
            "total_need_to_order",
        ]

    parts = PartToOrderSerializer(
        many=True,
        label="Parts To Order",
        help_text="List of parts that need to be ordered.",
    )

    total_count = serializers.IntegerField(
        label="Total Count",
        help_text="Total number of parts that need to be ordered.",
    )

    total_deficit = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="Total Deficit",
        help_text="Total deficit across all parts.",
    )

    total_on_order = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="Total On Order",
        help_text="Total quantity on order across all parts.",
    )

    total_in_build = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="Total In Build",
        help_text="Total uncompleted quantity on active build orders.",
    )

    total_need_to_order = serializers.DecimalField(
        max_digits=50,
        decimal_places=15,
        coerce_to_string=False,
        label="Total Need To Order",
        help_text="Total quantity that needs to be ordered.",
    )
