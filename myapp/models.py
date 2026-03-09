from django.contrib.auth.models import AbstractUser
from django.db import models
import re
from ml.utils import predict_construction_cost, parse_plot_area, calculate_room_cost

class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('ADMIN', 'Admin'),
        ('USER', 'User'),
        ('CONTRACTOR', 'Contractor'),
        ('WORKER', 'Worker'),
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='USER')
    phone = models.CharField(max_length=20, blank=True, null=True)
    worker_wage = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text="Wage per day for workers")
    
    # Store plain text password for visibility (Note: This is highly insecure and for demonstration only)
    plain_password = models.CharField(max_length=128, blank=True, null=True)
    
    # Link workers to contractors
    created_by = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='created_users')

    def save(self, *args, **kwargs):
        # Store the raw password before hashing if it's being set
        if self.pk is None and self.password and not self.password.startswith('pbkdf2_sha256$'):
             self.plain_password = self.password
        elif self.password and not self.password.startswith('pbkdf2_sha256$'):
             self.plain_password = self.password
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

class DesignTemplate(models.Model):
    ROOM_TYPE_CHOICES = (
        ('Bedroom', 'Bedroom'),
        ('Bathroom', 'Bathroom'),
        ('Kitchen', 'Kitchen'),
        ('Hall', 'Hall'),
    )

    contractor = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='design_templates')
    name = models.CharField(max_length=255)
    room_type = models.CharField(max_length=50, choices=ROOM_TYPE_CHOICES)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.room_type})"

class RoomObject(models.Model):
    design = models.ForeignKey(DesignTemplate, on_delete=models.CASCADE, related_name='room_objects')
    name = models.CharField(max_length=255)
    object_type = models.CharField(max_length=100) # e.g. Closet, Wash Basin
    company_name = models.CharField(max_length=255)
    model_name = models.CharField(max_length=255)
    image = models.ImageField(upload_to='design_objects/', blank=True, null=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.name} - {self.company_name}"

class ObjectBrand(models.Model):
    room_object = models.ForeignKey(RoomObject, on_delete=models.CASCADE, related_name='brands')
    brand_name = models.CharField(max_length=255)
    model_name = models.CharField(max_length=255, blank=True, null=True)
    is_selected = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.brand_name} - {self.model_name or 'Default'}"

class ObjectPricing(models.Model):
    PRICE_TYPES = [
        ('FIXED', 'Fixed Price'),
        ('SQFT', 'Per Sq. Ft.'),
    ]
    
    brand = models.OneToOneField(ObjectBrand, on_delete=models.CASCADE, related_name='pricing')
    price_type = models.CharField(max_length=10, choices=PRICE_TYPES, default='FIXED')
    price_value = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.brand} - {self.price_value} ({self.get_price_type_display()})"

class ContractorProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='contractor_profile')
    company_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    address = models.TextField()
    license_number = models.CharField(max_length=50, blank=True, null=True)

    def __str__(self):
        return self.company_name

