from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import AdminMarkOrderCancelledView, AdminMarkOrderDoneView, AdminOrderDeleteViewSet, AdminOrderDetailViewSet, AdminOrderListViewSet, AdminRemoveShipmentStateView, MarkOrderDoneView, OrderDetailViewSet, OrderViewSet, ShipmentViewSet, CreateCartItemViewSet, UpdateCartItemViewSet, DeleteCartItemViewSet, CartGetAllItemsViewSet, CartDestroyViewSet, OrderDokuPaymentInitView, DokuNotificationView, OrderPaymentStatusView, AdminMarkShipmentShippedView, AdminMarkShipmentDeliveredView, OrderListViewSet, CheckoutCartViewSet, ShippingDomesticCostView

router = DefaultRouter()
# router.register(r'cart-items', CartItemViewSet, basename='cartitem')
router.register(r'orders', OrderViewSet, basename='order')
router.register(r'shipments', ShipmentViewSet, basename='shipment')

urlpatterns = [
    path('v1/', include(router.urls)),

    # Order List endpoint
    path('v1/orders/list', OrderListViewSet.as_view(), name='order-list'),
    path('v1/orders/<str:pk>/details', OrderDetailViewSet.as_view(), name='order-details'),
    path('v1/order/<str:order_id>/accept-order', MarkOrderDoneView.as_view(), name='accpet-order'),

    # Cart endpoints
    path('v1/cart/items', CartGetAllItemsViewSet.as_view(), name='cart-get-all-items'),
    path('v1/cart/<str:pk>/delete', CartDestroyViewSet.as_view(), name='cart-item-delete'),
    path('v1/cart/checkout', CheckoutCartViewSet.as_view(), name='checkout-cart'),
    
    # Cart Item endpoints
    path('v1/cart-item/create', CreateCartItemViewSet.as_view(), name='add-cart-item'),
    path('v1/cart-item/<str:pk>/update', UpdateCartItemViewSet.as_view(), name='update-cart-item'),
    path('v1/cart-item/<str:pk>/delete', DeleteCartItemViewSet.as_view(), name='delete-cart-item'),

    # DOKU Payment endpoints
    path(
        "v1/orders/<str:order_id>/initiate-payment/",
        OrderDokuPaymentInitView.as_view(),
        name="order-initiate-payment",
    ),
    path(
        "v1/orders/<str:order_id>/payment-status/",
        OrderPaymentStatusView.as_view(),
        name="order-payment-status",
    ),
    path(
        "v1/payments/doku/notify/",
        DokuNotificationView.as_view(),
        name="doku-notify",
    ),
    path(
        "v1/admin/shipments/<str:order_id>/mark-shipped",
        AdminMarkShipmentShippedView.as_view(),
        name="shipment-mark-shipped",
    ),
    path(
        "v1/admin/shipments/<str:order_id>/mark-delivered",
        AdminMarkShipmentDeliveredView.as_view(),
        name="shipment-mark-delivered",
    ),
    path(
        "v1/admin/shipments/<str:order_id>/return-to-process",
        AdminRemoveShipmentStateView.as_view(),
        name="shipment-mark-shipped",
    ),
    path(
        "v1/shipping/calculate-domestic-cost",
        ShippingDomesticCostView.as_view(),
        name="shipping-calculate-domestic-cost",
    ),
    
    # Admin Related
    path('v1/admin/orders-list', AdminOrderListViewSet.as_view(), name='admin-order-list'),
    path('v1/admin/<str:pk>/order-details', AdminOrderDetailViewSet.as_view(), name='admin-order-detail'),
    path('v1/admin/order/<str:pk>/delete', AdminOrderDeleteViewSet.as_view(), name='admin-order-delete'),
    path('v1/admin/order/<str:order_id>/accept-order', AdminMarkOrderDoneView.as_view(), name='accept-order'),
    path('v1/admin/order/<str:order_id>/cancel-order', AdminMarkOrderCancelledView.as_view(), name='cancel-order'),
]


