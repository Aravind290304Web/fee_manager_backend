import json
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth import authenticate, login as auth_login
#from django.contrib.auth.hashers import check_password
from django.contrib import messages
from .models import CustomUser
#from .forms import StudentLoginForm
from .models import Student, Course, FeeStructure, Notification, Payment, Receipt
from django.views.decorators.csrf import csrf_exempt
from .serializers import NotificationSerializer
from rest_framework.response import Response
from rest_framework.decorators import api_view
from datetime import date, datetime
from django.utils import timezone

#Admin and Account clerk authentication
def user_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)

        if user is not None:
            auth_login(request, user)
            if user.role == "admin":
                return redirect("admin_dashboard")  # Redirect to Admin Dashboard
            elif user.role == "accountclerk":
                return redirect("account_clerk_dashboard")  # Redirect to Clerk Dashboard
            else:
                messages.error(request, "Unauthorized role")
                return redirect("login")
        else:
            messages.error(request, "Invalid username or password")
    
    return render(request, "login.html")

def admin_dashboard(request):
    courses = Course.objects.all()
    return render(request, 'admin_dashboard.html', {"courses": courses})

def account_clerk_dashboard(request):
    return render(request, 'account_clerk_dashboard.html')


#student-login
@csrf_exempt
def student_login(request):
    print('hi')
    if request.method == 'POST':
        data = json.loads(request.body)
        print(data)
        class_no = data.get('class_no')
        password = data.get('password')
        
        try:
            student = Student.objects.get(class_no=class_no)
            print(student.email)
            if password == student.password:
                return JsonResponse({"message": "Login successful!"}, status=200)
            else:
                return JsonResponse({"message": "Invalid password!"}, status=400)

        except Student.DoesNotExist:
            return JsonResponse({"message": "Student with this Class ID does not exist!"}, status=404)

    return JsonResponse({"message": "Invalid request method!"}, status=405)


def students_list(request):
    students = Student.objects.all()
    return render(request, 'students_list.html', {'students': students})

def courses_list(request):
    courses = Course.objects.order_by('id')
    return render(request, 'course_list.html', {'courses': courses})

def fee_structure_admin(request):
    fee_structures = FeeStructure.objects.order_by('id')
    return render(request, 'fee_structure_admin.html', {'fee_structures': fee_structures})
    
def fee_structure_clerk(request):
    fee_structures = FeeStructure.objects.order_by('id')
    return render(request, 'fee_structure_clerk.html', {'fee_structures': fee_structures})

def edit_fee_structure(request, id):
    fee_structure = get_object_or_404(FeeStructure, id=id)

    if request.method == 'POST':
        # Fetch updated values from the form
        fee_structure.sem1_amount = request.POST.get('sem1_amount')
        fee_structure.sem2_amount = request.POST.get('sem2_amount')
        fee_structure.sem3_amount = request.POST.get('sem3_amount')
        fee_structure.sem4_amount = request.POST.get('sem4_amount')
        fee_structure.sem5_amount = request.POST.get('sem5_amount')
        fee_structure.sem6_amount = request.POST.get('sem6_amount')
        fee_structure.due_date = request.POST.get('due_date')
        fee_structure.fine_per_week = request.POST.get('fine_per_week')

        try:
            fee_structure.save()
            messages.success(request, "Fee structure updated successfully!")
            return redirect('fee_structure')  # Redirect to the fee structure page
        except Exception as e:
            messages.error(request, f"Error updating fee structure: {str(e)}")

    return render(request, 'edit_fee_structure.html', {'fee_structure': fee_structure})

def admin_notifications(request):
    courses = Course.objects.all()
    return render(request, 'admin_notifications.html', {"courses": courses})

@api_view(["POST"])
def send_fee_notifications(request):
    if request.method == "POST":
        course_id = request.data.get("course_id")
        semester = request.data.get("semester")

        if not course_id or not semester:
            return JsonResponse({"status": "error", "message": "Course and Semester are required!"}, status=400)

        fee_structure = get_object_or_404(FeeStructure, course__id=course_id)
        fee_field = f"sem{semester}_amount"
        fee_amount = getattr(fee_structure, fee_field, None)

        if fee_amount is None:
            return JsonResponse({"status": "error", "message": "Invalid semester selection!"}, status=400)

        students = Student.objects.filter(course_id=course_id, semester=semester)
        notifications = []

        for student in students:
            message = f"Your fee for Semester {semester} is {fee_amount}. Pay before {fee_structure.due_date} to avoid a fine."

            # **Check if notification already exists before creating a new one**
            existing_notification = Notification.objects.filter(
                student=student, title="Fee Payment Reminder", message=message
            ).exists()

            if not existing_notification:
                notification = Notification.objects.create(
                    student=student, title="Fee Payment Reminder", message=message
                )
                notifications.append(notification)

        return JsonResponse({"status": "success", "message": f"Notifications sent to {len(notifications)} students."})

