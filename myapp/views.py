from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from .models import CustomUser, ContractorProfile, ProjectRequirement, ProjectProgress, MaterialUsage, Attendance, WorkerTaskUpdate, WageRecord, ChatMessage, DesignTemplate, RoomObject, ObjectBrand, ObjectPricing, UserDesignSelection
from django.contrib import messages
from datetime import date
from django.db.models import Count, Sum
import re

def index(request):
    return render(request, 'index.html')

def about(request):
    return render(request, 'about.html')

def service(request):
    return render(request, 'service.html')

def register(request):
    if request.method == 'POST':
        role = request.POST.get('role')
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')

        # Check for mandatory common fields
        if not all([username, email, password, confirm_password, first_name, last_name]):
             return render(request, 'register.html', {'error': 'All fields are mandatory', 'title': 'Registration', 'role': role})

        if password != confirm_password:
             return render(request, 'register.html', {'error': 'Passwords do not match', 'title': 'Registration', 'role': role})

        if CustomUser.objects.filter(username=username).exists():
             return render(request, 'register.html', {'error': 'Username already exists', 'title': 'Registration', 'role': role})
        
        # Set default role if somehow not provided, though form will provide it
        if role not in ['USER', 'CONTRACTOR']:
            role = 'USER'

        user = CustomUser.objects.create_user(username=username, email=email, password=password, first_name=first_name, last_name=last_name, role=role, plain_password=password)
        
        if role == 'CONTRACTOR':
            company_name = request.POST.get('company_name')
            phone = request.POST.get('phone')
            address = request.POST.get('address')
            license_number = request.POST.get('license_number')

            if not all([company_name, phone, address, license_number]):
                 # If contractor fields are missing, delete the created user and return error
                 user.delete()
                 return render(request, 'register.html', {'error': 'All contractor details are mandatory', 'title': 'Registration', 'role': role})
            
            ContractorProfile.objects.create(
                user=user,
                company_name=company_name,
                phone=phone,
                address=address,
                license_number=license_number
            )
            
        user.save()
        return redirect('login')

    initial_role = request.GET.get('role', 'USER')
    return render(request, 'register.html', {'title': 'Registration', 'role': initial_role})

def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            if user.role == 'ADMIN':
                return redirect('admin_dashboard')
            elif user.role == 'USER':
                return redirect('user_dashboard')
            elif user.role == 'CONTRACTOR':
                return redirect('contractor_dashboard')
            elif user.role == 'WORKER':
                return redirect('worker_dashboard')
        else:
             return render(request, 'login.html', {'error': 'Invalid username or password'})

    return render(request, 'login.html')

def user_logout(request):
    logout(request)
    return redirect('index')

@login_required
def admin_dashboard(request):
    if request.user.role != 'ADMIN':
        return redirect('index')
    
    # User Stats
    total_users = CustomUser.objects.filter(role='USER').count()
    total_contractors = CustomUser.objects.filter(role='CONTRACTOR').count()
    total_workers = CustomUser.objects.filter(role='WORKER').count()
    total_active = CustomUser.objects.filter(is_active=True).exclude(role='ADMIN').count()
    total_inactive = CustomUser.objects.filter(is_active=False).exclude(role='ADMIN').count()

    # Project Stats
    total_projects = ProjectRequirement.objects.count()
    pending_projects = ProjectRequirement.objects.filter(status='PENDING').count()
    approved_projects = ProjectRequirement.objects.filter(status='APPROVED').count()
    rejected_projects = ProjectRequirement.objects.filter(status='REJECTED').count()
    
    # Financial Stats
    total_estimated_value = ProjectRequirement.objects.aggregate(Sum('estimated_cost'))['estimated_cost__sum'] or 0

    # Recent Activity
    recent_projects = ProjectRequirement.objects.order_by('-created_at')[:5]
    recent_users = CustomUser.objects.order_by('-date_joined')[:5]

    context = {
        'total_users': total_users,
        'total_contractors': total_contractors,
        'total_workers': total_workers,
        'total_active': total_active,
        'total_inactive': total_inactive,
        'total_projects': total_projects,
        'pending_projects': pending_projects,
        'approved_projects': approved_projects,
        'rejected_projects': rejected_projects,
        'total_estimated_value': total_estimated_value,
        'recent_projects': recent_projects,
        'recent_users': recent_users,
    }
    return render(request, 'admin/admin_dashboard.html', context)

@login_required
def admin_users_list(request):
    if request.user.role != 'ADMIN':
        return redirect('index')
    users = CustomUser.objects.filter(role='USER')
    return render(request, 'admin/admin_users_list.html', {'users': users})

