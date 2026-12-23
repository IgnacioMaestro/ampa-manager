from django.test import SimpleTestCase

from ampa_manager.activity.use_cases.importers.row import Row
from ampa_manager.activity.use_cases.importers.titled_list import TitledList
from ampa_manager.templatetags import custom_filters


class TestCustomFilters(SimpleTestCase):
    def test_nested_titled_list(self):
        titled_list = TitledList('Familias', sublists=[TitledList('García', elements=['Ana', 'Jon'])])

        self.assertHTMLEqual(custom_filters.titled_list_to_ul(titled_list), '''
            <h1 onclick="showHideSection('familias')">Familias</h1>
            <ul id="familias"><li>
                <h2 onclick="">García</h2><ul id="garcia"><li>Ana</li><li>Jon</li></ul>
            </li></ul>''')
        self.assertIn('<ol id="familias">', custom_filters.titled_list_to_ol(titled_list))
        self.assertEqual(custom_filters.titled_list_to_ul(None), '')

    def test_simple_lists(self):
        self.assertEqual(custom_filters.list_to_csv(['a', 'b']), 'a,b')
        self.assertEqual(custom_filters.to_unordered_list(['a', 'b']), '<ul><li>a</li><li>b</li></ul>')
        self.assertEqual(custom_filters.to_custom_list(['a', 'b'], '-'), '- a<br/>- b<br/>')
        for wrong_value in (None, 'text'):
            self.assertEqual(custom_filters.to_unordered_list(wrong_value), '')
            self.assertEqual(custom_filters.to_custom_list(wrong_value, '-'), '')

    def test_import_state_style(self):
        for state, style in ((Row.STATE_ERROR, 'row_state_error'), (Row.STATE_WARNING, 'row_state_warning'),
                             (Row.STATE_OK, 'row_state_ok')):
            with self.subTest(state):
                self.assertIn(f'class="{style}"', custom_filters.import_state_to_html(state))

    def test_replace_if_none(self):
        self.assertEqual(custom_filters.replace_if_none(None, '-'), '-')
        self.assertEqual(custom_filters.replace_if_none(0, '-'), 0)