class ProjectRequirement(models.Model):
    FINISH_QUALITY_CHOICES = (
        ('Basic', 'Basic'),
        ('Standard', 'Standard'),
        ('Premium', 'Premium'),
        ('Luxury', 'Luxury'),
    )
    SITE_CONDITION_CHOICES = (
        ('Flat', 'Flat'),
        ('Sloped', 'Sloped'),
    )
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('COMPLETED', 'Completed'),
    )

    customer = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='requirements')
    plot_size = models.CharField(max_length=50, help_text="e.g. 30x40")
    number_of_floors = models.IntegerField(default=1)
    number_of_rooms = models.IntegerField()
    budget_min = models.DecimalField(max_digits=12, decimal_places=2)
    budget_max = models.DecimalField(max_digits=12, decimal_places=2)
    design_style = models.CharField(max_length=100)
    material_preference = models.CharField(max_length=200, blank=True, null=True)
    finish_quality = models.CharField(max_length=20, choices=FINISH_QUALITY_CHOICES, default='Standard')
    site_conditions = models.CharField(max_length=20, choices=SITE_CONDITION_CHOICES, default='Flat')
    location = models.CharField(max_length=255)
    description = models.TextField()
    image = models.ImageField(upload_to='requirements/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    assigned_contractor = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_projects', limit_choices_to={'role': 'CONTRACTOR'})
    workers = models.ManyToManyField(CustomUser, blank=True, related_name='worker_projects', limit_choices_to={'role': 'WORKER'})
    admin_remarks = models.TextField(blank=True, null=True)
    estimated_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0) # Kept for backward compatibility or initial base calculation
    ml_predicted_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0, blank=True, null=True)
    room_breakdown_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0, blank=True, null=True)
    final_estimated_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def calculate_estimated_cost(self):
        # Base cost logic
        base_cost_per_sqft = 1500
        
        # Parse plot size
        try:
            # Try to extract numbers separate by 'x' or '*' or just a number
            match = re.search(r'(\d+)\s*[xX*]\s*(\d+)', self.plot_size)
            if match:
                width = int(match.group(1))
                length = int(match.group(2))
                area_sqft = width * length
            else:
                 # Assuming user entered total sqft directly if no 'x' found
                 area_sqft = int(re.sub(r'\D', '', self.plot_size))
        except (ValueError, AttributeError):
             area_sqft = 0

        # Base cost logic (retained for fallback calculation if needed)
        base_cost_per_sqft = 1500
        
        # Cost multipliers (retained for fallback)
        multipliers = {
            'Basic': 1.0,
            'Standard': 1.2,
            'Premium': 1.5,
            'Luxury': 2.0
        }
        quality_multiplier = multipliers.get(self.finish_quality, 1.2)
        site_multiplier = 1.1 if self.site_conditions == 'Sloped' else 1.0

        # Try to parse plot area using utility for ML
        if area_sqft == 0:
             area_sqft = parse_plot_area(self.plot_size)

        # 1. ML Prediction
        ml_input = {
            'plot_area': area_sqft,
            'number_of_floors': self.number_of_floors,
            'number_of_rooms': self.number_of_rooms,
            'finish_quality': self.finish_quality,
            'site_conditions': self.site_conditions,
            'material_type': 'Concrete' # Defaulting or extracting from material_preference if structured
        }
        
        # Basic parsing for material type from preference string if possible, else default
        if self.material_preference:
            if 'Wood' in self.material_preference:
                ml_input['material_type'] = 'Wood'
            elif 'Brick' in self.material_preference:
                ml_input['material_type'] = 'Brick'
        
        ml_prediction = predict_construction_cost(ml_input)
        
        # Base formula calculation (always calculate as fallback/baseline)
        base_formula_cost = area_sqft * self.number_of_floors * base_cost_per_sqft * quality_multiplier * site_multiplier

        if ml_prediction:
            self.ml_predicted_cost = ml_prediction
        else:
            self.ml_predicted_cost = None # Explicitly set to None if ML failed

        # 2. Room Breakdown Calculation
        total_rooms = self.number_of_rooms
        kitchens = 1
        halls = 1
        bedrooms = max(1, total_rooms - 2)
        bathrooms = max(1, bedrooms)
        
        room_cost = calculate_room_cost(bedrooms, bathrooms, kitchens, halls, self.finish_quality)
        self.room_breakdown_cost = room_cost
        
        # 3. Final Cost Logic
        if self.ml_predicted_cost:
            # If ML worked, average ML and Room Breakdown
            # (assuming room breakdown is always available)
            if self.room_breakdown_cost:
                self.final_estimated_cost = (float(self.ml_predicted_cost) + float(self.room_breakdown_cost)) / 2
            else:
                self.final_estimated_cost = self.ml_predicted_cost
        else:
            # Fallback: Average Formula and Room Breakdown
            if self.room_breakdown_cost:
                self.final_estimated_cost = (float(base_formula_cost) + float(self.room_breakdown_cost)) / 2
            else:
                self.final_estimated_cost = base_formula_cost

        return self.final_estimated_cost

    def save(self, *args, **kwargs):
        if not self.estimated_cost:
            self.estimated_cost = self.calculate_estimated_cost()
        super().save(*args, **kwargs)

    @property
    def current_progress(self):
        latest_update = self.progress_updates.first()
        return latest_update.progress_percentage if latest_update else 0

    @property
    def min_estimate(self):
        cost = self.final_estimated_cost or self.estimated_cost or 0
        return max(0, float(cost) * 0.95)

    @property
    def max_estimate(self):
        cost = self.final_estimated_cost or self.estimated_cost or 0
        return float(cost) * 1.05

    def __str__(self):
        return f"Requirement by {self.customer.username} - {self.created_at.date()}"