@login_required
def admin_contractors_list(request):
    if request.user.role != 'ADMIN':
        return redirect('index')
    contractors = CustomUser.objects.filter(role='CONTRACTOR')
    return render(request, 'admin/admin_contractors_list.html', {'contractors': contractors})

@login_required
def admin_workers_list(request):
    if request.user.role != 'ADMIN':
        return redirect('index')
    workers = CustomUser.objects.filter(role='WORKER')
    return render(request, 'admin/admin_workers_list.html', {'workers': workers})

@login_required
def toggle_user_status(request, user_id):
    if request.user.role != 'ADMIN':
        return redirect('index')
    user = get_object_or_404(CustomUser, id=user_id)
    if user.role != 'ADMIN': # Prevent deactivating other admins (unless superuser, but let's be safe)
        user.is_active = not user.is_active
        user.save()
    
    # Redirect back to the appropriate list based on role
    if user.role == 'USER':
        return redirect('admin_users_list')
    elif user.role == 'CONTRACTOR':
        return redirect('admin_contractors_list')
    elif user.role == 'WORKER':
        return redirect('admin_workers_list')
    return redirect('admin_dashboard')

@login_required
def delete_user(request, user_id):
    if request.user.role != 'ADMIN':
        return redirect('index')
    user = get_object_or_404(CustomUser, id=user_id)
    if user.role != 'ADMIN':
        user.delete()
    
    # Redirect back based on role (deleted user role might be lost if we check after delete, so check before)
    # Actually user object exists in memory but role is what matters.
    if user.role == 'USER':
        return redirect('admin_users_list')
    elif user.role == 'CONTRACTOR':
        return redirect('admin_contractors_list')
    elif user.role == 'WORKER':
        return redirect('admin_workers_list')
    return redirect('admin_dashboard')

@login_required
def user_dashboard(request):
    if request.user.role != 'USER':
        return redirect('index')
    
    requirements = ProjectRequirement.objects.filter(customer=request.user)
    total_reqs = requirements.count()
    active_projects = requirements.filter(status='APPROVED').count()
    
    # Total investment (sum of estimated costs for approved projects)
    total_investment = sum(r.estimated_cost for r in requirements.filter(status='APPROVED'))
    
    context = {
        'total_requirements': total_reqs,
        'active_projects': active_projects,
        'total_investment': total_investment,
    }
    return render(request, 'user/user_dashboard.html', context)

@login_required
def contractor_dashboard(request):
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
    
    projects = ProjectRequirement.objects.filter(assigned_contractor=request.user, status='APPROVED')
    total_projects = projects.count()
    total_workers = CustomUser.objects.filter(role='WORKER', created_by=request.user).count()
    
    # Simple summary stats
    total_budget = sum((p.final_estimated_cost or p.estimated_cost or 0) for p in projects)
    
    context = {
        'total_projects': total_projects,
        'total_workers': total_workers,
        'total_budget': total_budget,
    }
    return render(request, 'Contractor/contractor_dashboard.html', context)

@login_required
def manage_execution(request):
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
    
    assigned_projects = ProjectRequirement.objects.filter(assigned_contractor=request.user, status='APPROVED').order_by('-created_at')
    return render(request, 'Contractor/manage_execution.html', {'projects': assigned_projects})



@login_required
def submit_requirement(request):
    if request.user.role != 'USER':
        return redirect('index')

    if request.method == 'POST':
        image = request.FILES.get('image')
        ProjectRequirement.objects.create(
            customer=request.user,
            plot_size=request.POST.get('plot_size'),
            number_of_floors=int(request.POST.get('number_of_floors', 1)),
            number_of_rooms=int(request.POST.get('number_of_rooms', 0)),
            budget_min=request.POST.get('budget_min'),
            budget_max=request.POST.get('budget_max'),
            design_style=request.POST.get('design_style'),
            material_preference=request.POST.get('material_preference'),
            finish_quality=request.POST.get('finish_quality'),
            site_conditions=request.POST.get('site_conditions'),
            location=request.POST.get('location'),
            description=request.POST.get('description'),
            image=image
        )
        return redirect('my_requirements')

    return render(request, 'user/submit_requirement.html')

@login_required
def my_requirements(request):
    if request.user.role != 'USER':
        return redirect('index')
    
    requirements = ProjectRequirement.objects.filter(customer=request.user).order_by('-created_at')
    return render(request, 'user/my_requirements.html', {'requirements': requirements})

@login_required
def admin_manage_requirements(request):
    if request.user.role != 'ADMIN':
        return redirect('index')
    
    status_filter = request.GET.get('status', 'PENDING')
    if status_filter == 'ALL':
        requirements = ProjectRequirement.objects.all().order_by('-created_at')
    else:
        requirements = ProjectRequirement.objects.filter(status=status_filter).order_by('-created_at')
    
    contractors = CustomUser.objects.filter(role='CONTRACTOR', is_active=True)
    
    return render(request, 'admin/manage_requirements.html', {
        'requirements': requirements,
        'contractors': contractors,
        'current_status': status_filter
    })

