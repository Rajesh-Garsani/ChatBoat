from app.core.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_round_trip() -> None:
    hashed = hash_password("StrongPassword123!")
    assert verify_password("StrongPassword123!", hashed)
    assert not verify_password("bad", hashed)


def test_jwt_round_trip() -> None:
    token = create_access_token("subject-id")
    assert decode_access_token(token) == "subject-id"
