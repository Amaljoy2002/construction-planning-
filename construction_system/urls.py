"""
URL configuration for construction_system project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

from myapp import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.index, name='index'),
    path('index.html', views.index, name='index_html'),
    path('about.html', views.about, name='about'),
    path('service.html', views.service, name='service'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    
    path('dashboard/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/user/', views.user_dashboard, name='user_dashboard'),
    path('dashboard/contractor/', views.contractor_dashboard, name='contractor_dashboard'),
    path('dashboard/worker/', views.worker_dashboard, name='worker_dashboard'),
    path('dashboard/admin/users/', views.admin_users_list, name='admin_users_list'),
    path('dashboard/admin/contractors/', views.admin_contractors_list, name='admin_contractors_list'),
    path('dashboard/admin/workers/', views.admin_workers_list, name='admin_workers_list'),
    path('dashboard/admin/toggle-status/<int:user_id>/', views.toggle_user_status, name='toggle_user_status'),
    path('dashboard/admin/delete/<int:user_id>/', views.delete_user, name='delete_user'),
    path('requirements/submit/', views.submit_requirement, name='submit_requirement'),
    path('requirements/my/', views.my_requirements, name='my_requirements'),
    path('dashboard/admin/requirements/', views.admin_manage_requirements, name='admin_manage_requirements'),
    path('requirements/design-selection/<int:req_id>/', views.user_design_selection, name='user_design_selection'),
    path('requirements/designs/', views.user_design_list, name='user_design_list'),
    path('dashboard/admin/approve/<int:req_id>/', views.approve_requirement, name='approve_requirement'),
    path('dashboard/admin/reject/<int:req_id>/', views.reject_requirement, name='reject_requirement'),
    path('dashboard/admin/pricing/', views.manage_design_pricing, name='manage_design_pricing'),
    path('dashboard/admin/pricing/update/<int:brand_id>/', views.update_design_pricing, name='update_design_pricing'),
    
    # Contractor Execution Module
    path('dashboard/contractor/', views.contractor_dashboard, name='contractor_dashboard'),
    path('dashboard/contractor/execution/', views.manage_execution, name='manage_execution'),
    path('dashboard/contractor/project/<int:project_id>/', views.manage_project_execution, name='manage_project_execution'),
    path('dashboard/contractor/project/<int:project_id>/add-progress/', views.add_progress_update, name='add_progress_update'),
    path('dashboard/contractor/project/<int:project_id>/add-material/', views.add_material_usage, name='add_material_usage'),
    path('dashboard/contractor/workers/', views.manage_workers, name='manage_workers'),
    path('dashboard/contractor/workers/edit/<int:worker_id>/', views.edit_worker, name='edit_worker'),
    path('dashboard/contractor/worker-monitoring/', views.worker_monitoring, name='worker_monitoring'),
    path('dashboard/contractor/project/<int:project_id>/assign-worker/', views.assign_worker, name='assign_worker'),

    # Contractor Design Management
    path('dashboard/contractor/designs/', views.manage_designs, name='manage_designs'),
    path('dashboard/contractor/designs/create/', views.create_design, name='create_design'),
    path('dashboard/contractor/designs/delete/<int:design_id>/', views.delete_design, name='delete_design'),
    path('dashboard/contractor/designs/<int:design_id>/objects/', views.manage_design_objects, name='manage_design_objects'),
    path('dashboard/contractor/designs/<int:design_id>/objects/add/', views.add_design_object, name='add_design_object'),
    path('dashboard/contractor/objects/edit/<int:object_id>/', views.edit_design_object, name='edit_design_object'),
    path('dashboard/contractor/objects/<int:object_id>/brands/add/', views.add_object_brand, name='add_object_brand'),
    path('dashboard/contractor/brands/delete/<int:brand_id>/', views.delete_object_brand, name='delete_object_brand'),
    path('dashboard/contractor/objects/delete/<int:object_id>/', views.delete_design_object, name='delete_design_object'),
    
    # Worker Module
    path('dashboard/worker/attendance/', views.mark_attendance, name='mark_attendance'),
    path('dashboard/worker/project/', views.worker_assigned_project, name='worker_assigned_project'),
    path('dashboard/worker/update/', views.worker_task_update, name='worker_task_update'),
    
    # User Project Tracking
    path('dashboard/user/project/<int:project_id>/progress/', views.view_project_progress, name='view_project_progress'),
    path('dashboard/user/track-progress/', views.track_progress, name='track_progress'),
    path('profile/settings/', views.profile_settings, name='profile_settings'),
    path('requirement/<int:requirement_id>/cost-analysis/', views.cost_analysis, name='cost_analysis'),
    path('requirement/<int:requirement_id>/chat/', views.project_chat, name='project_chat'),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0])
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