@login_required
def approve_requirement(request, req_id):
    if request.user.role != 'ADMIN':
        return redirect('index')
        
    if request.method == 'POST':
        requirement = get_object_or_404(ProjectRequirement, id=req_id)
        contractor_id = request.POST.get('contractor')
        remarks = request.POST.get('admin_remarks')
        
        # Enforce One Active Project Rule
        existing_active = ProjectRequirement.objects.filter(customer=requirement.customer, status='APPROVED')
        for proj in existing_active:
             # Check if progress is less than 100
             if proj.current_progress < 100:
                 messages.error(request, "User already has an ongoing construction project.")
                 return redirect('admin_manage_requirements')

        if contractor_id:
            contractor = get_object_or_404(CustomUser, id=contractor_id, role='CONTRACTOR')
            requirement.assigned_contractor = contractor
            requirement.status = 'APPROVED'
            requirement.admin_remarks = remarks
            requirement.save()
            messages.success(request, "Requirement approved successfully.")
            
    return redirect('admin_manage_requirements')

@login_required
def reject_requirement(request, req_id):
    if request.user.role != 'ADMIN':
        return redirect('index')
        
    if request.method == 'POST':
        requirement = get_object_or_404(ProjectRequirement, id=req_id)
        remarks = request.POST.get('admin_remarks')
        
        requirement.status = 'REJECTED'
        requirement.admin_remarks = remarks
        requirement.save()
        
    return redirect('admin_manage_requirements')

@login_required
def manage_project_execution(request, project_id):
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
    
    project = get_object_or_404(ProjectRequirement, id=project_id, assigned_contractor=request.user)
    progress_updates = project.progress_updates.all()
    material_usages = project.material_usages.all()
    
    # Get current progress (last update)
    current_progress = 0
    if progress_updates.exists():
        current_progress = progress_updates.first().progress_percentage
        
    # Get workers created by this contractor
    my_workers = CustomUser.objects.filter(role='WORKER', created_by=request.user)
    assigned_workers = project.workers.all()
    
    # Fetch chat messages
    chat_messages = project.chat_messages.all().order_by('timestamp')
    
    context = {
        'project': project,
        'progress_updates': progress_updates,
        'material_usages': material_usages,
        'current_progress': current_progress,
        'my_workers': my_workers,
        'assigned_workers': assigned_workers,
        'messages': chat_messages
    }
    return render(request, 'Contractor/project_execution.html', context)

@login_required
def add_progress_update(request, project_id):
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
        
    project = get_object_or_404(ProjectRequirement, id=project_id, assigned_contractor=request.user)
    
    if request.method == 'POST':
        percentage = request.POST.get('progress_percentage')
        description = request.POST.get('update_description')
        image = request.FILES.get('progress_image')
        
        ProjectProgress.objects.create(
            project=project,
            contractor=request.user,
            progress_percentage=percentage,
            update_description=description,
            progress_image=image
        )
        
        if int(percentage) == 100:
            project.status = 'COMPLETED'
            project.save()
            messages.success(request, "Project completed successfully!")

        return redirect('manage_project_execution', project_id=project_id)

@login_required
def add_material_usage(request, project_id):
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
        
    project = get_object_or_404(ProjectRequirement, id=project_id, assigned_contractor=request.user)
    
    if request.method == 'POST':
        material_name = request.POST.get('material_name')
        quantity = request.POST.get('quantity')
        unit = request.POST.get('unit')
        
        MaterialUsage.objects.create(
            project=project,
            material_name=material_name,
            quantity=quantity,
            unit=unit,
            added_by=request.user
        )
        return redirect('manage_project_execution', project_id=project_id)

@login_required
def manage_workers(request):
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        phone = request.POST.get('phone')
        wage = request.POST.get('worker_wage')
        
        if CustomUser.objects.filter(username=username).exists():
            workers = CustomUser.objects.filter(role='WORKER', created_by=request.user)
            return render(request, 'Contractor/manage_workers.html', {'workers': workers, 'error': 'Username already exists'})

        worker = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=password,
            role='WORKER',
            created_by=request.user,
            plain_password=password
        )
        worker.phone = phone
        worker.worker_wage = wage
        worker.save()
        return redirect('manage_workers')

    workers = CustomUser.objects.filter(role='WORKER', created_by=request.user)
    return render(request, 'Contractor/manage_workers.html', {'workers': workers})

