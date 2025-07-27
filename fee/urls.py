from django.urls import path

from . import views

urlpatterns = [
    path("",views.user_login, name="login"),
    path("admin_dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("account_clerk_dashboard/", views.account_clerk_dashboard, name="account_clerk_dashboard"),
    path("student-login/", views.student_login, name="student-login"),
    path("students-list/",views.students_list, name="students-list"),
    path("courses-list/",views.courses_list, name="courses-list"),
    path("fee-structure-admin/",views.fee_structure_admin, name="fee-structure-admin"),
    path("fee-structure-clerk/",views.fee_structure_clerk, name="fee-structure-clerk"),
    path('edit_fee_structure/<int:id>/', views.edit_fee_structure, name='edit_fee_structure'),
    path("send-fee-notifications/", views.send_fee_notifications, name="send_fee_notifications"),
    path("admin-notifications/", views.admin_notifications, name="admin-notifications"),
    path("student-notifications/<int:student_id>/", views.get_student_notifications, name="student-notifications"),
    path("payment-details/", views.payment_details, name="payment-details"),
    path('make-payment/', views.make_payment, name="make-payment"),
    path('get-fee-amount/', views.get_fee_amount, name='get_fee_amount'),
    path('get-receipt/', views.get_receipt, name="get-receipt"),
]