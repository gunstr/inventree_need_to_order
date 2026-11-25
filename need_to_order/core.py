"""List parts that needs to be ordered"""

from plugin import InvenTreePlugin

from plugin.mixins import UrlsMixin, UserInterfaceMixin

from . import PLUGIN_VERSION


class NeedToOrder(UrlsMixin, UserInterfaceMixin, InvenTreePlugin):
    """NeedToOrder - custom InvenTree plugin."""

    # Plugin metadata
    TITLE = "Need To Order"
    NAME = "NeedToOrder"
    SLUG = "need-to-order"
    DESCRIPTION = "List parts that needs to be ordered"
    VERSION = PLUGIN_VERSION

    # Additional project information
    AUTHOR = "gunstr"
    WEBSITE = "https://my-project-url.com"
    LICENSE = "MIT"

    # Optionally specify supported InvenTree versions
    # MIN_VERSION = '0.18.0'
    # MAX_VERSION = '2.0.0'

    # Custom URL endpoints (from UrlsMixin)
    # Ref: https://docs.inventree.org/en/latest/plugins/mixins/urls/
    def setup_urls(self):
        """Configure custom URL endpoints for this plugin."""
        from django.urls import path

        from .views import ExampleView

        return [
            # Provide path to a simple custom view - replace this with your own views
            path("example/", ExampleView.as_view(), name="example-view"),
        ]

    # User interface elements (from UserInterfaceMixin)
    # Ref: https://docs.inventree.org/en/latest/plugins/mixins/ui/

    # Custom dashboard items
    def get_ui_dashboard_items(self, request, context: dict, **kwargs):
        """Return a list of custom dashboard items to be rendered in the InvenTree user interface."""

        # Example: only display for 'staff' users
        if not request.user or not request.user.is_staff:
            return []

        items = []

        items.append({
            "key": "need-to-order-dashboard",
            "title": "Need To Order Dashboard Item",
            "description": "Custom dashboard item",
            "icon": "ti:dashboard:outline",
            "source": self.plugin_static_file(
                "Dashboard.js:RenderNeedToOrderDashboardItem"
            ),
            "context": {
                # Provide additional context data to the dashboard item'bar': 'foo'
            },
        })

        return items