@login_required
def edit_worker(request, worker_id):
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
    
    worker = get_object_or_404(CustomUser, id=worker_id, role='WORKER', created_by=request.user)
    
    if request.method == 'POST':
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        wage = request.POST.get('worker_wage')
        password = request.POST.get('password')
        
        # Update fields
        worker.email = email
        worker.phone = phone
        worker.worker_wage = wage
        
        if password:
            worker.set_password(password)
            worker.plain_password = password
            
        worker.save()
        messages.success(request, f"Worker {worker.username} updated successfully.")
        
    return redirect('manage_workers')

@login_required
def assign_worker(request, project_id):
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
        
    project = get_object_or_404(ProjectRequirement, id=project_id, assigned_contractor=request.user)
    
    if request.method == 'POST':
        worker_id = request.POST.get('worker_id')
        action = request.POST.get('action') # 'assign' or 'remove'
        
        worker = get_object_or_404(CustomUser, id=worker_id, role='WORKER', created_by=request.user)
        
        if action == 'assign':
            project.workers.add(worker)
        elif action == 'remove':
            project.workers.remove(worker)
            
        return redirect('manage_project_execution', project_id=project_id)

@login_required
def view_project_progress(request, project_id):
    if request.user.role != 'USER':
        return redirect('index')
    
    project = get_object_or_404(ProjectRequirement, id=project_id, customer=request.user, status='APPROVED')
    progress_updates = project.progress_updates.all()
    material_usages = project.material_usages.all()
    
    context = {
        'project': project,
        'progress_updates': progress_updates,
        'material_usages': material_usages,
        'current_progress': project.current_progress,
    }
    return render(request, 'user/project_progress_details.html', context)

@login_required
def profile_settings(request):
    user = request.user
    error = None
    success = None

    if request.method == 'POST':
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.email = request.POST.get('email')
        user.phone = request.POST.get('phone')
        
        # Handle contractor specific fields
        if user.role == 'CONTRACTOR':
            profile = user.contractor_profile
            profile.company_name = request.POST.get('company_name')
            profile.phone = request.POST.get('phone')
            profile.address = request.POST.get('address')
            profile.license_number = request.POST.get('license_number')
            profile.save()
            
        user.save()
        success = "Profile updated successfully!"

    return render(request, 'user/profile_settings.html', {
        'success': success,
        'error': error
    })

@login_required
def worker_dashboard(request):
    if request.user.role != 'WORKER':
        return redirect('index')

    context = {}
    try:
        project = request.user.worker_projects.filter(status='APPROVED').first()
        
        if project:
            today = date.today()
            wage_record, created = WageRecord.objects.get_or_create(
                worker=request.user, 
                project=project
            )
            if created:
                wage_record.calculate_wage()
            
            # Additional Summary Stats for Dashboard
            attendance_count = Attendance.objects.filter(worker=request.user, project=project, status='PRESENT').count()
            updates_count = WorkerTaskUpdate.objects.filter(worker=request.user, project=project).count()

            context = {
                'project': project,
                'wage_record': wage_record,
                'attendance_count': attendance_count,
                'updates_count': updates_count,
            }
    except Exception as e:
        messages.error(request, f"Error loading dashboard: {str(e)}")
        
    return render(request, 'worker/worker_dashboard.html', context)

@login_required
def worker_assigned_project(request):
    if request.user.role != 'WORKER':
        return redirect('index')
    
    context = {}
    try:
        project = request.user.worker_projects.filter(status='APPROVED').first()
        if project:
            today = date.today()
            attendance_marked = Attendance.objects.filter(
                worker=request.user, 
                project=project, 
                date=today
            ).exists()
            
            context = {
                'project': project,
                'attendance_marked': attendance_marked,
                'today': today,
                'contractor_profile': project.assigned_contractor.contractor_profile if project.assigned_contractor else None
            }
    except Exception as e:
        messages.error(request, f"Error loading project details: {str(e)}")
        
    return render(request, 'worker/assigned_project.html', context)

@login_required
def mark_attendance(request):
    if request.user.role != 'WORKER':
        return redirect('index')
    
    if request.method == 'POST':
        project = request.user.worker_projects.filter(status='APPROVED').first()
        if project:
            today = date.today()
            if not Attendance.objects.filter(worker=request.user, project=project, date=today).exists():
                Attendance.objects.create(
                    worker=request.user,
                    project=project,
                    date=today,
                    status='PRESENT'
                )
                
                wage_record, created = WageRecord.objects.get_or_create(worker=request.user, project=project)
                wage_record.calculate_wage()
                
                messages.success(request, "Attendance marked successfully!")
            else:
                messages.warning(request, "Attendance already marked for today.")
        else:
            messages.error(request, "No ACTIVE project assigned.")
            
    return redirect('worker_assigned_project')

