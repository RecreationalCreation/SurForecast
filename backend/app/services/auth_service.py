"""
Authentication Middleware

Provides authentication utilities:
- Extract JWT token from Authorization header
- Validate token with Supabase
- Dependency for protected routes
"""

import logging
from typing import Optional
from fastapi import Depends, HTTPException, status, Request
import os
import jwt

logger = logging.getLogger(__name__)


async def get_current_user(
    request: Request,
) -> dict:
    """
    Extracts and validates JWT token from Authorization header.
    
    Used as a dependency to protect routes that require authentication.
    
    Example:
        @router.get("/protected")
        async def protected_route(user = Depends(get_current_user)):
            return {"user_id": user["sub"]}
    
    Args:
        request: FastAPI Request object
    
    Returns:
        User data from JWT token (dict with at least "sub" field for user_id)
    
    Raises:
        HTTPException 401: Invalid or expired token
    """
    auth_header = request.headers.get("Authorization")
    
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header"
        )
    
    token = auth_header.replace("Bearer ", "").strip()
    
    try:
        # Validate token with Supabase
        # In production, this would validate the JWT signature
        # For now, we accept Supabase JWT tokens
        
        # Get Supabase JWT secret
        supabase_key = os.getenv("SUPABASE_KEY")
        if not supabase_key:
            logger.error("SUPABASE_KEY not configured")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication not configured"
            )
        
        # Decode JWT (Supabase JWT secret is the anon key)
        payload = jwt.decode(
            token,
            supabase_key,
            algorithms=["HS256"],
            options={"verify_signature": True}
        )
        
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: no user ID"
            )
        
        logger.debug(f"✅ Token validated for user: {user_id}")
        return {"sub": user_id, "email": payload.get("email")}
        
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )


async def get_user_id_from_request(
    request: Request,
) -> str:
    """
    Extracts user_id from Authorization header without HTTPBearer dependency.
    
    Useful for endpoints that need user_id but handle auth errors differently.
    
    Args:
        request: FastAPI Request object
    
    Returns:
        User ID (UUID string)
    
    Raises:
        HTTPException 401: No valid token found
    """
    auth_header = request.headers.get("Authorization")
    
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header"
        )
    
    token = auth_header.replace("Bearer ", "").strip()
    
    try:
        supabase_key = os.getenv("SUPABASE_KEY")
        if not supabase_key:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication not configured"
            )
        
        payload = jwt.decode(
            token,
            supabase_key,
            algorithms=["HS256"],
            options={"verify_signature": True}
        )
        
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: no user ID"
            )
        
        return user_id
        
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token"
        )

