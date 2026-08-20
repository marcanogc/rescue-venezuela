"""
Permission utilities for role-based access control
"""

from fastapi import Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Type, Any

from app.database import get_db
from app.models.models import User, UserRole
from app.utils.auth import get_current_user


def require_role(allowed_roles: List[UserRole]):
    """
    Dependency factory: requires user to have one of the allowed roles.
    Usage: Depends(require_role([UserRole.ADMIN, UserRole.EDITOR]))
    """
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Se requiere uno de estos roles: {', '.join(r.value for r in allowed_roles)}",
            )
        return current_user
    return role_checker


def require_admin():
    """Requires ADMIN role"""
    return require_role([UserRole.ADMIN])


def require_editor():
    """Requires ADMIN or EDITOR role"""
    return require_role([UserRole.ADMIN, UserRole.EDITOR])


def require_editor_or_coordinator():
    """Requires ADMIN, EDITOR, or COORDINATOR role"""
    return require_role([UserRole.ADMIN, UserRole.EDITOR, UserRole.COORDINATOR])


def require_min_role(min_role: UserRole):
    """
    Requires user to have at least the specified role level.
    Hierarchy: admin > editor > coordinator > rescuer > volunteer > reporter > viewer
    """
    role_hierarchy = {
        UserRole.ADMIN: 100,
        UserRole.EDITOR: 80,
        UserRole.COORDINATOR: 60,
        UserRole.RESCUER: 50,
        UserRole.VOLUNTEER: 40,
        UserRole.REPORTER: 20,
        UserRole.VIEWER: 10,
    }

    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        user_level = role_hierarchy.get(current_user.role, 0)
        required_level = role_hierarchy.get(min_role, 0)
        if user_level < required_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Se requiere nivel mínimo: {min_role.value}",
            )
        return current_user
    return role_checker


def can_edit_record(record: Any, current_user: User) -> bool:
    """
    Check if the current user can edit a given record.
    - Admin/Editor can edit any record
    - Others can only edit records they created (created_by == user.id)
    """
    if current_user.role in [UserRole.ADMIN, UserRole.EDITOR]:
        return True
    # Check if user owns the record
    created_by = getattr(record, 'created_by', None)
    if created_by and created_by == current_user.id:
        return True
    return False


def can_delete_record(record: Any, current_user: User) -> bool:
    """
    Check if the current user can delete a given record.
    - Only ADMIN can delete any record
    - EDITOR can delete records they created
    - Others cannot delete
    """
    if current_user.role == UserRole.ADMIN:
        return True
    if current_user.role == UserRole.EDITOR:
        created_by = getattr(record, 'created_by', None)
        if created_by and created_by == current_user.id:
            return True
    return False


def can_view_record(record: Any, current_user: User) -> bool:
    """
    Check if the current user can view a given record.
    - Admin/Editor/Coordinator can view any record
    - Others can only view records they created
    """
    if current_user.role in [UserRole.ADMIN, UserRole.EDITOR, UserRole.COORDINATOR]:
        return True
    created_by = getattr(record, 'created_by', None)
    if created_by and created_by == current_user.id:
        return True
    return False


def filter_own_records(query, model_class: Type, current_user: User, db: Session):
    """
    Filter query to only return records created by the current user,
    unless the user is Admin/Editor/Coordinator.
    """
    if current_user.role in [UserRole.ADMIN, UserRole.EDITOR, UserRole.COORDINATOR]:
        return query
    # Filter by created_by
    if hasattr(model_class, 'created_by'):
        return query.filter(model_class.created_by == current_user.id)
    return query


def require_owner_or_admin(model_class: Type):
    """
    Dependency factory for endpoints that need to verify ownership.
    Usage: Depends(require_owner_or_admin(DamageReport))
    """
    async def checker(
        record_id: int,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> Any:
        record = db.query(model_class).filter(model_class.id == record_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="Registro no encontrado")

        if not can_edit_record(record, current_user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permiso para modificar este registro",
            )
        return record
    return checker