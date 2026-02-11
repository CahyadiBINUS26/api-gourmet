def save_profile_data(backend, user, response, *args, **kwargs):
    """Ensure we persist consistent profile data for Google logins.

    Guarantees:
    - auth_provider is set to 'google'.
    - user.full_name is never left blank/empty. If Google does not supply a name, we attempt:
        1. Combine given_name + family_name
        2. Fallback to the email local part (before '@')
    """
    if backend.name == 'google-oauth2':
        # Preferred: full display name
        full_name = (response.get('name') or '').strip()

        # If missing, try building from given + family
        if not full_name:
            given = (response.get('given_name') or '').strip()
            family = (response.get('family_name') or '').strip()
            full_name = f"{given} {family}".strip()

        # Final fallback: email local part
        if not full_name and user.email:
            full_name = user.email.split('@')[0]

        # As an absolute safety net (should not happen), use a static placeholder
        if not full_name:
            full_name = 'Google User'

        # Normalize spacing / title-case optional (avoid over-normalizing if user prefers lowercase)
        # Uncomment if desired: full_name = full_name.title()

        # Only update the fields that changed to avoid unnecessary writes
        fields_to_update = []
        if user.full_name != full_name:
            user.full_name = full_name
            fields_to_update.append('full_name')
        if user.auth_provider != 'google':
            user.auth_provider = 'google'
            fields_to_update.append('auth_provider')
        if fields_to_update:
            user.save(update_fields=fields_to_update)

    return kwargs