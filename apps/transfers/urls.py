"""
URL configuration for the transfers app.
"""
from django.urls import path
from . import views

app_name = 'transfers'

urlpatterns = [
    # Transfer List and CRUD
    path('', views.TransferListView.as_view(), name='transfer_list'),
    path('create/', views.TransferCreateView.as_view(), name='transfer_create'),
    path('<int:pk>/edit/', views.TransferEditView.as_view(), name='transfer_edit'),
    path('products/', views.TransferItemHistoryView.as_view(), name='transfer_item_history'),
    path('<int:pk>/', views.TransferDetailView.as_view(), name='transfer_detail'),
    
    # Transfer Actions
    path('<int:pk>/send/', views.TransferSendView.as_view(), name='transfer_send'),
    path('<int:pk>/receive/', views.TransferReceiveView.as_view(), name='transfer_receive'),
    path('<int:pk>/dispute/', views.TransferDisputeView.as_view(), name='transfer_dispute'),
    path('<int:pk>/close/', views.TransferCloseView.as_view(), name='transfer_close'),
    path('<int:pk>/cancel/', views.TransferCancelView.as_view(), name='transfer_cancel'),
    
    # Transfer API
    path('api/<int:pk>/detail/', views.api_transfer_detail, name='api_transfer_detail'),
    path('api/batches/', views.get_batches_for_transfer, name='api_batches'),
    path('api/batch-details/', views.get_batch_details, name='api_batch_details'),
    path('api/requests/summary/', views.api_request_summary, name='api_request_summary'),
    path('api/requests/<int:pk>/detail/', views.api_request_detail, name='api_request_detail'),
    
    # Stock Requests
    path('requests/', views.StockRequestListView.as_view(), name='stock_request_list'),
    path('requests/create/', views.StockRequestCreateView.as_view(), name='stock_request_create'),
    path('requests/combine/', views.StockRequestCombineView.as_view(), name='stock_request_combine'),
    path('requests/<int:pk>/', views.StockRequestDetailView.as_view(), name='stock_request_detail'),
    path('requests/<int:pk>/approve/', views.StockRequestApproveView.as_view(), name='stock_request_approve'),
    path('requests/<int:pk>/reject/', views.StockRequestRejectView.as_view(), name='stock_request_reject'),
    path('requests/<int:pk>/convert/', views.StockRequestConvertView.as_view(), name='stock_request_convert'),
    path('requests/<int:pk>/cancel/', views.StockRequestCancelView.as_view(), name='stock_request_cancel'),

    # Stock Write-Offs
    path('write-offs/', views.StockWriteOffListView.as_view(), name='write_off_list'),
    path('write-offs/create/', views.StockWriteOffCreateView.as_view(), name='write_off_create'),

    # Excel Exports
    path('export/', views.TransferListExportView.as_view(), name='transfer_list_export'),
    path('products/export/', views.TransferItemHistoryExportView.as_view(), name='transfer_item_history_export'),
]

