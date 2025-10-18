"""
Employee Controller
Handles employee management operations (CRUD, search, statistics)
"""

from typing import List, Optional, Dict
from datetime import datetime
from beanie import PydanticObjectId
from beanie.operators import In, RegEx, And, Or

from app.models.employee import Employee, EmploymentStatus
from app.models.user import User, UserRole
from app.schemas.employee_schemas import (
    EmployeeCreate,
    EmployeeUpdate,
    EmployeeResponse,
    EmployeeListResponse,
    EmployeeSearchFilter,
    EmployeeStatistics,
)
from app.schemas.common_schemas import PaginationParams, PaginatedResponse, PaginationMeta
from app.utils.exceptions import NotFoundException, ConflictException, BadRequestException
from loguru import logger


class EmployeeController:
    """Controller for employee management operations"""
    
    @staticmethod
    async def create_employee(employee_data: EmployeeCreate, created_by: str) -> Employee:
        """
        Create a new employee
        
        Args:
            employee_data: Employee data
            created_by: User ID creating the employee
            
        Returns:
            Employee: Created employee object
            
        Raises:
            ConflictException: If employee_id already exists
        """
        # Check if employee_code already exists (employee_id in schema maps to employee_code in model)
        existing = await Employee.find_one(Employee.employee_code == employee_data.employee_id)
        if existing:
            raise ConflictException(detail=f"Employee ID {employee_data.employee_id} already exists")
        
        # Check if email already exists
        existing_email = await Employee.find_one(Employee.email == employee_data.email)
        if existing_email:
            raise ConflictException(detail=f"Email {employee_data.email} already registered")
        
        # Verify manager exists if provided
        if employee_data.manager_id and employee_data.manager_id.strip():
            manager = await Employee.find_one(Employee.employee_code == employee_data.manager_id)
            if not manager:
                raise NotFoundException(detail=f"Manager with ID '{employee_data.manager_id}' not found")
        
        # Create employee with explicit field mapping to avoid serialization issues
        emergency_contacts = employee_data.emergency_contacts
        bank_details = employee_data.bank_details
        
        # Map emergency contact
        emergency_contact_name = None
        emergency_contact_phone = None
        emergency_contact_relation = None
        if emergency_contacts and len(emergency_contacts) > 0:
            emergency_contact_name = emergency_contacts[0].name
            emergency_contact_phone = emergency_contacts[0].phone
            emergency_contact_relation = emergency_contacts[0].relationship
        
        # Map bank details
        bank_name = None
        bank_account_number = None
        bank_ifsc = None
        if bank_details:
            bank_name = bank_details.bank_name
            bank_account_number = bank_details.account_number
            bank_ifsc = bank_details.ifsc_code
        
        # Create employee using save() instead of insert() to handle date serialization better
        employee = Employee(
            user_id=employee_data.user_id,
            employee_code=employee_data.employee_id,
            first_name=employee_data.first_name,
            last_name=employee_data.last_name,
            email=employee_data.email,
            phone=employee_data.phone,
            date_of_birth=employee_data.date_of_birth,
            gender=employee_data.gender,
            address=employee_data.address,
            city=employee_data.city,
            state=employee_data.state,
            country=employee_data.country,
            postal_code=employee_data.postal_code,
            department=employee_data.department,
            designation=employee_data.designation,
            employment_type=employee_data.employment_type,
            employment_status=EmploymentStatus.ACTIVE,
            date_of_joining=employee_data.date_of_joining,
            manager_id=employee_data.manager_id,
            base_salary=float(employee_data.salary),
            emergency_contact_name=emergency_contact_name,
            emergency_contact_phone=emergency_contact_phone,
            emergency_contact_relation=emergency_contact_relation,
            bank_name=bank_name,
            bank_account_number=bank_account_number,
            bank_ifsc=bank_ifsc,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )
        
        # Use save() instead of insert() - handles serialization better
        await employee.save()
        
        logger.info(f"Employee created: {employee.employee_code} - {employee.first_name} {employee.last_name}")
        return employee
    
    @staticmethod
    async def get_employee(employee_id: str) -> EmployeeResponse:
        """
        Get employee by ID
        
        Args:
            employee_id: Employee document ID or employee_id
            
        Returns:
            EmployeeResponse: Employee details
            
        Raises:
            NotFoundException: If employee not found
        """
        # Try to find by document ID first, then by employee_id
        try:
            employee = await Employee.get(PydanticObjectId(employee_id))
        except:
            employee = await Employee.find_one(Employee.employee_code == employee_id)
        
        if not employee:
            raise NotFoundException(detail="Employee")
        
        # Get manager name if exists
        manager_name = None
        if employee.manager_id:
            manager = await Employee.find_one(Employee.employee_code == employee.manager_id)
            if manager:
                manager_name = f"{manager.first_name} {manager.last_name}"
        
        # Map emergency contact from individual fields to list
        emergency_contacts = None
        if employee.emergency_contact_name:
            from ..schemas.employee_schemas import EmergencyContactSchema
            emergency_contacts = [EmergencyContactSchema(
                name=employee.emergency_contact_name,
                relationship=employee.emergency_contact_relation or "Unknown",
                phone=employee.emergency_contact_phone or "",
            )]
        
        # Map bank details from individual fields to object
        bank_details = None
        if employee.bank_name:
            from ..schemas.employee_schemas import BankDetailsSchema
            bank_details = BankDetailsSchema(
                bank_name=employee.bank_name,
                account_number=employee.bank_account_number or "",
                ifsc_code=employee.bank_ifsc,
            )
        
        # Map documents from individual URLs to list
        documents = []
        if employee.resume_url:
            documents.append(employee.resume_url)
        if employee.id_proof_url:
            documents.append(employee.id_proof_url)
        if employee.qualification_docs:
            documents.extend(employee.qualification_docs)
        
        return EmployeeResponse(
            id=str(employee.id),
            employee_id=employee.employee_code,
            first_name=employee.first_name,
            last_name=employee.last_name,
            email=employee.email,
            phone=employee.phone,
            date_of_birth=employee.date_of_birth,
            gender=employee.gender,
            address=employee.address,
            city=employee.city,
            state=employee.state,
            country=employee.country,
            postal_code=employee.postal_code,
            department=employee.department,
            designation=employee.designation,
            employment_type=employee.employment_type,
            employment_status=employee.employment_status,
            date_of_joining=employee.date_of_joining,
            date_of_leaving=employee.date_of_leaving,
            manager_id=employee.manager_id,
            manager_name=manager_name,
            salary=employee.base_salary,  # Map base_salary to salary
            emergency_contacts=emergency_contacts,
            bank_details=bank_details,
            profile_picture=None,  # Not in model yet
            documents=documents if documents else None,
            created_at=employee.created_at,
            updated_at=employee.updated_at,
        )
    
    @staticmethod
    async def update_employee(employee_id: str, update_data: EmployeeUpdate) -> Employee:
        """
        Update employee information
        
        Args:
            employee_id: Employee document ID or employee_id
            update_data: Update data
            
        Returns:
            Employee: Updated employee object
            
        Raises:
            NotFoundException: If employee not found
        """
        # Find employee
        try:
            employee = await Employee.get(PydanticObjectId(employee_id))
        except:
            employee = await Employee.find_one(Employee.employee_code == employee_id)
        
        if not employee:
            raise NotFoundException(detail="Employee")
        
        # Verify new manager exists if provided
        if update_data.manager_id and update_data.manager_id != employee.manager_id:
            manager = await Employee.find_one(Employee.employee_code == update_data.manager_id)
            if not manager:
                raise NotFoundException(detail=f"Manager with ID {update_data.manager_id}")
        
        # Update fields
        update_dict = update_data.model_dump(exclude_unset=True)
        
        # Convert Decimal to float for salary
        if 'salary' in update_dict and update_dict['salary'] is not None:
            update_dict['base_salary'] = float(update_dict.pop('salary'))
        
        for field, value in update_dict.items():
            if hasattr(employee, field):
                setattr(employee, field, value)
        
        employee.updated_at = datetime.utcnow()
        await employee.save()
        
        logger.info(f"Employee updated: {Employee.employee_code}")
        return employee
    
    @staticmethod
    async def delete_employee(employee_id: str) -> bool:
        """
        Delete employee (soft delete by setting status to terminated)
        
        Args:
            employee_id: Employee document ID or employee_id
            
        Returns:
            bool: Success status
            
        Raises:
            NotFoundException: If employee not found
        """
        # Find employee
        try:
            employee = await Employee.get(PydanticObjectId(employee_id))
        except:
            employee = await Employee.find_one(Employee.employee_code == employee_id)
        
        if not employee:
            raise NotFoundException(detail="Employee")
        
        # Soft delete
        employee.employment_status = EmploymentStatus.TERMINATED
        employee.date_of_leaving = datetime.utcnow().date()
        employee.updated_at = datetime.utcnow()
        await employee.save()
        
        logger.info(f"Employee deleted (terminated): {Employee.employee_code}")
        return True
    
    @staticmethod
    async def list_employees(
        filters: EmployeeSearchFilter,
        pagination: PaginationParams
    ) -> PaginatedResponse:
        """
        List employees with filters and pagination
        
        Args:
            filters: Search filters
            pagination: Pagination parameters
            
        Returns:
            PaginatedResponse: Paginated employee list
        """
        # Build query
        query_conditions = []
        
        if filters.department:
            query_conditions.append(Employee.department == filters.department)
        
        if filters.designation:
            query_conditions.append(Employee.designation == filters.designation)
        
        if filters.employment_type:
            query_conditions.append(Employee.employment_type == filters.employment_type)
        
        if filters.employment_status:
            query_conditions.append(Employee.employment_status == filters.employment_status)
        
        if filters.manager_id:
            query_conditions.append(Employee.manager_id == filters.manager_id)
        
        if filters.search_query:
            # Search in name, email, employee_id
            search_pattern = f".*{filters.search_query}.*"
            query_conditions.append(
                Or(
                    RegEx(Employee.first_name, search_pattern, "i"),
                    RegEx(Employee.last_name, search_pattern, "i"),
                    RegEx(Employee.email, search_pattern, "i"),
                    RegEx(Employee.employee_code, search_pattern, "i"),
                )
            )
        
        # Build query
        if query_conditions:
            query = Employee.find(And(*query_conditions))
        else:
            query = Employee.find_all()
        
        # Get total count
        total = await query.count()
        
        # Apply pagination
        employees = await query.skip(pagination.skip).limit(pagination.page_size).to_list()
        
        # Convert to list response
        employee_list = []
        for emp in employees:
            # Get manager name
            manager_name = None
            if emp.manager_id:
                manager = await Employee.find_one(Employee.employee_code == emp.manager_id)
                if manager:
                    manager_name = f"{manager.first_name} {manager.last_name}"
            
            employee_list.append(EmployeeListResponse(
                id=str(emp.id),
                employee_id=emp.employee_code,
                first_name=emp.first_name,
                last_name=emp.last_name,
                email=emp.email,
                department=emp.department,
                designation=emp.designation,
                employment_type=emp.employment_type,
                employment_status=emp.employment_status,
                date_of_joining=emp.date_of_joining,
                manager_name=manager_name,
            ))
        
        # Build pagination meta
        total_pages = (total + pagination.page_size - 1) // pagination.page_size
        meta = PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
            has_next=pagination.page < total_pages,
            has_previous=pagination.page > 1,
        )
        
        return PaginatedResponse(
            data=employee_list,
            meta=meta,
            message="Employees retrieved successfully"
        )
    
    @staticmethod
    async def get_employees_by_department(
        department: str,
        pagination: PaginationParams
    ) -> PaginatedResponse:
        """
        Get all employees in a department with pagination
        
        Args:
            department: Department name
            pagination: Pagination parameters
            
        Returns:
            PaginatedResponse: Paginated list of employees
        """
        query = Employee.find(Employee.department == department)
        
        # Get total count
        total = await query.count()
        
        # Apply pagination
        employees = await query.skip(pagination.skip).limit(pagination.page_size).to_list()
        
        employee_list = [
            EmployeeListResponse(
                id=str(emp.id),
                employee_id=emp.employee_code,
                first_name=emp.first_name,
                last_name=emp.last_name,
                email=emp.email,
                department=emp.department,
                designation=emp.designation,
                employment_type=emp.employment_type,
                employment_status=emp.employment_status,
                date_of_joining=emp.date_of_joining,
            )
            for emp in employees
        ]
        
        # Build pagination meta
        total_pages = (total + pagination.page_size - 1) // pagination.page_size
        meta = PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
            has_next=pagination.page < total_pages,
            has_previous=pagination.page > 1,
        )
        
        return PaginatedResponse(
            data=employee_list,
            meta=meta,
            message=f"Employees in {department} retrieved successfully"
        )
    
    @staticmethod
    async def get_team_members(
        manager_id: str,
        pagination: PaginationParams
    ) -> PaginatedResponse:
        """
        Get all employees reporting to a manager with pagination
        
        Args:
            manager_id: Manager's employee_id
            pagination: Pagination parameters
            
        Returns:
            PaginatedResponse: Paginated list of team members
        """
        query = Employee.find(Employee.manager_id == manager_id)
        
        # Get total count
        total = await query.count()
        
        # Apply pagination
        employees = await query.skip(pagination.skip).limit(pagination.page_size).to_list()
        
        employee_list = [
            EmployeeListResponse(
                id=str(emp.id),
                employee_id=emp.employee_code,
                first_name=emp.first_name,
                last_name=emp.last_name,
                email=emp.email,
                department=emp.department,
                designation=emp.designation,
                employment_type=emp.employment_type,
                employment_status=emp.employment_status,
                date_of_joining=emp.date_of_joining,
            )
            for emp in employees
        ]
        
        # Build pagination meta
        total_pages = (total + pagination.page_size - 1) // pagination.page_size
        meta = PaginationMeta(
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
            total_pages=total_pages,
            has_next=pagination.page < total_pages,
            has_previous=pagination.page > 1,
        )
        
        return PaginatedResponse(
            data=employee_list,
            meta=meta,
            message="Team members retrieved successfully"
        )
    
    @staticmethod
    async def get_employee_statistics() -> EmployeeStatistics:
        """
        Get employee statistics
        
        Returns:
            EmployeeStatistics: Employee statistics
        """
        # Get all employees
        all_employees = await Employee.find_all().to_list()
        
        # Calculate statistics
        total = len(all_employees)
        active = len([e for e in all_employees if e.employment_status == EmploymentStatus.ACTIVE])
        inactive = len([e for e in all_employees if e.employment_status == EmploymentStatus.INACTIVE])
        on_leave = len([e for e in all_employees if e.employment_status == EmploymentStatus.ON_LEAVE])
        
        # By department
        by_department = {}
        for emp in all_employees:
            by_department[emp.department] = by_department.get(emp.department, 0) + 1
        
        # By employment type
        by_employment_type = {}
        for emp in all_employees:
            type_name = emp.employment_type.value
            by_employment_type[type_name] = by_employment_type.get(type_name, 0) + 1
        
        # New joiners this month
        now = datetime.utcnow()
        new_joiners = len([
            e for e in all_employees
            if e.date_of_joining.year == now.year and e.date_of_joining.month == now.month
        ])
        
        return EmployeeStatistics(
            total_employees=total,
            active_employees=active,
            inactive_employees=inactive,
            on_leave=on_leave,
            by_department=by_department,
            by_employment_type=by_employment_type,
            new_joiners_this_month=new_joiners,
        )
