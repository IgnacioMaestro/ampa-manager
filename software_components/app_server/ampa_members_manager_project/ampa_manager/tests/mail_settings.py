from django.test import override_settings

TEST_RECIPIENT = 'test@example.com'

use_memory_mail = override_settings(
    EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend',
    EMAIL_HOST='localhost', EMAIL_HOST_USER='user', EMAIL_HOST_PASSWORD='pass',
    TEST_EMAIL_RECIPIENT=TEST_RECIPIENT, USE_TEST_EMAIL_INSTEAD_FAMILIES_EMAILS=False)