@login_required
def worker_task_update(request):
    if request.user.role != 'WORKER':
        return redirect('index')
        
    project = request.user.worker_projects.filter(status='APPROVED').first()
    
    if request.method == 'POST':
        if project:
            description = request.POST.get('description')
            percentage = request.POST.get('percentage')
            image = request.FILES.get('image')
            
            if description and percentage:
                WorkerTaskUpdate.objects.create(
                    worker=request.user,
                    project=project,
                    task_description=description,
                    completion_percentage=percentage,
                    work_image=image
                )
                messages.success(request, "Task update submitted successfully!")
                return redirect('worker_task_update') # Reload page to show new update in list
            else:
                messages.error(request, "Please provide description and completion percentage.")
        else:
            messages.error(request, "No ACTIVE project assigned.")
    
    # GET request - Show form and history
    updates = []
    if project:
        updates = WorkerTaskUpdate.objects.filter(worker=request.user, project=project).order_by('-created_at')
        
    return render(request, 'worker/work_update.html', {'project': project, 'updates': updates})

@login_required
def worker_monitoring(request):
    if request.user.role != 'CONTRACTOR':
        return redirect('index')

    context = {
        'workers': [],
        'projects': request.user.assigned_projects.all(),
        'selected_project': None
    }
    
    try:
        # Get all workers created by this contractor
        my_workers = CustomUser.objects.filter(created_by=request.user, role='WORKER')
        
        # Filter by project if selected
        project_id = request.GET.get('project')
        selected_project = None
        if project_id:
            selected_project = get_object_or_404(ProjectRequirement, id=project_id, assigned_contractor=request.user)
            context['selected_project'] = selected_project
            # Filter workers assigned to this project
            my_workers = my_workers.filter(worker_projects=selected_project)
            
        # Get date filter
        start_date = request.GET.get('start_date')
        end_date = request.GET.get('end_date')
        
        workers_data = []
        for worker in my_workers:
            # Get assigned project (active one)
            assigned_project = worker.worker_projects.filter(assigned_contractor=request.user, status='APPROVED').first()
            
            # Fetch attendance
            attendance_qs = Attendance.objects.filter(worker=worker)
            if selected_project:
                attendance_qs = attendance_qs.filter(project=selected_project)
            if start_date:
                attendance_qs = attendance_qs.filter(date__gte=start_date)
            if end_date:
                attendance_qs = attendance_qs.filter(date__lte=end_date)
            attendance_records = attendance_qs.order_by('-date')
            
            # Fetch task updates
            updates_qs = WorkerTaskUpdate.objects.filter(worker=worker)
            if selected_project:
                updates_qs = updates_qs.filter(project=selected_project)
            task_updates = updates_qs.order_by('-created_at')
            
            # Wage Summary
            wage_record = None
            if assigned_project:
                wage_record = WageRecord.objects.filter(worker=worker, project=assigned_project).first()
                if wage_record:
                    wage_record.calculate_wage() # Ensure up to date
            
            workers_data.append({
                'worker': worker,
                'assigned_project': assigned_project,
                'attendance_records': attendance_records,
                'task_updates': task_updates,
                'wage_record': wage_record
            })
            
        context['workers_data'] = workers_data
        
    except Exception as e:
        messages.error(request, f"Error loading monitoring data: {str(e)}")
        
    return render(request, 'Contractor/worker_monitoring.html', context)
@login_required
def track_progress(request):
    if request.user.role != 'USER':
        return redirect('index')
        
    # Get user's approved projects
    approved_projects = ProjectRequirement.objects.filter(customer=request.user, status='APPROVED')
    
    if approved_projects.count() == 1:
        # If only one project, redirect directly to its progress page
        return redirect('view_project_progress', project_id=approved_projects.first().id)
    elif approved_projects.count() > 1:
        # If multiple, render a selection page (using my_requirements template for now or a filtered version? 
        # Actually user wants "Rediercts to progress page". 
        # I'll create a simple intermediate page or just use the list. 
        # But wait, user said "redirects to progress page". 
        # If multiple, they need to choose. 
        # I'll render a simple list page for "Select Project to Track".
        return render(request, 'user/track_progress_select.html', {'projects': approved_projects})
    else:
        messages.info(request, "You have no active projects to track.")
        return redirect('my_requirements')

from ml.utils import get_room_cost_details

