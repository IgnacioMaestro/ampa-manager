from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class AdminTestCase(TestCase):
    def setUp(self):
        self.client.force_login(
            get_user_model().objects.create_superuser('admin', 'admin@test.com', 'password'))

    @staticmethod
    def admin_url(model, page: str, *args) -> str:
        return reverse(f'admin:{model._meta.app_label}_{model._meta.model_name}_{page}', args=args)

    def run_action(self, action: str, *instances):
        return self.client.post(
            self.admin_url(type(instances[0]), 'changelist'),
            {'action': action, '_selected_action': [instance.pk for instance in instances]}, follow=True)

    @staticmethod
    def messages_of(response) -> list[str]:
        return [str(message) for message in response.context['messages']]
