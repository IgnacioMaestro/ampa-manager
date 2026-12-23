import os
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings

from ampa_manager.tests.factories import create_active_course, create_holder


class TestAuthorizationFileSignals(TestCase):
    def setUp(self):
        media = tempfile.TemporaryDirectory()
        self.addCleanup(media.cleanup)
        media_settings = override_settings(MEDIA_ROOT=media.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)
        self.folder = os.path.join(media.name, 'authorizations')

        create_active_course()
        self.holder = create_holder()
        self.save_document(b'first')

    def save_document(self, content: bytes):
        self.holder.authorization_document = SimpleUploadedFile('document.pdf', content)
        self.holder.save()

    def saved_prefixes(self) -> list[str]:
        return sorted(name.split('_')[0] for name in os.listdir(self.folder))

    def test_file_is_kept_when_the_document_does_not_change(self):
        self.holder.save()

        self.assertEqual(self.saved_prefixes(), ['2025'])

    def test_file_is_renamed_when_the_document_is_replaced(self):
        self.save_document(b'second')

        self.assertEqual(self.saved_prefixes(), ['2025', 'replaced'])
        with self.holder.authorization_document.open() as document:
            self.assertEqual(document.read(), b'second')

    def test_file_is_renamed_when_the_holder_is_deleted(self):
        self.holder.delete()

        self.assertEqual(self.saved_prefixes(), ['deleted'])
