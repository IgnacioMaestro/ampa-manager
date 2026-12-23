import codecs
from unittest.mock import Mock, patch

from django.test import SimpleTestCase

from ampa_manager.charge.sepa.sepa_response_creator import SEPAResponseCreator


class TestSEPAResponseCreator(SimpleTestCase):
    @patch('ampa_manager.charge.sepa.sepa_response_creator.XMLCreator')
    def test_returns_the_xml_as_a_utf8_attachment(self, xml_creator):
        xml_creator.return_value.create.return_value = '<Document>ñ</Document>'
        remittance = Mock()
        remittance.name = 'Cuota'

        response = SEPAResponseCreator().create_sepa_response(remittance)

        xml_creator.assert_called_once_with(remittance)
        self.assertEqual(response['Content-Type'], 'text/xml')
        self.assertEqual(response['Content-Disposition'], 'attachment; filename="Cuota.xml"')
        self.assertEqual(response.content, codecs.BOM_UTF8 + '<Document>ñ</Document>'.encode())