@api_view(["GET"])
def get_student_notifications(request, student_id):
    print("hi")
    try:
        print(student_id)
        student = get_object_or_404(Student, class_no=student_id)
        
        notifications = Notification.objects.filter(student=student).order_by("-id")  # Latest first
        
        # Using Django REST Framework Serializer
        serializer = NotificationSerializer(notifications, many=True)
        
        print(serializer.data)
        return Response({"status": "success", "notifications": serializer.data}, status=200)
    except Exception as e:
        return Response({"status": "error", "message": str(e)}, status=500)
    
def payment_details(request):
    payments = Payment.objects.all()
    return render(request, 'payment_details.html', {"payments": payments})

#fetching fee details to make payment
@api_view(['POST'])
def get_fee_amount(request):
    class_no = request.data.get('class_no')

    try:
        student = Student.objects.get(class_no=class_no)
        fee_structure = FeeStructure.objects.get(course=student.course)

        # Get fee amount based on the student's semester
        semester = student.semester
        fee_amount = getattr(fee_structure, f'sem{semester}_amount')

        # Fine calculation
        today = date.today()
        due_date = fee_structure.due_date
        fine = 0
        if today > due_date:
            weeks_late = (today - due_date).days // 7
            fine = weeks_late * fee_structure.fine_per_week

        total_amount = fee_amount + fine

        return Response({
            "fee_amount": fee_amount,
            "fine_amount": fine,
            "total_amount": total_amount
        })

    except Student.DoesNotExist:
        return Response({"status": "error", "message": "Student not found."}, status=404)
    except FeeStructure.DoesNotExist:
        return Response({"status": "error", "message": "Fee structure not found."}, status=404)
    except Exception as e:
        return Response({"status": "error", "message": str(e)}, status=500)



@csrf_exempt
@api_view(['POST'])
def make_payment(request):
    data = request.data
    class_no = data.get('class_no')

    try:
        student = Student.objects.get(class_no=class_no)
        fee_structure = FeeStructure.objects.get(course=student.course)

        # Get amount based on semester
        semester = student.semester
        fee_amount = getattr(fee_structure, f'sem{semester}_amount')

        # Fine calculation
        #today = timezone.now().date()  # This is a date object
        #due_date = fee_structure.due_date  # This should already be a date object
        today = date(2025, 3, 23)
        due_date = date(2025, 3, 25)
        # Debug: Print types of today and due_date
        print(f"Today: {today}, Type: {type(today)}")
        print(f"Due Date: {due_date}, Type: {type(due_date)}")
        print(f"Is today a date object? {isinstance(today, date)}")
        print(f"Is due_date a date object? {isinstance(due_date, date)}")

        # Ensure due_date is a date object
        if not isinstance(due_date, date):
            raise ValueError("due_date must be a date object")

        fine = 0
        if today > due_date:
            weeks_late = (today - due_date).days // 7
            fine = weeks_late * fee_structure.fine_per_week

        total_amount = fee_amount + fine

        # Create payment record
        payment = Payment.objects.create(
            student=student,
            fee_structure=fee_structure,
            amount_paid=fee_amount,
            fine_amount=fine,
            total_amount=total_amount,
            payment_date=date.today(),
            status="Completed"
        )

        # Generate receipt after payment
        receipt_number = f"RCP-{payment.id}"
        Receipt.objects.create(
            receipt_number=receipt_number,
            student=student,
            course=student.course,
            semester=semester,
            amount_paid=fee_amount,
            fine_amount=fine,
            total_amount=total_amount,
            payment_date=today
        )

        return Response({
            "status": "success",
            "message": f"Payment of ₹{total_amount} successful.",
            "payment_id": payment.id,
            "receipt_number": receipt_number
        })

    except Student.DoesNotExist:
        return Response({"status": "error", "message": "Student not found."}, status=404)
    except FeeStructure.DoesNotExist:
        return Response({"status": "error", "message": "Fee structure not found."}, status=404)
    except Exception as e:
        return Response({"status": "error", "message": str(e)}, status=500)
    
#get receipt
@api_view(['GET'])
def get_receipt(request, class_no):
    try:
        student = Student.objects.get(class_no=class_no)
        receipt = Receipt.objects.filter(student=student).order_by('-payment_date').first()

        if receipt:
            return Response({
                "status": "success",
                "receipt": {
                    "receipt_number": receipt.receipt_number,
                    "student_name": student.name,
                    "class_no": student.class_no,
                    "course_name": student.course.name,
                    "semester": receipt.semester,
                    "amount_paid": float(receipt.amount_paid),
                    "fine_amount": float(receipt.fine_amount),
                    "total_amount": float(receipt.total_amount),
                    "payment_date": receipt.payment_date.strftime("%d-%m-%Y")
                }
            })
        else:
            return Response({"status": "error", "message": "No receipt found for this student."}, status=404)

    except Student.DoesNotExist:
        return Response({"status": "error", "message": "Student not found."}, status=404)
    except Exception as e:
        return Response({"status": "error", "message": str(e)}, status=500)