@login_required
def cost_analysis(request, requirement_id):
    if request.user.role != 'USER':
        return redirect('index')
    
    requirement = get_object_or_404(ProjectRequirement, id=requirement_id)
    
    # Security: Ensure only owner or assigned contractor can view
    if requirement.customer != request.user and requirement.assigned_contractor != request.user:
        messages.error(request, "You are not authorized to view this page.")
        return redirect('dashboard')
        
    # Recalculate room details
    total_rooms = requirement.number_of_rooms
    kitchens = 1
    halls = 1
    bedrooms = max(1, total_rooms - 2)
    bathrooms = max(1, bedrooms)
    
    # Force calculation if cost is missing
    if not requirement.final_estimated_cost:
        requirement.calculate_estimated_cost()
        requirement.save()
        requirement.refresh_from_db()

    room_details = get_room_cost_details(bedrooms, bathrooms, kitchens, halls, requirement.finish_quality)
    
    # Budget comparison
    is_within_budget = False
    budget_status = "Exceeds Budget"
    budget_difference = 0
    
    if requirement.final_estimated_cost and requirement.budget_max:
        if requirement.final_estimated_cost <= requirement.budget_max:
            is_within_budget = True
            budget_status = "Within Budget"
        else:
            budget_difference = requirement.final_estimated_cost - requirement.budget_max

    # Calculate Estimated Price Range (+/- 5%)
    final_cost = float(requirement.final_estimated_cost) if requirement.final_estimated_cost else 0
    min_estimate = max(0, final_cost * 0.95)
    max_estimate = final_cost * 1.05

    # Fetch chat messages
    chat_messages = requirement.chat_messages.all().order_by('timestamp')

    context = {
        'req': requirement,
        'room_details': room_details,
        'is_within_budget': is_within_budget,
        'budget_status': budget_status,
        'budget_difference': budget_difference,
        'messages': chat_messages,
        'min_estimate': min_estimate,
        'max_estimate': max_estimate
    }
    
    return render(request, 'user/cost_analysis.html', context)

@login_required
def project_chat(request, requirement_id):
    requirement = get_object_or_404(ProjectRequirement, id=requirement_id)
    
    # Access Control: Only Owner and Assigned Contractor
    is_owner = request.user == requirement.customer
    is_contractor = requirement.assigned_contractor == request.user
    
    if not (is_owner or is_contractor):
        messages.error(request, "You are not authorized to access this chat.")
        return redirect('dashboard')
    
    if request.method == 'POST':
        content = request.POST.get('message')
        if content:
            ChatMessage.objects.create(
                project=requirement,
                sender=request.user,
                content=content
            )
            
    # Redirect back to the appropriate page
    if request.user.role == 'CONTRACTOR':
        return redirect('manage_project_execution', project_id=requirement.id)
    return redirect('cost_analysis', requirement_id=requirement.id)

from .models import DesignTemplate, RoomObject

@login_required
def manage_designs(request):
    """List all designs created by the contractor."""
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
    
    designs = DesignTemplate.objects.filter(contractor=request.user).order_by('-created_at')
    return render(request, 'Contractor/manage_designs.html', {'designs': designs})

@login_required
def create_design(request):
    """Handle creation of a new design template."""
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
        
    if request.method == 'POST':
        name = request.POST.get('name')
        room_type = request.POST.get('room_type')
        description = request.POST.get('description')
        
        DesignTemplate.objects.create(
            contractor=request.user,
            name=name,
            room_type=room_type,
            description=description
        )
        messages.success(request, "Design template created successfully!")
        
    return redirect('manage_designs')

@login_required
def delete_design(request, design_id):
    """Delete a design template."""
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
        
    design = get_object_or_404(DesignTemplate, id=design_id, contractor=request.user)
    design.delete()
    messages.success(request, "Design deleted successfully.")
    return redirect('manage_designs')

from .models import DesignTemplate, RoomObject, ObjectBrand, ObjectPricing

@login_required
def manage_design_objects(request, design_id):
    """List objects within a specific design."""
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
        
    design = get_object_or_404(DesignTemplate, id=design_id, contractor=request.user)
    objects = design.room_objects.prefetch_related('brands__pricing').all()
    
    return render(request, 'Contractor/design_objects.html', {'design': design, 'objects': objects})

@login_required
def add_design_object(request, design_id):
    """Add a new object to a design."""
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
        
    design = get_object_or_404(DesignTemplate, id=design_id, contractor=request.user)
    
    if request.method == 'POST':
        name = request.POST.get('name')
        object_type = request.POST.get('object_type')
        company_name = request.POST.get('company_name')
        model_name = request.POST.get('model_name')
        description = request.POST.get('description')
        image = request.FILES.get('image')
        
        # Create the RoomObject
        obj = RoomObject.objects.create(
            design=design,
            name=name,
            object_type=object_type,
            company_name=company_name, 
            model_name=model_name,
            description=description,
            image=image
        )
        
        # Automatically create the first brand entry using the provided details
        brand = ObjectBrand.objects.create(
            room_object=obj,
            brand_name=company_name,
            model_name=model_name,
            is_selected=True
        )
        
        # Create default pricing
        ObjectPricing.objects.create(brand=brand, price_value=0.00)

        messages.success(request, "Object added successfully!")
        
    return redirect('manage_design_objects', design_id=design.id)

