"""Auth routes — login, signup, refresh, logout, profile, invite."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import (
    CurrentUser,
    create_access_token,
    get_current_user,
    hash_password,
    require_admin,
    verify_password,
)
from app.integrations.supabase_client import get_supabase_client
from app.schemas.auth import (
    InviteRequest,
    LoginRequest,
    LoginResponse,
    RefreshRequest,
    RefreshResponse,
    SignupRequest,
    SignupResponse,
    UserProfileResponse,
    UserProfileUpdate,
)

router = APIRouter(prefix="/auth")


@router.post("/signup", response_model=SignupResponse, status_code=201)
async def signup(body: SignupRequest):
    """Create a new account and organization."""
    db = get_supabase_client()

    # Check email uniqueness
    existing = db.table("users").select("id").eq("email", body.email).execute()
    if existing.data:
        raise HTTPException(status_code=409, detail={"code": "CONFLICT", "message": "Email already registered"})

    # Create tenant
    tenant = db.table("tenants").insert({
        "name": body.organization_name,
        "slug": body.organization_name.lower().replace(" ", "-"),
    }).execute()
    tenant_id = tenant.data[0]["id"]

    # Hash password and create user
    hashed = hash_password(body.password)
    user = db.table("users").insert({
        "organization_id": tenant_id,
        "email": body.email,
        "display_name": body.display_name,
        "role": "admin",
        "status": "active",
        "metadata": {"password_hash": hashed},
    }).execute()
    user_data = user.data[0]

    token = create_access_token({
        "sub": user_data["id"],
        "email": user_data["email"],
        "role": user_data["role"],
        "organization_id": tenant_id,
    })

    return SignupResponse(
        data={
            "access_token": token,
            "refresh_token": token,
            "expires_in": 3600,
            "user": {
                "id": user_data["id"],
                "email": user_data["email"],
                "display_name": user_data["display_name"],
                "role": user_data["role"],
                "organization_id": tenant_id,
                "organization_name": body.organization_name,
            },
        }
    )


@router.post("/login", response_model=LoginResponse)
async def login(body: LoginRequest):
    """Authenticate with email and password, returns JWT."""
    db = get_supabase_client()

    result = db.table("users").select("*").eq("email", body.email).execute()
    if not result.data:
        raise HTTPException(status_code=401, detail={"code": "UNAUTHORIZED", "message": "Invalid credentials"})

    user = result.data[0]
    stored_hash = (user.get("metadata") or {}).get("password_hash", "")

    if not stored_hash or not verify_password(body.password, stored_hash):
        raise HTTPException(status_code=401, detail={"code": "UNAUTHORIZED", "message": "Invalid credentials"})

    if user.get("status") != "active":
        raise HTTPException(status_code=403, detail={"code": "FORBIDDEN", "message": "Account disabled"})

    # Get org name
    org = db.table("tenants").select("name").eq("id", user["organization_id"]).execute()
    org_name = org.data[0]["name"] if org.data else ""

    token = create_access_token({
        "sub": user["id"],
        "email": user["email"],
        "role": user["role"],
        "organization_id": user["organization_id"],
    })

    return LoginResponse(
        data={
            "access_token": token,
            "refresh_token": token,
            "expires_in": 3600,
            "user": {
                "id": user["id"],
                "email": user["email"],
                "display_name": user["display_name"],
                "role": user["role"],
                "organization_id": user["organization_id"],
                "organization_name": org_name,
            },
        }
    )


@router.post("/refresh", response_model=RefreshResponse)
async def refresh_token(body: RefreshRequest, user: CurrentUser = Depends(get_current_user)):
    """Refresh an access token."""
    token = create_access_token({
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "organization_id": str(user.organization_id),
    })
    return RefreshResponse(data={"access_token": token, "expires_in": 3600})


@router.post("/logout", status_code=204)
async def logout(user: CurrentUser = Depends(get_current_user)):
    """Invalidate the current session (client-side token discard)."""
    return None


@router.get("/me", response_model=UserProfileResponse)
async def get_profile(user: CurrentUser = Depends(get_current_user)):
    """Get current user profile."""
    db = get_supabase_client()
    result = db.table("users").select("*").eq("id", str(user.id)).execute()
    if not result.data:
        raise HTTPException(status_code=404, detail={"code": "RESOURCE_NOT_FOUND", "message": "User not found"})

    u = result.data[0]
    org = db.table("tenants").select("name").eq("id", u["organization_id"]).execute()

    return UserProfileResponse(data={
        "id": u["id"],
        "email": u["email"],
        "display_name": u["display_name"],
        "role": u["role"],
        "organization_id": u["organization_id"],
        "organization_name": org.data[0]["name"] if org.data else "",
        "avatar_url": u.get("avatar_url"),
        "notification_preferences": u.get("notification_preferences", {}),
    })


@router.patch("/me", response_model=UserProfileResponse)
async def update_profile(body: UserProfileUpdate, user: CurrentUser = Depends(get_current_user)):
    """Update current user profile."""
    db = get_supabase_client()
    updates = body.model_dump(exclude_unset=True)
    if updates:
        db.table("users").update(updates).eq("id", str(user.id)).execute()
    return await get_profile(user)


@router.post("/invite", status_code=201, dependencies=[Depends(require_admin)])
async def invite_user(body: InviteRequest, user: CurrentUser = Depends(get_current_user)):
    """Invite a user to the organization (admin only)."""
    db = get_supabase_client()

    existing = (
        db.table("users")
        .select("id")
        .eq("email", body.email)
        .eq("organization_id", str(user.organization_id))
        .execute()
    )
    if existing.data:
        raise HTTPException(status_code=409, detail={"code": "CONFLICT", "message": "User already in organization"})

    new_user = db.table("users").insert({
        "organization_id": str(user.organization_id),
        "email": body.email,
        "display_name": body.email.split("@")[0],
        "role": body.role,
        "status": "invited",
        "team_id": str(body.team_id) if body.team_id else None,
    }).execute()

    return {"data": new_user.data[0], "message": "Invitation sent"}
