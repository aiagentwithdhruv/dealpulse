"""Tests for auth endpoints."""

import pytest
from unittest.mock import MagicMock, patch
from app.core.security import create_access_token, decode_token, hash_password, verify_password


class TestPasswordHashing:
    def test_hash_and_verify(self):
        password = "TestPassword123!"
        hashed = hash_password(password)
        assert hashed != password
        assert verify_password(password, hashed)

    def test_wrong_password_fails(self):
        hashed = hash_password("correct_password")
        assert not verify_password("wrong_password", hashed)


class TestJWT:
    def test_create_and_decode_token(self):
        data = {
            "sub": "test-user-id",
            "email": "test@example.com",
            "role": "rep",
            "organization_id": "test-org-id",
        }
        token = create_access_token(data)
        assert isinstance(token, str)

        payload = decode_token(token)
        assert payload.sub == "test-user-id"
        assert payload.email == "test@example.com"
        assert payload.role == "rep"
        assert payload.organization_id == "test-org-id"

    def test_invalid_token_raises(self):
        from fastapi import HTTPException
        with pytest.raises(HTTPException) as exc_info:
            decode_token("invalid-token")
        assert exc_info.value.status_code == 401
