"""سرویس‌های دپارتمان‌ها — بسته‌بندی خودکار بر اساس موجودیت."""
from .department_service import DepartmentService
from .department_expert_documents_service import DepartmentExpertDocumentsService
from .department_performance_service import DepartmentPerformanceService

__all__ = [
    "DepartmentService",
    "DepartmentExpertDocumentsService",
    "DepartmentPerformanceService",
]