class ProjectProgress(models.Model):
    project = models.ForeignKey(ProjectRequirement, on_delete=models.CASCADE, related_name='progress_updates')
    contractor = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    progress_percentage = models.IntegerField(default=0)
    update_description = models.TextField()
    progress_image = models.ImageField(upload_to='progress/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.project.location} - {self.progress_percentage}%"

class MaterialUsage(models.Model):
    project = models.ForeignKey(ProjectRequirement, on_delete=models.CASCADE, related_name='material_usages')
    material_name = models.CharField(max_length=100)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=20) # e.g., bags, kg, liters
    added_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    date_added = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_added']

    def __str__(self):
        return f"{self.material_name} - {self.quantity} {self.unit}"

class Attendance(models.Model):
    STATUS_CHOICES = (
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
    )
    worker = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='attendances')
    project = models.ForeignKey(ProjectRequirement, on_delete=models.CASCADE, related_name='worker_attendances')
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PRESENT')
    marked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('worker', 'date')
        ordering = ['-date']

    def __str__(self):
        return f"{self.worker.username} - {self.date} - {self.status}"

class WorkerTaskUpdate(models.Model):
    worker = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='task_updates')
    project = models.ForeignKey(ProjectRequirement, on_delete=models.CASCADE, related_name='worker_updates')
    task_description = models.TextField()
    completion_percentage = models.IntegerField(help_text="0-100")
    work_image = models.ImageField(upload_to='worker_updates/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Update by {self.worker.username} on {self.created_at.date()}"

class WageRecord(models.Model):
    worker = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='wage_records')
    project = models.ForeignKey(ProjectRequirement, on_delete=models.CASCADE, related_name='project_wages')
    total_days_present = models.IntegerField(default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    def calculate_wage(self):
        # Count present days
        days = Attendance.objects.filter(
            worker=self.worker, 
            project=self.project, 
            status='PRESENT'
        ).count()
        self.total_days_present = days
        
        # Calculate amount
        wage_per_day = self.worker.worker_wage if self.worker.worker_wage else 0
        self.total_amount = self.total_days_present * wage_per_day
        self.save()
        return self.total_amount

class ChatMessage(models.Model):
    project = models.ForeignKey(ProjectRequirement, on_delete=models.CASCADE, related_name='chat_messages')
    sender = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='sent_messages')
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"Message from {self.sender.username} on {self.project.location}"
    last_calculated_date = models.DateField(auto_now=True)

    
    def calculate_wage(self):
        # Count present days for this worker on this project
        present_count = Attendance.objects.filter(
            worker=self.worker, 
            project=self.project, 
            status='PRESENT'
        ).count()
        self.total_days_present = present_count
        self.total_amount = present_count * self.worker.worker_wage if self.worker.worker_wage else 0
        self.save()

    def __str__(self):
        return f"Wage for {self.worker.username}: {self.total_amount}"

class UserDesignSelection(models.Model):
    requirement = models.ForeignKey(ProjectRequirement, on_delete=models.CASCADE, related_name='design_selections')
    selected_design = models.ForeignKey(DesignTemplate, on_delete=models.CASCADE, related_name='selections')
    selected_brands = models.ManyToManyField(ObjectBrand, related_name='selections', blank=True)
    total_cost = models.DecimalField(max_digits=15, decimal_places=2, default=0.00)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.requirement.customer.username} - {self.selected_design.name} ({self.total_cost})"