@login_required
def edit_design_object(request, object_id):
    """Edit details of an existing object."""
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
    
    obj = get_object_or_404(RoomObject, id=object_id, design__contractor=request.user)
    
    if request.method == 'POST':
        obj.name = request.POST.get('name')
        obj.object_type = request.POST.get('object_type')
        obj.description = request.POST.get('description')
        
        if request.FILES.get('image'):
            obj.image = request.FILES.get('image')
            
        obj.save()
        messages.success(request, "Object updated successfully.")
        
    return redirect('manage_design_objects', design_id=obj.design.id)

@login_required
def add_object_brand(request, object_id):
    """Add a brand variant to an object."""
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
        
    obj = get_object_or_404(RoomObject, id=object_id, design__contractor=request.user)
    
    if request.method == 'POST':
        brand_name = request.POST.get('brand_name')
        model_name = request.POST.get('model_name')
        
        brand = ObjectBrand.objects.create(
            room_object=obj,
            brand_name=brand_name,
            model_name=model_name
        )
        
        # Create default pricing
        ObjectPricing.objects.create(brand=brand, price_value=0.00)
        
        messages.success(request, "Brand added successfully.")
        
    return redirect('manage_design_objects', design_id=obj.design.id)

@login_required
def delete_object_brand(request, brand_id):
    """Delete a brand variant."""
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
        
    brand = get_object_or_404(ObjectBrand, id=brand_id, room_object__design__contractor=request.user)
    design_id = brand.room_object.design.id
    brand.delete()
    
    messages.success(request, "Brand deleted successfully.")
    return redirect('manage_design_objects', design_id=design_id)

@login_required
def delete_design_object(request, object_id):
    """Delete an object from a design."""
    if request.user.role != 'CONTRACTOR':
        return redirect('index')
        
    # Ensure the object belongs to a design owned by the current contractor
    obj = get_object_or_404(RoomObject, id=object_id, design__contractor=request.user)
    design_id = obj.design.id
    obj.delete()
    
    messages.success(request, "Object deleted successfully.")
    return redirect('manage_design_objects', design_id=design_id)

# --- Admin Pricing Views ---

@login_required
def manage_design_pricing(request):
    """Admin view to list all object variants and manage their pricing."""
    if not request.user.is_superuser: # Assuming admin is superuser or check role 'ADMIN' if applicable
         if request.user.role != 'ADMIN': # Fallback for role check
            return redirect('index')
            
    # Fetch all brands with their related object, design and pricing
    brands = ObjectBrand.objects.select_related('room_object', 'room_object__design', 'pricing').all().order_by('room_object__design__name', 'room_object__name')
    
    return render(request, 'Admin/manage_prices.html', {'brands': brands})

@login_required
def update_design_pricing(request, brand_id):
    """Admin view to update pricing for a specific brand variant."""
    if request.user.role != 'ADMIN' and not request.user.is_superuser:
        return redirect('index')
        
    brand = get_object_or_404(ObjectBrand, id=brand_id)
    pricing, created = ObjectPricing.objects.get_or_create(brand=brand)
    
    if request.method == 'POST':
        price_type = request.POST.get('price_type')
        price_value = request.POST.get('price_value')
        
        pricing.price_type = price_type
        pricing.price_value = price_value
        pricing.save()
        
        messages.success(request, f"Pricing updated for {brand.brand_name}")
        return redirect('manage_design_pricing')
        
    return redirect('manage_design_pricing')

