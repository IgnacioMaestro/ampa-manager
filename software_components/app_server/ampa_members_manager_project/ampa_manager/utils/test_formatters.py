from datetime import datetime
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from ampa_manager.dynamic_settings.dynamic_settings import DynamicSetting
from ampa_manager.utils.csv_http_response import CsvHttpResponse
from ampa_manager.utils.currency_utils import CurrencyUtils
from ampa_manager.utils.fields_formatters import FieldsFormatters
from ampa_manager.utils.string_utils import StringUtils


class TestStringUtils(SimpleTestCase):
    def test_normalize(self):
        for value, expected in (
                ('  García   López ', 'garcia lopez'), ('Etxeberria', 'echeberria'), ('Goikoetxea', 'goicoechea'),
                ("O'Neill, Ana", 'oneill ana'), ('', None), (None, None)):
            with self.subTest(value):
                self.assertEqual(StringUtils.normalize(value), expected)

    def test_compare_ignoring_everything(self):
        self.assertTrue(StringUtils.compare_ignoring_everything('Etxeberria', 'ECHEBERRÍA'))
        self.assertFalse(StringUtils.compare_ignoring_everything('Ana', 'Anne'))
        self.assertFalse(StringUtils.compare_ignoring_everything(None, None))

    def test_contains_any_word_needs_whole_words(self):
        self.assertTrue(StringUtils.contains_any_word('Ana García', 'garcia ruiz'))
        self.assertFalse(StringUtils.contains_any_word('Ana', 'Anabel'))

    def test_fix_accents_ignores_case(self):
        for value in ('Garcia', 'GARCIA', 'garcia'):
            with self.subTest(value):
                self.assertEqual(StringUtils.fix_accents(value), 'García')
        self.assertEqual(StringUtils.fix_accents('Garciandia'), 'Garciandia')
        self.assertIsNone(StringUtils.fix_accents(None))

    def test_parse_bool(self):
        for value in ('Sí', ' si ', 'BAI', 'yes', '1', 'true'):
            with self.subTest(value):
                self.assertTrue(StringUtils.parse_bool(value))
        for value in ('no', '0', '', None):
            with self.subTest(value):
                self.assertFalse(StringUtils.parse_bool(value))

    def test_strings_are_equal_options(self):
        self.assertFalse(StringUtils.strings_are_equal('Ana', 'ANA'))
        self.assertTrue(StringUtils.strings_are_equal('Ana', 'ANA', ignore_case=True))
        self.assertTrue(StringUtils.strings_are_equal('A na', 'Ana', ignore_spaces=True))
        self.assertTrue(StringUtils.strings_are_equal('2018.0', '2018', ignore_zero_decimals=True))
        self.assertTrue(StringUtils.strings_are_equal('+34695715902', '695715902', ignore_spain_phone_prefix=True))


class TestFieldsFormatters(TestCase):
    def assert_formats(self, formatter, *cases):
        for value, expected in cases:
            with self.subTest(formatter.__name__, value=value):
                self.assertEqual(formatter(value), expected)

    def test_formats(self):
        self.assert_formats(
            FieldsFormatters.format_name, (' GARCIA   lopez ', 'García López'), ('', None), (None, None))
        self.assert_formats(FieldsFormatters.format_code, (' aje 1 ', 'AJE1'), (None, None))
        self.assert_formats(
            FieldsFormatters.format_phone, ('695 715 902', '+34695715902'), ('+34695715902', '+34695715902'),
            (695715902.0, '+34695715902'), ('0', None), (None, None))
        self.assert_formats(FieldsFormatters.format_integer, ('2018.0', 2018), (0, 0), ('', None))
        self.assert_formats(FieldsFormatters.format_float, ('12.5', 12.5), (0, 0.0), ('', None))
        self.assert_formats(FieldsFormatters.format_date, ('07/10/25', datetime(2025, 10, 7)), (None, None))
        self.assert_formats(FieldsFormatters.format_level, ('lh 1', 'LH1'), ('LH3 A', 'LH3'), (None, None))
        self.assert_formats(
            FieldsFormatters.format_iban, ('ES91 2100 0418 4502 0005 1332', 'ES9121000418450200051332'), (None, None))
        self.assert_formats(FieldsFormatters.format_email, (' Ana@Example.com ', 'ana@example.com'), (None, None))

    def test_wrong_values_are_rejected(self):
        for formatter, value in (
                (FieldsFormatters.format_level, 'DBH1'), (FieldsFormatters.format_iban, 'ES0021000418450200051332'),
                (FieldsFormatters.format_email, 'ana@example'), (FieldsFormatters.format_integer, 'siete')):
            with self.subTest(formatter.__name__):
                with self.assertRaises((ValidationError, ValueError)):
                    formatter(value)

    def test_family_email_must_use_the_required_domain(self):
        self.assertEqual(FieldsFormatters.format_family_email('ana@example.com'), 'ana@example.com')

        DynamicSetting(family_email_domain='@ikastola.com').save()

        self.assertEqual(FieldsFormatters.format_family_email('Ana@Ikastola.com'), 'ana@ikastola.com')
        with self.assertRaises(ValidationError):
            FieldsFormatters.format_family_email('ana@example.com')


class TestOutputUtils(SimpleTestCase):
    def test_rounded_amount(self):
        self.assertEqual(CurrencyUtils.get_rounded_amount(12.5), '12.50 €')
        self.assertEqual(CurrencyUtils.get_rounded_amount(Decimal('3.456')), '3.46 €')
        self.assertIsNone(CurrencyUtils.get_rounded_amount(None))

    def test_csv_response(self):
        response = CsvHttpResponse('correos.csv', 'a@example.com,b@example.com')

        self.assertEqual(response['Content-Type'], 'text/csv')
        self.assertEqual(response['Content-Disposition'], 'attachment; filename="correos.csv"')
        self.assertEqual(response.content, b'a@example.com,b@example.com')
