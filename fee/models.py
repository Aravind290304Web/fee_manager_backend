from django.contrib.auth.models import AbstractUser, Group, Permission
from django.db import models
from django.utils.timezone import now
# Create your models here.

class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('accountclerk', 'Account Clerk'),
    ]
    role = models.CharField(max_length=50, choices=ROLE_CHOICES, default='admin')
    groups = models.ManyToManyField(Group, related_name="customuser_groups", blank=True)
    user_permissions = models.ManyToManyField(Permission, related_name="customuser_permissions", blank=True)

    def __str__(self):
        return f"{self.username} ({self.role})"


class Student(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    class_no = models.CharField(max_length=10, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=100)
    course = models.ForeignKey('Course', on_delete=models.CASCADE)
    semester = models.IntegerField()
    enrollment_date = models.DateField(default=now)
    valid_upto = models.DateField(default=now)
    status = models.BooleanField(default=True)

class Notification(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)  # Link notification to a student
    title = models.CharField(max_length=255)
    message = models.TextField()
    created_at = models.DateTimeField(default=now)  # Store timestamp
    is_read = models.BooleanField(default=False)  # Track if notification is read

    def __str__(self):
        return f"{self.student.first_name} - {self.title}"

class Course(models.Model):
    course_name = models.CharField(max_length=100)
    duration = models.IntegerField(help_text="Duration in semesters")

    def __str__(self):
        return self.course_name


class FeeStructure(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    sem1_amount = models.DecimalField(max_digits=10, decimal_places=2)
    sem2_amount = models.DecimalField(max_digits=10, decimal_places=2)
    sem3_amount = models.DecimalField(max_digits=10, decimal_places=2)
    sem4_amount = models.DecimalField(max_digits=10, decimal_places=2)
    sem5_amount = models.DecimalField(max_digits=10, decimal_places=2)
    sem6_amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    fine_per_week = models.DecimalField(max_digits=10, decimal_places=2, default=50.00)


class Payment(models.Model):
    student = models.ForeignKey("Student", on_delete=models.CASCADE)
    fee_structure = models.ForeignKey("FeeStructure", on_delete=models.CASCADE)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    fine_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateField()
    payment_method = models.CharField(max_length=50, choices=[('UPI', 'UPI'), ('Cash', 'Cash')])
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(max_length=20, choices=[("Pending", "Pending"), ("Completed", "Completed")], default="Pending")

    def save(self, *args, **kwargs):
        # Check if payment is after the due date
        if self.payment_date > self.fee_structure.due_date:
            weeks_late = (self.payment_date - self.fee_structure.due_date).days // 7
            self.fine_amount = weeks_late * 50  # 50 rupees per week
        else:
            self.fine_amount = 0
        
        # Calculate total amount
        self.total_amount = self.amount_paid + self.fine_amount

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.class_no} - {self.total_amount} - {self.status}"
    

class Receipt(models.Model):
    receipt_number = models.CharField(max_length=100, unique=True)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    course = models.ForeignKey(Course, on_delete=models.CASCADE)
    semester = models.IntegerField()
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    fine_amount = models.DecimalField(max_digits=10, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateField()

    def __str__(self):
        return f"Receipt {self.receipt_number} for {self.student.class_no}"