@login_required
def user_design_selection(request, req_id):
    if request.user.role != 'USER':
        return redirect('index')
    
    requirement = get_object_or_404(ProjectRequirement, id=req_id, customer=request.user)
    
    if requirement.status != 'APPROVED' or not requirement.assigned_contractor:
        messages.error(request, "Design selection is only available for approved projects with an assigned contractor.")
        return redirect('user_dashboard')

    # Parse Area for SqFt calculation
    try:
        match = re.search(r'(\d+)\s*[xX*]\s*(\d+)', requirement.plot_size)
        if match:
            area_sqft = int(match.group(1)) * int(match.group(2))
        else:
            area_sqft = int(re.sub(r'\D', '', requirement.plot_size))
    except (ValueError, AttributeError):
        area_sqft = 0
        
    if area_sqft == 0:
        # Fallback if parsing failed or plot_size is invalid
        # Estimate from cost? No, just use 1 to avoid /0, or show warning.
        # But if total_cost uses SQFT, we need area. 
        # For now, let's assume valid plot_size or 0.
        pass

    if request.method == 'POST':
        # Handle global save for ALL room types at once
        room_types = ['Bedroom', 'Bathroom', 'Kitchen', 'Hall']
        
        for rt in room_types:
            design_id = request.POST.get(f'design_id_{rt}')
            
            # If no design template is active/selected for this room in UI, skip it
            # But wait, if they previously hac a selection and now it's gone/cleared?
            # The UI structure implies one template per room type is active if they expanded it.
            # We need to see if a design_id was submitted for this room type.
            
            if not design_id:
                continue

            design = get_object_or_404(DesignTemplate, id=design_id)
            
            # Get or create selection for this room type
            existing_selection = UserDesignSelection.objects.filter(
                requirement=requirement, 
                selected_design__room_type=design.room_type
            ).first()

            if existing_selection:
                selection = existing_selection
                selection.selected_design = design
                selection.save()
            else:
                selection = UserDesignSelection.objects.create(requirement=requirement, selected_design=design)
            
            # Update brands
            selection.selected_brands.clear()
            current_design_cost = 0
            
            # Iterate through objects of the selected design
            for obj in design.room_objects.all():
                brand_id = request.POST.get(f'brand_{obj.id}')
                
                # If brand_id is empty or 'none', it means unselected/removed
                if brand_id and brand_id != 'none':
                    try:
                        brand = ObjectBrand.objects.get(id=brand_id)
                        selection.selected_brands.add(brand)
                        
                        # Calculate cost
                        if hasattr(brand, 'pricing'):
                            if brand.pricing.price_type == 'SQFT':
                                current_design_cost += brand.pricing.price_value * area_sqft
                            else:
                                current_design_cost += brand.pricing.price_value
                    except ObjectBrand.DoesNotExist:
                        continue
            
            selection.total_cost = current_design_cost
            selection.save()
        
        messages.success(request, "All design selections saved successfully!")
        return redirect('user_design_selection', req_id=req_id)

    # GET: Prepare data
    room_types = ['Bedroom', 'Bathroom', 'Kitchen', 'Hall']
    design_data = {}
    
    current_selections = UserDesignSelection.objects.filter(requirement=requirement)
    selection_map = {s.selected_design.room_type: s for s in current_selections}
    
    # Calculate Total Project Design Cost from SAVED selections
    total_design_cost = current_selections.aggregate(Sum('total_cost'))['total_cost__sum'] or 0
    
    for rt in room_types:
        # Fetch designs for this room type and assigned contractor
        templates = DesignTemplate.objects.filter(room_type=rt, contractor=requirement.assigned_contractor)
        current_sel = selection_map.get(rt)
        
        enhanced_templates = []
        for t in templates:
            is_selected_template = (current_sel and current_sel.selected_design.id == t.id)
            
            # Fetch objects dynamically
            objects_with_brands = []
            room_objects = t.room_objects.all()
            
            for obj in room_objects:
                # Fetch brands (ObjectVariants) for this object
                brands = obj.brands.all().select_related('pricing')
                
                # Filter brands that have pricing set
                valid_brands = []
                for brand in brands:
                    if hasattr(brand, 'pricing'):
                        valid_brands.append(brand)
                
                # Determine selected brand if this template is active
                selected_brand_id = None
                if is_selected_template:
                     sb = current_sel.selected_brands.filter(room_object=obj).first()
                     if sb:
                         selected_brand_id = sb.id
                
                objects_with_brands.append({
                    'object': obj,
                    'brands': valid_brands,
                    'selected_brand_id': selected_brand_id
                })

            enhanced_templates.append({
                'template': t,
                'is_selected': is_selected_template,
                'objects': objects_with_brands,
                'has_objects': len(objects_with_brands) > 0
            })
            
        design_data[rt] = {
            'templates': enhanced_templates,
            'current_selection': current_sel,
            'has_templates': len(enhanced_templates) > 0
        }

    # Grand Total (Design Cost Only - No AI Estimate)
    grand_total = total_design_cost

    context = {
        'requirement': requirement,
        'design_data': design_data,
        'total_design_cost': total_design_cost,
        'project_area': area_sqft,
        'grand_total': grand_total
    }
    return render(request, 'User/design_selection.html', context)

@login_required
def user_design_list(request):
    if request.user.role != 'USER':
        return redirect('index')
    
    # Get all approved projects with an assigned contractor
    approved_projects = ProjectRequirement.objects.filter(
        customer=request.user, 
        status='APPROVED', 
        assigned_contractor__isnull=False
    ).order_by('-created_at')
    
    if not approved_projects.exists():
        messages.info(request, "Design selection will be available once your project is approved and a contractor is assigned.")
        return redirect('my_requirements')
        
    if approved_projects.count() == 1:
        return redirect('user_design_selection', req_id=approved_projects.first().id)
    
    return render(request, 'user/user_design_list.html', {'projects': approved_projects})
